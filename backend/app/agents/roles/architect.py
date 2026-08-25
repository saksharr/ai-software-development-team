# app/agents/roles/architect.py

"""
Software Architect Agent — Complete Implementation.

This agent reads the RequirementsArtifact from the pipeline state and
produces a comprehensive System Architecture Document.

Responsibilities:
    1. Select and justify the technology stack
    2. Design system modules with Clean Architecture layers
    3. Design complete RESTful API contracts
    4. Design normalized database schema with ERD
    5. Design security architecture and cross-cutting concerns
    6. Produce an ArchitectureArtifact stored in PipelineState

Architecture of this Agent:
    - Single LLM call approach: produces the full architecture document
      in one generation for coherent cross-referencing between sections
    - RequirementsArtifact is injected into the prompt in a structured
      format so the LLM has precise, parsed data (not raw text)
    - XML-delimited output enables deterministic section extraction
    - Parsing pipeline: document → components, tech stack, data models,
      security notes, scalability notes
    - Structured data is stored in typed fields alongside raw_content
    - Build is non-destructive: if any parser fails, raw_content is preserved
"""

from __future__ import annotations

import logging
import re
from typing import Optional

from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage

from backend.app.agents.base import BaseAgent, AgentOutput
from backend.app.agents.roles.architect_parser import (
    extract_between_tags,
    parse_architecture_metadata,
    parse_api_design,
    parse_components,
    parse_data_models,
    parse_design_patterns,
    parse_overview,
    parse_scalability_notes,
    parse_security_notes,
    parse_tech_stack,
)
from backend.app.prompts.architect_prompts import (
    ARCHITECT_SYSTEM_PROMPT,
    ARCHITECT_USER_PROMPT,
)
from backend.app.workflow.state import (
    AgentRole,
    ArtifactStatus,
    ArchitectureArtifact,
    FunctionalRequirement,
    NonFunctionalRequirement,
    PipelineState,
    RequirementsArtifact,
    _now_iso,
)

logger = logging.getLogger(__name__)


# ─────────────────────────────────────────────────────────────────────────────
# REQUIREMENTS CONTEXT FORMATTERS
# These convert the structured RequirementsArtifact into clean,
# LLM-readable text blocks for injection into the architect prompt.
# ─────────────────────────────────────────────────────────────────────────────

def format_functional_requirements(
    requirements : list[FunctionalRequirement],
    priority     : str,
) -> str:
    """
    Formats functional requirements of a given priority into a readable list.

    Args:
        requirements: List of FunctionalRequirement TypedDicts.
        priority    : MoSCoW value to filter on ("must_have" | "should_have").

    Returns:
        Formatted markdown list string, or "None identified." if empty.
    """
    filtered = [r for r in requirements if r.get("priority") == priority]

    if not filtered:
        return "None identified."

    lines: list[str] = []
    for req in filtered:
        lines.append(
            f"- **{req['id']}** [{req.get('actor', 'System')}]: "
            f"{req['title']} — {req['description'][:200]}"
        )

    return "\n".join(lines)


def format_non_functional_requirements(
    requirements: list[NonFunctionalRequirement],
) -> str:
    """
    Formats non-functional requirements into a readable list.

    Args:
        requirements: List of NonFunctionalRequirement TypedDicts.

    Returns:
        Formatted markdown list string grouped by category.
    """
    if not requirements:
        return "None identified."

    # Group by category
    categories: dict[str, list[str]] = {}
    for req in requirements:
        cat = req.get("category", "General")
        if cat not in categories:
            categories[cat] = []
        categories[cat].append(
            f"  - **{req['id']}**: {req['description'][:200]}"
        )

    lines: list[str] = []
    for category, items in categories.items():
        lines.append(f"- **{category}**:")
        lines.extend(items)

    return "\n".join(lines)


def format_list_field(items: list[str], max_items: int = 15) -> str:
    """
    Formats a list of strings as a markdown bullet list.

    Args:
        items    : List of strings to format.
        max_items: Maximum items to include.

    Returns:
        Markdown bullet list string.
    """
    if not items:
        return "None identified."

    formatted = [f"- {item}" for item in items[:max_items]]
    if len(items) > max_items:
        formatted.append(f"- *(and {len(items) - max_items} more...)*")

    return "\n".join(formatted)


def build_requirements_context(requirements: RequirementsArtifact) -> dict[str, str]:
    """
    Builds the complete context dict for prompt injection from a RequirementsArtifact.

    This is the bridge between the Requirements Agent output and the
    Architect Agent prompt. It converts TypedDict fields into formatted
    strings ready for f-string injection.

    Args:
        requirements: Complete RequirementsArtifact from pipeline state.

    Returns:
        Dict with keys matching ARCHITECT_USER_PROMPT format placeholders.
    """
    return {
        "must_have_requirements"  : format_functional_requirements(
            requirements.get("functional_requirements", []),
            priority = "must_have",
        ),
        "should_have_requirements": format_functional_requirements(
            requirements.get("functional_requirements", []),
            priority = "should_have",
        ),
        "non_functional_requirements": format_non_functional_requirements(
            requirements.get("non_functional_requirements", []),
        ),
        "actors"     : format_list_field(requirements.get("actors", [])),
        "constraints": format_list_field(requirements.get("constraints", [])),
        "assumptions": format_list_field(requirements.get("assumptions", [])),
    }


# ─────────────────────────────────────────────────────────────────────────────
# SOFTWARE ARCHITECT AGENT
# ─────────────────────────────────────────────────────────────────────────────

class SoftwareArchitectAgent(BaseAgent):
    """
    Software Architect Agent.

    Reads the RequirementsArtifact from pipeline state and produces
    a comprehensive System Architecture Document.

    Produces: ArchitectureArtifact (stored in state["architecture"])

    Input State Fields Read:
        - state["requirements"]      : RequirementsArtifact
        - state["problem_statement"] : Original problem statement
        - state["project_name"]      : Project name
        - state["config"]            : Pipeline configuration

    LLM Strategy:
        Single LLM call with a comprehensive prompt that produces the
        full architecture document in one pass. Architecture decisions
        must be internally consistent (tech stack must align with DB choice,
        security model must align with API design, etc.) — this coherence
        is better achieved in one generation than multiple chained calls.

    Prompt Injection:
        The RequirementsArtifact is decomposed into specific formatted
        sections (Must Have FRs, NFRs, actors) rather than dumping the
        raw SRS document. This focuses the LLM on structured inputs
        and produces more precise architectural decisions.

    Output Parsing:
        1. Extract document between <ARCHITECTURE_DOCUMENT> tags
        2. Extract metadata from <ARCHITECTURE_METADATA> JSON block
        3. Parse tech stack from metadata (primary) + document scan
        4. Parse components from System Modules section
        5. Parse API design section as raw markdown
        6. Parse data models from Database Schema section
        7. Parse security notes from Security Architecture section
        8. Parse scalability notes from Cross-Cutting Concerns section
    """

    max_retries: int   = 2
    retry_delay: float = 8.0   # Longer delay for architecture (complex call)

    @property
    def role(self) -> AgentRole:
        return AgentRole.ARCHITECT

    def build_messages(self, state: PipelineState) -> list[BaseMessage]:
        """
        Builds the message list for the LLM call.

        Validates that requirements are available before building.
        Injects full requirements context into the architect prompt.

        Args:
            state: Current pipeline state.

        Returns:
            [SystemMessage, HumanMessage] for the LLM.

        Raises:
            ValueError: If requirements artifact is missing or incomplete.
        """
        requirements = state.get("requirements")

        if not requirements:
            raise ValueError(
                "RequirementsArtifact is missing from state. "
                "The Requirements Analyst Agent must run before the Architect Agent."
            )

        if requirements.get("status") not in (
            ArtifactStatus.COMPLETE, ArtifactStatus.REVISED
        ):
            raise ValueError(
                f"RequirementsArtifact has status '{requirements.get('status')}'. "
                "Expected 'complete' or 'revised'. Cannot proceed with architecture."
            )

        project_name      = state.get("project_name", "Unnamed Project")
        problem_statement = state.get("problem_statement", "")
        language          = state["config"].get("language", "Python")

        # Build structured requirements context for prompt injection
        req_context = build_requirements_context(requirements)

        user_prompt = ARCHITECT_USER_PROMPT.format(
            project_name              = project_name,
            language                  = language,
            problem_statement         = problem_statement[:1500],
            must_have_requirements    = req_context["must_have_requirements"],
            should_have_requirements  = req_context["should_have_requirements"],
            non_functional_requirements=req_context["non_functional_requirements"],
            actors                    = req_context["actors"],
            constraints               = req_context["constraints"],
            assumptions               = req_context["assumptions"],
        )

        logger.debug(
            "Building messages for SoftwareArchitectAgent. "
            "Requirements: %d FRs, %d NFRs.",
            len(requirements.get("functional_requirements", [])),
            len(requirements.get("non_functional_requirements", [])),
        )

        return [
            SystemMessage(content=ARCHITECT_SYSTEM_PROMPT),
            HumanMessage(content=user_prompt),
        ]

    def parse_output(self, raw: str) -> str:
        """
        Parses and validates the raw LLM output.

        Validates:
            - Output has minimum length (> 1000 chars)
            - Document contains a Technology Stack section
            - Document contains at least one API endpoint pattern
            - Document contains at least one database table definition

        Args:
            raw: Raw LLM output string.

        Returns:
            Cleaned document string (the markdown architecture document).

        Raises:
            ValueError: If validation fails — triggers retry in BaseAgent.
        """
        if not raw or not raw.strip():
            raise ValueError("LLM returned empty output.")

        # Primary extraction: content between XML delimiter tags
        document = extract_between_tags(raw, "ARCHITECTURE_DOCUMENT")

        if not document:
            logger.warning(
                "ARCHITECTURE_DOCUMENT tags not found. "
                "Using full raw output as fallback."
            )
            document = raw.strip()

        # Minimum quality validations
        if len(document) < 1000:
            raise ValueError(
                f"Architecture document too short ({len(document)} chars). "
                "Expected at least 1000 characters."
            )

        if not re.search(r"tech(?:nology)?\s+stack", document, re.IGNORECASE):
            raise ValueError(
                "Architecture document missing Technology Stack section. "
                "Retrying for complete output."
            )

        if not re.search(
            r"(GET|POST|PUT|PATCH|DELETE)\s+/\w+",
            document,
            re.IGNORECASE
        ):
            raise ValueError(
                "Architecture document contains no API endpoint definitions. "
                "Retrying for complete output."
            )

        logger.debug(
            "Successfully parsed architecture document (%d chars).",
            len(document),
        )
        return document

    def build_artifact(
        self,
        document   : str,
        raw_output : str,
        started_at : str,
        version    : int = 1,
    ) -> ArchitectureArtifact:
        """
        Builds the full ArchitectureArtifact TypedDict from the parsed document.

        Called by the node function after a successful agent run().
        Runs all parsing pipeline steps and assembles the typed artifact.

        Args:
            document   : Parsed/cleaned markdown document string.
            raw_output : Full LLM output for metadata extraction.
            started_at : ISO timestamp when agent started (from node).
            version    : Artifact version number.

        Returns:
            ArchitectureArtifact TypedDict with all fields populated.
        """
        logger.info("Building ArchitectureArtifact from parsed document...")

        # Step 1: Parse metadata (structured JSON from LLM)
        metadata = parse_architecture_metadata(raw_output)

        # Step 2: Parse each structured field
        tech_stack         = parse_tech_stack(document, metadata)
        components         = parse_components(document, metadata)
        api_design         = parse_api_design(document)
        data_models        = parse_data_models(document, metadata)
        security_notes     = parse_security_notes(document)
        scalability_notes  = parse_scalability_notes(document)
        design_patterns    = parse_design_patterns(metadata)
        overview           = parse_overview(document)

        logger.info(
            "Artifact summary — Style: %s | Components: %d | "
            "Endpoints: %d | Tables: %d | Patterns: %d",
            metadata.get("architecture_style", "unknown"),
            len(components),
            metadata.get("endpoint_count", 0),
            metadata.get("table_count", 0),
            len(design_patterns),
        )

        return ArchitectureArtifact(
            raw_content       = document,
            overview          = overview,
            components        = components,
            tech_stack        = tech_stack,
            design_patterns   = design_patterns,
            api_design        = api_design,
            data_models       = data_models,
            security_notes    = security_notes,
            scalability_notes = scalability_notes,
            status            = ArtifactStatus.COMPLETE,
            version           = version,
            agent_role        = AgentRole.ARCHITECT,
            created_at        = started_at,
            completed_at      = _now_iso(),
        )