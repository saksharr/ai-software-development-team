"""
Software Architect Agent.

Reads requirements and produces a full system architecture specification
including tech stack, component design, API endpoints, and database schema.

Uses plain markdown output — NOT JSON with embedded strings — because
the 8b model reliably produces markdown but consistently fails to
JSON-escape multi-line architecture documents.
"""

from __future__ import annotations

import re
import time
from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage

from app.agents.base_agent import BaseAgent
from app.utils.logger import get_logger

logger = get_logger(__name__)

_SYSTEM = """You are a Senior Software Architect designing a Python FastAPI backend.

Write a complete Architecture Document in plain Markdown.

Use this EXACT structure with these section headers:

# Architecture: {project_name}

## Tech Stack
| Layer | Technology | Version |
|-------|-----------|---------|
| Backend | FastAPI | 0.115 |
| Database | SQLite + SQLAlchemy | 2.0 |
...

## System Components
- **API Layer**: ...
- **Service Layer**: ...
- **Data Layer**: ...

## API Endpoints
| Method | Path | Description | Auth |
|--------|------|-------------|------|
| POST | /items | Create item | No |
...

## Database Schema
### Table: users
| Column | Type | Constraints |
|--------|------|-------------|
| id | INTEGER | PK, AUTO |
...

## Security Considerations
- ...

## Deployment Notes
- ...

## Architecture Decisions (ADRs)
- **ADR-001**: Use SQLite for simplicity in MVP

Write real, specific content for this project. No placeholder text.
Start immediately with the # Architecture: heading.
"""


class ArchitectAgent(BaseAgent):
    """Software Architect Agent that generates system architecture."""

    def __init__(self, llm: Any) -> None:
        super().__init__(
            llm=llm,
            agent_name="ArchitectAgent",
            temperature=0.2,
        )

    def run(self, state: dict[str, Any]) -> dict[str, Any]:
        """Generate architecture from requirements in state.

        Args:
            state: Current pipeline state containing requirements_document.

        Returns:
            Updated state with architecture_document and metadata.
        """
        start_time = time.perf_counter()
        project    = state.get("project_name", "Project")
        reqs       = state.get("requirements_document", "")

        logger.info("ArchitectAgent running for project: %s", project)

        messages = [
            SystemMessage(content=_SYSTEM.replace("{project_name}", project)),
            HumanMessage(content=(
                f"Project: {project}\n\n"
                f"Requirements:\n{reqs[:600]}\n\n"
                "Write the complete Architecture Document now."
            )),
        ]

        raw = self._safe_invoke(messages)

        # Primary: use raw response directly as the architecture document.
        # The 8b model writes clean markdown, so no JSON parsing needed.
        arch_doc = raw.strip()

        # Sanity-check: if response looks like JSON (the model ignored the
        # prompt format), try to extract architecture_document from it.
        if arch_doc.startswith("{"):
            try:
                parsed   = self._extract_json(raw)
                arch_doc = parsed.get("architecture_document", raw)
                logger.info("ArchitectAgent: extracted doc from JSON fallback")
            except ValueError:
                # JSON parse also failed — the raw text is still better
                # than nothing, so keep it as-is.
                pass

        # Strip any stray JSON preamble if the model prefixed the markdown
        # with a partial JSON object (common failure mode).
        arch_doc = _clean_arch_doc(arch_doc)

        elapsed = round(time.perf_counter() - start_time, 2)

        # Extract structured metadata from the markdown for downstream agents
        metadata = _extract_metadata(arch_doc)

        updated = dict(state)
        updated["architecture_document"]     = arch_doc
        updated["architecture_metadata"]     = metadata
        updated["architect_open_questions"]  = []
        updated["architect_elapsed_seconds"] = elapsed

        completed = list(updated.get("completed_agents", []))
        if "architect" not in completed:
            completed.append("architect")
        updated["completed_agents"]     = completed
        updated["current_agent"]        = "architect"
        updated["last_completed_agent"] = "architect"

        logger.info(
            "ArchitectAgent completed in %.1fs — doc length: %d chars",
            elapsed, len(arch_doc),
        )
        return updated


# ── Helpers ───────────────────────────────────────────────────────────────────

def _clean_arch_doc(text: str) -> str:
    """Remove JSON wrapping artifacts from a markdown response.

    Some models output:  {"architecture_document": "# Architecture\\n..."
    This strips anything before the first # heading.

    Args:
        text: Raw LLM response.

    Returns:
        Cleaned markdown text starting from the first # heading.
    """
    # Find the first markdown heading
    m = re.search(r'^(#+\s)', text, re.MULTILINE)
    if m and m.start() > 0:
        cleaned = text[m.start():]
        # Only return the cleaned version if it has meaningful content
        if len(cleaned) > 20:
            return cleaned
    return text


def _extract_metadata(doc: str) -> dict[str, Any]:
    """Extract structured metadata from the architecture markdown.

    Args:
        doc: Architecture document markdown.

    Returns:
        Dict with tech_stack, components, api_endpoints, database_tables.
    """
    metadata: dict[str, Any] = {
        "tech_stack":              {},
        "components":              [],
        "api_endpoints":           [],
        "database_tables":         [],
        "design_patterns":         [],
        "security_considerations": [],
    }

    # Extract tech stack from table rows
    ts_section = re.search(
        r'##\s+Tech Stack\s*\n([\s\S]*?)(?=\n##|\Z)', doc, re.IGNORECASE
    )
    if ts_section:
        for row in re.finditer(r'\|\s*([^|]+)\s*\|\s*([^|]+)\s*\|', ts_section.group(1)):
            layer = row.group(1).strip()
            tech  = row.group(2).strip()
            if layer and tech and layer.lower() not in ("layer", "---"):
                metadata["tech_stack"][layer] = tech

    # Extract API endpoints from table rows
    ep_section = re.search(
        r'##\s+API Endpoints\s*\n([\s\S]*?)(?=\n##|\Z)', doc, re.IGNORECASE
    )
    if ep_section:
        for row in re.finditer(
            r'\|\s*(GET|POST|PUT|PATCH|DELETE)\s*\|\s*([^|]+)\s*\|([^|]+)\|',
            ep_section.group(1), re.IGNORECASE,
        ):
            metadata["api_endpoints"].append({
                "method":      row.group(1).strip().upper(),
                "path":        row.group(2).strip(),
                "description": row.group(3).strip(),
            })

    # Extract security considerations from bullet list
    sec_section = re.search(
        r'##\s+Security\s*\n([\s\S]*?)(?=\n##|\Z)', doc, re.IGNORECASE
    )
    if sec_section:
        metadata["security_considerations"] = [
            m.group(1).strip()
            for m in re.finditer(r'^[-*]\s+(.+)', sec_section.group(1), re.MULTILINE)
        ][:10]

    return metadata