# app/agents/roles/architect_parser.py

"""
Parsing utilities for the Software Architect Agent output.

All parsing functions are module-level (not methods) for independent
testability without instantiating the agent.

Parsing strategy:
  - Primary: XML-delimited section extraction (deterministic)
  - Secondary: Regex-based section parsing (resilient fallback)
  - Tertiary: Safe defaults (never crash, always return valid TypedDict)

Each parser is independently testable and follows a consistent signature:
  parse_X(document: str) -> list[X] | dict | str
"""

from __future__ import annotations

import json
import logging
import re
from typing import Optional

from backend.app.workflow.state import (
    ArchitectureComponent,
)

logger = logging.getLogger(__name__)


# ─────────────────────────────────────────────────────────────────────────────
# GENERIC HELPERS
# ─────────────────────────────────────────────────────────────────────────────

def extract_between_tags(text: str, tag: str) -> Optional[str]:
    """
    Extracts content between XML-style delimiter tags.

    Args:
        text: Full LLM output string.
        tag : Tag name without angle brackets.

    Returns:
        Stripped inner content, or None if tags not found.
    """
    pattern = rf"<{tag}>(.*?)</{tag}>"
    match   = re.search(pattern, text, re.DOTALL)
    return match.group(1).strip() if match else None


def extract_section(
    document       : str,
    section_number : str,
    section_name   : str,
) -> str:
    """
    Extracts a numbered top-level section from the markdown document.

    Matches patterns like:
        ## 2. Technology Stack
        ## 2 Technology Stack

    Args:
        document      : Full architecture markdown document.
        section_number: Section number string (e.g., "2", "3").
        section_name  : Section name for fallback matching.

    Returns:
        Section content string, or empty string if not found.
    """
    pattern = re.compile(
        rf"##\s+{re.escape(section_number)}\.?\s+"
        rf"(?:{re.escape(section_name)}[^\n]*)\n"
        rf"(.*?)"
        rf"(?=\n##\s+\d+\.?\s+|\Z)",
        re.DOTALL | re.IGNORECASE,
    )
    match = pattern.search(document)
    return match.group(1).strip() if match else ""


def clean_inline_markdown(text: str) -> str:
    """Strips inline markdown bold/italic formatting from a string."""
    text = re.sub(r"\*\*(.+?)\*\*", r"\1", text)
    text = re.sub(r"\*(.+?)\*",     r"\1", text)
    text = re.sub(r"`(.+?)`",       r"\1", text)
    return text.strip()


# ─────────────────────────────────────────────────────────────────────────────
# METADATA PARSER
# ─────────────────────────────────────────────────────────────────────────────

def parse_architecture_metadata(raw: str) -> dict:
    """
    Parses the JSON metadata block from the LLM output.

    The metadata block is enclosed in <ARCHITECTURE_METADATA> tags.
    Provides quick-access counts and structured data without parsing
    the full markdown document.

    Args:
        raw: Full LLM output string (document + metadata block).

    Returns:
        Parsed metadata dict. Returns safe defaults on any parse failure.
    """
    metadata_str = extract_between_tags(raw, "ARCHITECTURE_METADATA")

    if not metadata_str:
        logger.warning("No ARCHITECTURE_METADATA block found in LLM output.")
        return _default_architecture_metadata()

    try:
        parsed = json.loads(metadata_str)
        # Merge with defaults to fill any missing keys
        defaults = _default_architecture_metadata()
        defaults.update(parsed)
        return defaults
    except json.JSONDecodeError as e:
        logger.warning("Failed to parse ARCHITECTURE_METADATA JSON: %s", e)
        return _default_architecture_metadata()


def _default_architecture_metadata() -> dict:
    """Returns a safe default metadata dict when parsing fails."""
    return {
        "architecture_style"  : "modular_monolith",
        "tech_stack"          : {
            "language"  : "Python",
            "framework" : "FastAPI",
            "database"  : "SQLite",
            "auth"      : "JWT",
            "testing"   : "pytest",
            "other"     : [],
        },
        "module_count"        : 0,
        "endpoint_count"      : 0,
        "table_count"         : 0,
        "modules"             : [],
        "tables"              : [],
        "design_patterns"     : [],
        "security_mechanisms" : [],
    }


# ─────────────────────────────────────────────────────────────────────────────
# TECH STACK PARSER
# ─────────────────────────────────────────────────────────────────────────────

def parse_tech_stack(document: str, metadata: dict) -> dict[str, str]:
    """
    Parses the technology stack from the architecture document.

    Primary source: metadata["tech_stack"] (already structured JSON).
    Secondary: Regex scan of Technology Stack section for additional entries.

    Args:
        document: Full architecture markdown document.
        metadata: Parsed metadata dict (from parse_architecture_metadata).

    Returns:
        dict mapping technology role to technology name+version.
        Example: {"language": "Python 3.11", "framework": "FastAPI 0.104"}
    """
    # Start from metadata (already structured)
    tech_stack: dict[str, str] = {}

    raw_stack = metadata.get("tech_stack", {})
    for key, value in raw_stack.items():
        if key != "other" and value:
            tech_stack[key] = str(value)

    # Add "other" entries
    for item in raw_stack.get("other", []):
        if item and isinstance(item, str):
            # Try to split "Redis (caching)" into key/value
            if "(" in item:
                name, _, role = item.partition("(")
                role = role.rstrip(")").strip().lower().replace(" ", "_")
                tech_stack[role] = name.strip()
            else:
                tech_stack[item.lower().replace(" ", "_")] = item

    # Secondary: regex scan for additional technologies
    section = extract_section(document, "2", "Technology Stack")
    if section:
        # Pattern: | Technology | FastAPI 0.104 | or **Framework:** FastAPI 0.104
        table_pattern = re.compile(
            r"\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|",
            re.MULTILINE
        )
        for match in table_pattern.finditer(section):
            role  = clean_inline_markdown(match.group(1)).lower().replace(" ", "_")
            value = clean_inline_markdown(match.group(2))
            if role and value and role not in ("role", "technology", "---"):
                tech_stack.setdefault(role, value)

    logger.debug("Parsed tech stack: %s", tech_stack)
    return tech_stack


# ─────────────────────────────────────────────────────────────────────────────
# COMPONENT PARSER
# ─────────────────────────────────────────────────────────────────────────────

def parse_components(document: str, metadata: dict) -> list[ArchitectureComponent]:
    """
    Parses system module/component definitions from the architecture document.

    Looks for module definitions in the System Modules section (Section 3).

    Pattern detected:
        ### 3.1 ModuleName
        **Type:** service
        **Technology:** FastAPI
        **Description:** Handles user authentication...
        **Interfaces:** auth_service, token_service
        **Dependencies:** database, cache

    Args:
        document: Full architecture markdown document.
        metadata: Parsed metadata dict for module names list.

    Returns:
        List of ArchitectureComponent TypedDicts.
    """
    components: list[ArchitectureComponent] = []
    section    = extract_section(document, "3", "System Modules")

    if not section:
        logger.warning(
            "System Modules section not found. "
            "Building components from metadata module list."
        )
        # Fallback: build minimal components from metadata
        for module_name in metadata.get("modules", []):
            components.append(
                ArchitectureComponent(
                    name        = module_name,
                    type        = "service",
                    description = f"{module_name} module",
                    technology  = metadata.get("tech_stack", {}).get("framework", ""),
                    interfaces  = [],
                )
            )
        return components

    # Parse sub-sections (### 3.N ModuleName or #### ModuleName)
    module_pattern = re.compile(
        r"#{3,4}\s+(?:\d+\.\d+\s+)?(.+?)\n"    # Module title
        r"(.*?)"                                   # Module content
        r"(?=\n#{3,4}|\Z)",                        # Until next module or end
        re.DOTALL
    )

    for match in module_pattern.finditer(section):
        title   = clean_inline_markdown(match.group(1)).strip()
        content = match.group(2).strip()

        if not title or title.lower() in ("overview", "introduction", "layers"):
            continue

        # Extract structured fields from content
        comp_type    = _extract_field(content, r"\*\*Type:\*\*\s*(.+?)(?:\n|$)")
        technology   = _extract_field(content, r"\*\*Technology:\*\*\s*(.+?)(?:\n|$)")
        description  = _extract_field(content, r"\*\*Description:\*\*\s*(.+?)(?:\n|$)")
        interfaces   = _extract_list_field(content, r"\*\*Interfaces?:\*\*\s*(.+?)(?:\n|$)")

        # Fallback description from first non-empty non-field line
        if not description:
            for line in content.split("\n"):
                line = clean_inline_markdown(line).strip()
                if line and not line.startswith("**") and len(line) > 20:
                    description = line
                    break

        components.append(
            ArchitectureComponent(
                name        = title,
                type        = comp_type or "service",
                description = description or title,
                technology  = technology or "",
                interfaces  = interfaces,
            )
        )

    logger.debug("Parsed %d components.", len(components))
    return components


def _extract_field(text: str, pattern: str) -> str:
    """Extracts a single field value using a regex pattern."""
    match = re.search(pattern, text, re.IGNORECASE | re.DOTALL)
    if not match:
        return ""
    raw = match.group(1).strip()
    return clean_inline_markdown(raw.split("\n")[0])


def _extract_list_field(text: str, pattern: str) -> list[str]:
    """
    Extracts a comma or newline-separated list field.

    Returns:
        List of cleaned item strings.
    """
    raw = _extract_field(text, pattern)
    if not raw:
        return []

    # Split on commas or newlines
    items = re.split(r"[,\n•\-]", raw)
    return [clean_inline_markdown(i) for i in items if i.strip()]


# ─────────────────────────────────────────────────────────────────────────────
# API DESIGN PARSER
# ─────────────────────────────────────────────────────────────────────────────

def parse_api_design(document: str) -> str:
    """
    Extracts the complete API Design section from the document.

    Returns the raw markdown string of Section 4 (API Design).
    The full API spec is too large to parse into a structured TypedDict
    without losing detail — the raw markdown is the canonical form.

    Args:
        document: Full architecture markdown document.

    Returns:
        API design section content as markdown string.
        Empty string if section not found.
    """
    section = extract_section(document, "4", "API Design")

    if not section:
        logger.warning("API Design section not found in architecture document.")
        return "API design section not available."

    logger.debug("Parsed API design section (%d chars).", len(section))
    return section


# ─────────────────────────────────────────────────────────────────────────────
# DATA MODEL PARSER
# ─────────────────────────────────────────────────────────────────────────────

def parse_data_models(document: str, metadata: dict) -> list[str]:
    """
    Extracts data model descriptions from the Database Schema section.

    Produces a human-readable summary list of each table and its
    key columns — not a full schema parse.

    Primary source: metadata["tables"] for table names.
    Secondary: Regex scan of section for table/column definitions.

    Args:
        document: Full architecture markdown document.
        metadata: Parsed metadata dict.

    Returns:
        List of strings, one per table, describing key columns.
        Example: ["users: id(uuid), email(varchar, unique), created_at"]
    """
    data_models: list[str] = []
    section     = extract_section(document, "5", "Database Schema")

    if not section:
        # Fallback to metadata table names
        return [f"{t}: (schema details unavailable)" for t in metadata.get("tables", [])]

    # Match table definitions: ### TableName or #### TableName
    table_pattern = re.compile(
        r"#{3,4}\s+(?:Table:\s*)?`?(\w+)`?\s*\n"   # Table name
        r"(.*?)"                                      # Table content
        r"(?=\n#{3,4}|\n---|\Z)",                     # Until next section
        re.DOTALL
    )

    for match in table_pattern.finditer(section):
        table_name = match.group(1).strip()
        content    = match.group(2).strip()

        if not table_name or table_name.lower() in ("overview", "relationships"):
            continue

        # Extract column names from markdown table rows or bullet lists
        columns = _extract_column_summary(content)
        model_str = f"{table_name}: {columns}" if columns else table_name
        data_models.append(model_str)

    # Fallback if regex found nothing
    if not data_models:
        data_models = [
            f"{t}: (schema defined in document)"
            for t in metadata.get("tables", [])
        ]

    logger.debug("Parsed %d data models.", len(data_models))
    return data_models


def _extract_column_summary(table_content: str) -> str:
    """
    Extracts a comma-separated summary of columns from table content.

    Handles both markdown table format:
        | column_name | VARCHAR(255) | NOT NULL |
    and bullet list format:
        - **column_name** (VARCHAR): description

    Returns:
        Short comma-separated column summary string.
    """
    columns: list[str] = []

    # Try markdown table rows
    table_row_pattern = re.compile(
        r"^\|\s*`?(\w+)`?\s*\|", re.MULTILINE
    )
    for match in table_row_pattern.finditer(table_content):
        col = match.group(1).strip()
        if col and col.lower() not in ("column", "field", "name", "---"):
            columns.append(col)

    if not columns:
        # Try bullet point format
        bullet_pattern = re.compile(
            r"^[-*•]\s+\*{0,2}`?(\w+)`?\*{0,2}", re.MULTILINE
        )
        for match in bullet_pattern.finditer(table_content):
            col = match.group(1).strip()
            if col:
                columns.append(col)

    return ", ".join(columns[:8]) if columns else ""


# ─────────────────────────────────────────────────────────────────────────────
# SECURITY & SCALABILITY PARSERS
# ─────────────────────────────────────────────────────────────────────────────

def parse_security_notes(document: str) -> list[str]:
    """
    Extracts security design decisions from the Security Architecture section.

    Args:
        document: Full architecture markdown document.

    Returns:
        List of security note strings.
    """
    return _parse_notes_section(
        document,
        section_number = "6",
        section_name   = "Security Architecture",
    )


def parse_scalability_notes(document: str) -> list[str]:
    """
    Extracts scalability design decisions from the Cross-Cutting section.

    Args:
        document: Full architecture markdown document.

    Returns:
        List of scalability note strings.
    """
    section = extract_section(document, "7", "Cross-Cutting Concerns")
    notes: list[str] = []

    if not section:
        return notes

    # Look for caching, performance, scaling keywords
    for line in section.split("\n"):
        line = line.strip()
        if any(
            keyword in line.lower()
            for keyword in ["cach", "scal", "performance", "concurr", "pool", "async"]
        ):
            cleaned = re.sub(r"^[-*•\d.]+\s*", "", line).strip()
            cleaned = clean_inline_markdown(cleaned)
            if cleaned and len(cleaned) > 20:
                notes.append(cleaned)

    return notes[:10]


def parse_design_patterns(metadata: dict) -> list[str]:
    """
    Extracts design patterns from the metadata block.

    Args:
        metadata: Parsed metadata dict.

    Returns:
        List of design pattern strings.
    """
    return metadata.get("design_patterns", [])


def _parse_notes_section(
    document       : str,
    section_number : str,
    section_name   : str,
) -> list[str]:
    """
    Generic helper that extracts bullet-point items from a named section.

    Args:
        document       : Full architecture markdown document.
        section_number : Section number (e.g., "6").
        section_name   : Section name for pattern matching.

    Returns:
        List of cleaned item strings.
    """
    notes: list[str] = []
    section = extract_section(document, section_number, section_name)

    if not section:
        return notes

    # Extract bullet/numbered list items
    item_pattern = re.compile(
        r"^(?:[-*•]|\d+\.)\s+(.+?)(?=\n(?:[-*•]|\d+\.)|\Z)",
        re.MULTILINE | re.DOTALL,
    )

    for match in item_pattern.finditer(section):
        item = match.group(1).strip()
        # Flatten multi-line items
        item = " ".join(item.split())
        item = clean_inline_markdown(item)
        if item and len(item) > 15:
            notes.append(item[:400])

    return notes[:15]  # Cap for state size


# ─────────────────────────────────────────────────────────────────────────────
# OVERVIEW PARSER
# ─────────────────────────────────────────────────────────────────────────────

def parse_overview(document: str) -> str:
    """
    Extracts the architecture overview from Section 1.

    Args:
        document: Full architecture markdown document.

    Returns:
        Overview section content as string.
        Falls back to first 500 chars of document if section not found.
    """
    section = extract_section(document, "1", "Architecture Overview")

    if section:
        # Take first meaningful paragraph (up to 600 chars)
        paragraphs = [p.strip() for p in section.split("\n\n") if p.strip()]
        for para in paragraphs:
            cleaned = clean_inline_markdown(para)
            if len(cleaned) > 50:
                return cleaned[:600]

    # Fallback: first 500 chars of document
    return document[:500].strip()