"""
Business Analyst Agent.

Reads the user's raw problem statement and produces a structured
requirements document with functional requirements, user stories,
and acceptance criteria.
"""

from __future__ import annotations

import time
from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage

from app.agents.base_agent import BaseAgent
from app.utils.logger import get_logger

logger = get_logger(__name__)

SYSTEM_PROMPT = """
You are a Senior Business Analyst. Analyse the given problem statement
and produce a structured requirements document.

Return ONLY valid JSON with this exact structure:
{
  "requirements_document": "# Requirements Document\\n\\n## Overview\\n...",
  "clarification_questions": ["question 1", "question 2"],
  "metadata": {
    "entities": ["entity1", "entity2"],
    "user_roles": ["role1", "role2"],
    "functional_requirements": ["req1", "req2"],
    "non_functional_requirements": ["req1", "req2"]
  }
}

The requirements_document must be a complete Markdown document including:
- Project Overview
- Functional Requirements (numbered list)
- Non-Functional Requirements
- User Stories (As a... I want... So that...)
- Acceptance Criteria
- Assumptions and Constraints

Do NOT wrap the JSON in markdown fences.
Do NOT include any text outside the JSON object.
"""


class BAAgent(BaseAgent):
    """Business Analyst Agent that generates structured requirements.

    Attributes:
        llm: Language model instance.
    """

    def __init__(self, llm: Any) -> None:
        """Initialise the BA Agent.

        Args:
            llm: LangChain-compatible language model.
        """
        super().__init__(
            llm=llm,
            agent_name="BAAgent",
            temperature=0.3,
        )

    def run(self, state: dict[str, Any]) -> dict[str, Any]:
        """Generate requirements from the problem statement in state.

        Args:
            state: Current pipeline state containing user_requirements.

        Returns:
            Updated state with requirements_document and metadata.
        """
        start_time = time.perf_counter()
        problem    = state.get("user_requirements", "")
        project    = state.get("project_name", "Project")

        logger.info("BAAgent running for project: %s", project)

        messages = [
            SystemMessage(content=SYSTEM_PROMPT),
            HumanMessage(content=(
                f"Project Name: {project}\n\n"
                f"Problem Statement:\n{problem}\n\n"
                f"Generate the complete requirements document now."
            )),
        ]

        raw = self._safe_invoke(messages)

        try:
            parsed = self._extract_json(raw)
        except ValueError:
            # Fallback: use the raw text as the requirements document
            logger.warning("BAAgent: JSON parse failed, using raw text as document")
            parsed = {
                "requirements_document": raw,
                "clarification_questions": [],
                "metadata": {},
            }

        elapsed = round(time.perf_counter() - start_time, 2)

        # Write outputs into state
        updated = dict(state)
        updated["requirements_document"]             = parsed.get("requirements_document", raw)
        updated["requirements_metadata"]             = parsed.get("metadata", {})
        updated["requirements_clarification_questions"] = parsed.get("clarification_questions", [])
        updated["requirements_elapsed_seconds"]      = elapsed

        # Update agent tracking
        completed = list(updated.get("completed_agents", []))
        if "requirements" not in completed:
            completed.append("requirements")
        updated["completed_agents"]      = completed
        updated["current_agent"]         = "requirements"
        updated["last_completed_agent"]  = "requirements"

        logger.info(
            "BAAgent completed in %.1fs — doc length: %d chars",
            elapsed,
            len(updated["requirements_document"]),
        )
        return updated