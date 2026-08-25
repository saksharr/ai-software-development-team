# app/agents/roles/requirements_analyst.py

"""
Requirements Analyst Agent — Complete Implementation.

This agent takes a raw problem statement and produces a comprehensive
Software Requirements Specification (SRS) document.

Responsibilities:
    1. Extract functional requirements (FR-XXX) with MoSCoW priorities
    2. Extract non-functional requirements (NFR-XXX) with measurable targets
    3. Generate user stories in Connextra format with complexity estimates
    4. Generate BDD acceptance criteria (Given/When/Then) for each story
    5. Identify system actors, constraints, assumptions, and glossary terms

Output:
    - RequirementsArtifact stored in PipelineState["requirements"]
    - Structured markdown document in RequirementsArtifact["raw_content"]
    - Parsed structured data in all typed fields

Design:
    - Single LLM call produces the full document (more coherent than chaining)
    - Deterministic XML-delimited output format enables reliable parsing
    - Metadata block provides quick-access counts without parsing the full doc
    - Validation pass ensures output quality before accepting
    - Falls back to raw content if structured parsing fails (never loses output)
"""

from __future__ import annotations

import json
import logging
import re
from datetime import datetime, timezone
from typing import Optional

from langchain_core.messages import BaseMessage, SystemMessage, HumanMessage

from backend.app.agents.base import BaseAgent, AgentOutput
from backend.app.prompts.requirements_prompts import (
    REQUIREMENTS_SYSTEM_PROMPT,
    REQUIREMENTS_USER_PROMPT,
)
from backend.app.workflow.state import (
    AgentRole,
    ArtifactStatus,
    FunctionalRequirement,
    NonFunctionalRequirement,
    RequirementsArtifact,
    PipelineState,
    make_log_entry,
    make_agent_message,
    LogLevel,
    _now_iso,
)

logger = logging.getLogger(__name__)


# ─────────────────────────────────────────────────────────────────────────────
# PARSING HELPERS
# These are module-level functions (not methods) so they are independently
# testable without instantiating the agent.
# ─────────────────────────────────────────────────────────────────────────────


def extract_between_tags(text: str, tag: str) -> Optional[str]:
    """
    Extracts content between XML-style delimiter tags.

    Args:
        text: Full LLM output string.
        tag : Tag name (without angle brackets), e.g., "REQUIREMENTS_DOCUMENT".

    Returns:
        Stripped content between <TAG> and </TAG>, or None if not found.

    Example:
        extract_between_tags("<FOO>hello</FOO>", "FOO") → "hello"
    """
    pattern = rf"<{tag}>(.*?)</{tag}>"
    match   = re.search(pattern, text, re.DOTALL)
    return match.group(1).strip() if match else None


def parse_metadata_block(raw: str) -> dict:
    """
    Parses the JSON metadata block from the LLM output.

    The metadata block is enclosed in <REQUIREMENTS_METADATA> tags
    and contains quick-access counts and lists extracted from the document.

    Args:
        raw: Full LLM output string.

    Returns:
        Parsed dict with keys: fr_count, nfr_count, actors, etc.
        Returns empty dict with safe defaults if parsing fails.
    """
    metadata_str = extract_between_tags(raw, "REQUIREMENTS_METADATA")

    if not metadata_str:
        logger.warning("No REQUIREMENTS_METADATA block found in LLM output.")
        return _default_metadata()

    try:
        return json.loads(metadata_str)
    except json.JSONDecodeError as e:
        logger.warning("Failed to parse REQUIREMENTS_METADATA JSON: %s", e)
        return _default_metadata()


def _default_metadata() -> dict:
    """Returns a safe default metadata dict when parsing fails."""
    return {
        "fr_count"           : 0,
        "nfr_count"          : 0,
        "user_story_count"   : 0,
        "actors"             : [],
        "must_have_count"    : 0,
        "should_have_count"  : 0,
        "could_have_count"   : 0,
        "wont_have_count"    : 0,
        "feature_areas"      : [],
        "assumptions_count"  : 0,
        "constraints_count"  : 0,
    }


def parse_functional_requirements(document: str) -> list[FunctionalRequirement]:
    """
    Parses functional requirements from the SRS markdown document.

    Looks for patterns like:
        #### FR-001: User Registration
        **Priority:** Must Have
        **Actor:** Guest User
        **Category:** Authentication
        **Description:** ...

    Args:
        document: Full SRS markdown string.

    Returns:
        List of FunctionalRequirement TypedDicts.
        Returns empty list if parsing fails (document is still preserved).
    """
    requirements: list[FunctionalRequirement] = []

    # Pattern: #### FR-NNN: Title (with optional bold formatting)
    fr_pattern = re.compile(
        r"#{2,4}\s+(FR-\d{3}):\s+(.+?)\n"             # ID and title
        r"(?:.*?\*\*Priority:\*\*\s*(.+?)\n)?"         # Priority (optional)
        r"(?:.*?\*\*Actor:\*\*\s*(.+?)\n)?"            # Actor (optional)
        r"(?:.*?\*\*Category:\*\*\s*(.+?)\n)?"         # Category (optional)
        r"(?:.*?\*\*Description:\*\*\s*(.*?)(?=\n#{2,4}|\n---|\Z))?",  # Description
        re.DOTALL | re.IGNORECASE
    )

    for match in fr_pattern.finditer(document):
        fr_id       = match.group(1).strip()
        title       = match.group(2).strip() if match.group(2) else ""
        priority    = _normalize_priority(match.group(3))
        actor       = match.group(4).strip() if match.group(4) else "System"
        description = match.group(6).strip() if match.group(6) else title

        # Clean up description (remove markdown artifacts)
        description = re.sub(r"\*\*.*?:\*\*.*?\n", "", description).strip()
        description = description[:1000] if description else title

        requirements.append(
            FunctionalRequirement(
                id          = fr_id,
                title       = title,
                description = description,
                priority    = priority,
                actor       = actor,
            )
        )

    logger.debug("Parsed %d functional requirements.", len(requirements))
    return requirements


def parse_non_functional_requirements(
    document: str,
) -> list[NonFunctionalRequirement]:
    """
    Parses non-functional requirements from the SRS markdown document.

    Looks for patterns like:
        #### NFR-001: API Response Time
        **Category:** Performance
        **Priority:** Must Have
        **Target:** 95th percentile response time < 200ms
        **Description:** ...

    Args:
        document: Full SRS markdown string.

    Returns:
        List of NonFunctionalRequirement TypedDicts.
    """
    requirements: list[NonFunctionalRequirement] = []

    nfr_pattern = re.compile(
        r"#{2,4}\s+(NFR-\d{3}):\s+(.+?)\n"
        r"(?:.*?\*\*Category:\*\*\s*(.+?)\n)?"
        r"(?:.*?\*\*Description:\*\*\s*(.*?)(?=\n#{2,4}|\n---|\Z))?",
        re.DOTALL | re.IGNORECASE
    )

    for match in nfr_pattern.finditer(document):
        nfr_id      = match.group(1).strip()
        title       = match.group(2).strip() if match.group(2) else ""
        category    = match.group(3).strip() if match.group(3) else "General"
        description = match.group(4).strip() if match.group(4) else title

        description = re.sub(r"\*\*.*?:\*\*.*?\n", "", description).strip()
        description = description[:1000] if description else title

        requirements.append(
            NonFunctionalRequirement(
                id          = nfr_id,
                category    = category,
                description = description,
            )
        )

    logger.debug("Parsed %d non-functional requirements.", len(requirements))
    return requirements


def parse_actors(document: str) -> list[str]:
    """
    Parses system actors from the SRS document.

    Looks for the System Actors section and extracts actor names
    from headers or bold text patterns.

    Args:
        document: Full SRS markdown string.

    Returns:
        List of actor name strings.
    """
    actors: list[str] = []

    # Find actors section
    actors_section_match = re.search(
        r"##\s+2\.\s+System Actors\s*\n(.*?)(?=\n##\s+3\.|\Z)",
        document,
        re.DOTALL | re.IGNORECASE
    )

    if not actors_section_match:
        return actors

    section_text = actors_section_match.group(1)

    # Extract actor names from sub-headers: ### Actor Name or **Actor Name**
    actor_patterns = [
        r"#{3,4}\s+\d*\.?\s*(.+?)(?:\n|$)",        # ### 1. Admin User
        r"\*\*Actor:\*\*\s*(.+?)(?:\n|$)",           # **Actor:** Admin User
        r"^[-*]\s+\*\*(.+?)\*\*",                    # - **Admin User**
    ]

    for pattern in actor_patterns:
        for match in re.finditer(pattern, section_text, re.MULTILINE):
            name = match.group(1).strip()
            # Filter out metadata words
            if name and name not in actors and len(name) < 60:
                if not any(
                    word in name.lower()
                    for word in ["description", "goal", "responsibility", "role"]
                ):
                    actors.append(name)

    logger.debug("Parsed %d actors: %s", len(actors), actors)
    return actors or ["User", "System"]


def parse_use_cases(document: str) -> list[str]:
    """
    Extracts use case descriptions from user stories in the document.

    Args:
        document: Full SRS markdown string.

    Returns:
        List of use case description strings.
    """
    use_cases: list[str] = []

    # Extract "As a... I want... So that..." patterns
    story_pattern = re.compile(
        r"As\s+(?:a|an)\s+(.+?),\s+I\s+want\s+to\s+(.+?),\s+so\s+that\s+(.+?)(?:\.|$)",
        re.IGNORECASE | re.MULTILINE
    )

    for match in story_pattern.finditer(document):
        actor  = match.group(1).strip()
        action = match.group(2).strip()
        use_cases.append(f"{actor} can {action}")

    logger.debug("Parsed %d use cases.", len(use_cases))
    return use_cases[:20]  # Cap at 20 for state size


def parse_constraints(document: str) -> list[str]:
    """
    Extracts constraints from the Constraints section.

    Args:
        document: Full SRS markdown string.

    Returns:
        List of constraint strings.
    """
    return _parse_list_section(
        document,
        section_pattern=r"##\s+6\.\s+Constraints\s*\n(.*?)(?=\n##\s+7\.|\Z)",
    )


def parse_assumptions(document: str) -> list[str]:
    """
    Extracts assumptions from the Assumptions section.

    Args:
        document: Full SRS markdown string.

    Returns:
        List of assumption strings.
    """
    return _parse_list_section(
        document,
        section_pattern=r"##\s+7\.\s+Assumptions\s*\n(.*?)(?=\n##\s+8\.|\Z)",
    )


def _parse_list_section(document: str, section_pattern: str) -> list[str]:
    """
    Generic helper that extracts bullet point items from a named section.

    Args:
        document        : Full SRS markdown string.
        section_pattern : Regex pattern to find the section content group.

    Returns:
        List of item strings (stripped of list markers).
    """
    items: list[str] = []

    section_match = re.search(section_pattern, document, re.DOTALL | re.IGNORECASE)
    if not section_match:
        return items

    section_text = section_match.group(1)

    # Extract numbered or bulleted list items
    item_pattern = re.compile(
        r"^(?:\d+\.|[-*•])\s+(.+?)(?=\n(?:\d+\.|[-*•])|\Z)",
        re.MULTILINE | re.DOTALL
    )

    for match in item_pattern.finditer(section_text):
        item = match.group(1).strip()
        # Clean inline markdown
        item = re.sub(r"\*\*(.+?)\*\*", r"\1", item)
        item = re.sub(r"\*(.+?)\*", r"\1", item)
        if item and len(item) < 500:
            items.append(item)

    return items


def _normalize_priority(raw: Optional[str]) -> str:
    """
    Normalizes a raw priority string to a standard MoSCoW value.

    Args:
        raw: Raw string from LLM (e.g., "Must Have", "MUST_HAVE", "must-have").

    Returns:
        One of: "must_have", "should_have", "could_have", "wont_have".
    """
    if not raw:
        return "should_have"

    normalized = raw.strip().lower().replace(" ", "_").replace("-", "_")

    if "must" in normalized:
        return "must_have"
    elif "should" in normalized:
        return "should_have"
    elif "could" in normalized or "nice" in normalized:
        return "could_have"
    elif "wont" in normalized or "won" in normalized:
        return "wont_have"
    else:
        return "should_have"


# ─────────────────────────────────────────────────────────────────────────────
# REQUIREMENTS ANALYST AGENT
# ─────────────────────────────────────────────────────────────────────────────


class RequirementsAnalystAgent(BaseAgent):
    """
    Requirements Analyst Agent.

    Analyzes a problem statement and produces a comprehensive
    Software Requirements Specification (SRS) document.

    Produces: RequirementsArtifact (stored in state["requirements"])

    LLM Strategy:
        Single LLM call with a comprehensive prompt that produces the
        full structured document in one pass. This produces more coherent
        output than chaining multiple smaller calls because the LLM can
        maintain context and cross-reference requirements within one generation.

    Output Format:
        Uses XML-delimited sections (<REQUIREMENTS_DOCUMENT>, <REQUIREMENTS_METADATA>)
        for deterministic programmatic parsing. Raw markdown is preserved
        inside the document tag for storage and UI rendering.

    Parsing Strategy:
        1. Extract full document between XML tags (primary output)
        2. Extract JSON metadata for quick-access counts
        3. Parse structured fields (FRs, NFRs, actors) via regex
        4. Fall back to empty lists if parsing fails (document is preserved)
        Never discard the raw_content — it is the source of truth.
    """

    max_retries: int   = 2
    retry_delay: float = 5.0

    @property
    def role(self) -> AgentRole:
        return AgentRole.REQUIREMENTS

    def build_messages(self, state: PipelineState) -> list[BaseMessage]:
        """
        Builds the message list for the LLM call.

        Injects:
            - problem_statement from state
            - project_name from state
            - Current date for document header

        Returns:
            [SystemMessage, HumanMessage] — standard chat format.
        """
        project_name      = state.get("project_name", "Unnamed Project")
        problem_statement = state.get("problem_statement", "")

        if not problem_statement.strip():
            raise ValueError(
                "problem_statement is empty. Cannot run Requirements Analyst."
            )

        user_prompt = REQUIREMENTS_USER_PROMPT.format(
            problem_statement = problem_statement,
            project_name      = project_name,
        )

        logger.debug(
            "Building messages for RequirementsAnalystAgent. "
            "Problem statement length: %d chars.",
            len(problem_statement)
        )

        return [
            SystemMessage(content=REQUIREMENTS_SYSTEM_PROMPT),
            HumanMessage(content=user_prompt),
        ]

    def parse_output(self, raw: str) -> str:
        """
        Parses and validates the raw LLM output.

        Extraction priority:
            1. Content between <REQUIREMENTS_DOCUMENT> tags (ideal case)
            2. Full raw output if tags are missing (graceful fallback)

        Validates:
            - Document must have minimum length (> 500 chars)
            - Document must contain at least one FR-XXX pattern
            - Raises ValueError to trigger retry if validation fails

        Args:
            raw: Raw LLM output string.

        Returns:
            Cleaned document string (the markdown SRS content).

        Raises:
            ValueError: If the document is too short or has no requirements.
        """
        if not raw or not raw.strip():
            raise ValueError("LLM returned empty output.")

        # Try to extract from XML tags first
        document = extract_between_tags(raw, "REQUIREMENTS_DOCUMENT")

        if not document:
            logger.warning(
                "REQUIREMENTS_DOCUMENT tags not found. "
                "Using full raw output as fallback."
            )
            document = raw.strip()

        # Validate minimum quality
        if len(document) < 500:
            raise ValueError(
                f"Requirements document too short ({len(document)} chars). "
                "Expected at least 500 characters."
            )

        if not re.search(r"FR-\d{3}", document):
            raise ValueError(
                "Requirements document contains no functional requirements "
                "(no FR-XXX patterns found). Retrying."
            )

        logger.debug(
            "Successfully parsed requirements document (%d chars).",
            len(document)
        )
        return document

    def build_artifact(
        self,
        document   : str,
        raw_output : str,
        started_at : str,
        version    : int = 1,
    ) -> RequirementsArtifact:
        """
        Builds the full RequirementsArtifact TypedDict from the parsed document.

        This is called by the node function after a successful run().
        It performs all structured data extraction from the document.

        Args:
            document   : Parsed/cleaned markdown document string.
            raw_output : Full LLM output (for metadata extraction).
            started_at : ISO timestamp when agent started (from node).
            version    : Artifact version number (default 1, increments on revision).

        Returns:
            RequirementsArtifact TypedDict with all fields populated.
        """
        logger.info("Building RequirementsArtifact from parsed document...")

        # Parse structured data from document
        functional_reqs     = parse_functional_requirements(document)
        non_functional_reqs = parse_non_functional_requirements(document)
        actors              = parse_actors(document)
        use_cases           = parse_use_cases(document)
        constraints         = parse_constraints(document)
        assumptions         = parse_assumptions(document)

        # Parse metadata for logging/debugging (not stored in artifact fields directly)
        metadata = parse_metadata_block(raw_output)

        logger.info(
            "Artifact summary — FRs: %d, NFRs: %d, Actors: %d, "
            "Stories (from metadata): %d",
            len(functional_reqs),
            len(non_functional_reqs),
            len(actors),
            metadata.get("user_story_count", 0),
        )

        return RequirementsArtifact(
            raw_content                  = document,
            functional_requirements      = functional_reqs,
            non_functional_requirements  = non_functional_reqs,
            actors                       = actors,
            use_cases                    = use_cases,
            constraints                  = constraints,
            assumptions                  = assumptions,
            status                       = ArtifactStatus.COMPLETE,
            version                      = version,
            agent_role                   = AgentRole.REQUIREMENTS,
            created_at                   = started_at,
            completed_at                 = _now_iso(),
        )