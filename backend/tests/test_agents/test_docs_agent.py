"""
Unit and integration tests for the Documentation Agent (DocsAgent).

Test groups:
  1. Unit tests  – pure logic, no LLM calls
  2. Integration – real prompt formatting, fully mocked LLM
  3. Edge cases  – error paths, malformed responses, missing state keys
"""

from __future__ import annotations

import json
from typing import Any
from unittest.mock import MagicMock

import pytest
from langchain_openai import ChatOpenAI

from app.agents.docs_agent import DocsAgent
from app.utils.exceptions import AgentExecutionError, InvalidLLMResponseError


# ---------------------------------------------------------------------------
# Fixtures & helpers
# ---------------------------------------------------------------------------

def _readme_response() -> dict[str, Any]:
    return {
        "document_type": "readme",
        "file_name": "README.md",
        "title": "Test Project",
        "summary": "Overview of the project.",
        "word_count_estimate": 300,
        "sections_covered": ["Overview", "Quick Start"],
        "content": "# Test Project\n\nThis is the README.",
        "assumptions": ["Python 3.11 assumed."],
        "warnings": [],
    }


def _installation_response() -> dict[str, Any]:
    return {
        "document_type": "installation",
        "file_name": "INSTALLATION_GUIDE.md",
        "title": "Installation Guide",
        "summary": "How to install.",
        "word_count_estimate": 500,
        "sections_covered": ["Prerequisites", "Backend Setup"],
        "content": "# Installation Guide\n\nSteps here.",
        "assumptions": [],
        "warnings": ["Docker required for compose setup."],
    }


def _api_response() -> dict[str, Any]:
    return {
        "document_type": "api_reference",
        "file_name": "API_REFERENCE.md",
        "title": "API Reference",
        "summary": "All endpoints.",
        "word_count_estimate": 800,
        "sections_covered": ["Endpoints"],
        "content": "# API Reference\n\n## GET /health",
        "assumptions": [],
        "warnings": [],
    }


def _dev_guide_response() -> dict[str, Any]:
    return {
        "document_type": "developer_guide",
        "file_name": "DEVELOPER_GUIDE.md",
        "title": "Developer Guide",
        "summary": "For contributors.",
        "word_count_estimate": 1200,
        "sections_covered": ["Architecture Overview", "Adding a Feature"],
        "content": "# Developer Guide\n\nArchitecture explained here.",
        "assumptions": [],
        "warnings": [],
    }


def _index_response() -> dict[str, Any]:
    return {
        "document_type": "index",
        "file_name": "index.md",
        "title": "Documentation Portal",
        "summary": "Navigation index.",
        "word_count_estimate": 150,
        "sections_covered": ["Documentation Map", "Getting Started"],
        "content": "# Welcome\n\nNavigation here.",
        "assumptions": [],
        "warnings": [],
    }


ALL_RESPONSES = [
    _readme_response(),
    _installation_response(),
    _api_response(),
    _dev_guide_response(),
    _index_response(),
]


def _make_mock_llm(responses: list[dict] | None = None) -> MagicMock:
    """Build a MagicMock cycling through multiple response dicts."""
    payloads = responses if responses is not None else ALL_RESPONSES
    mock_llm = MagicMock(spec=ChatOpenAI)
    mock_responses = []
    for payload in payloads:
        mock_response = MagicMock()
        mock_response.content = json.dumps(payload)
        mock_responses.append(mock_response)
    mock_llm.invoke.side_effect = mock_responses
    return mock_llm


def _make_agent(mock_llm: MagicMock | None = None) -> DocsAgent:
    """Construct a DocsAgent with an optional mock LLM."""
    return DocsAgent(llm=mock_llm or _make_mock_llm(), temperature=0.0)


MINIMAL_STATE: dict[str, Any] = {
    "project_id": "proj-001",
    "project_name": "TestProject",
    "project_description": "A project for testing.",
    "requirements_document": "## Requirements\n- User CRUD",
    "architecture_document": "## Architecture\n- FastAPI + SQLite",
    "generated_code_document": json.dumps({
        "agent": "DeveloperAgent",
        "files": [
            {
                "file_path": "backend/app/api/routes/project_routes.py",
                "description": "Project routes",
                "language": "python",
                "dependencies": ["fastapi"],
                "content": (
                    'from fastapi import APIRouter\n'
                    'import os\n'
                    'SECRET = os.getenv("SECRET_KEY")\n'
                    'router = APIRouter()\n'
                ),
            },
            {
                "file_path": "backend/app/api/schemas/project_schemas.py",
                "description": "Project schemas",
                "language": "python",
                "dependencies": ["pydantic"],
                "content": "from pydantic import BaseModel\n",
            },
        ],
        "implementation_notes": ["Used async SQLAlchemy."],
        "missing_information": [],
    }),
    "test_document": json.dumps({
        "test_files": [
            {
                "file_path": "tests/test_api/test_project_routes.py",
                "description": "Tests for project routes.",
                "content": "def test_health(): pass",
            }
        ],
        "potential_bugs": [],
        "test_count": 1,
    }),
    "completed_agents": ["ba", "architect", "developer", "tester"],
    "pipeline_status": "running",
}


# ---------------------------------------------------------------------------
# Group 1: Unit tests – static helpers, no LLM calls
# ---------------------------------------------------------------------------


class TestNormaliseDocFile:
    """Tests for DocsAgent._normalise_doc_file."""

    def test_all_fields_present_passes_through(self) -> None:
        raw = _readme_response()
        result = DocsAgent._normalise_doc_file(raw)
        assert result["document_type"] == "readme"
        assert result["file_name"] == "README.md"
        assert result["content"] == raw["content"]

    def test_missing_fields_get_defaults(self) -> None:
        result = DocsAgent._normalise_doc_file({})
        assert result["document_type"] == "unknown"
        assert result["file_name"] == "document.md"
        assert result["content"] == ""
        assert result["sections_covered"] == []
        assert result["assumptions"] == []
        assert result["warnings"] == []


class TestExtractFilesContent:
    """Tests for DocsAgent._extract_files_content."""

    def test_filters_by_keyword(self) -> None:
        files = [
            {"file_path": "app/routes/user.py", "content": "# routes"},
            {"file_path": "app/models/user.py", "content": "# models"},
        ]
        result = DocsAgent._extract_files_content(files, "routes")
        assert "# routes" in result
        assert "# models" not in result

    def test_empty_list_returns_empty_string(self) -> None:
        result = DocsAgent._extract_files_content([], "routes")
        assert result == ""

    def test_no_match_returns_empty_string(self) -> None:
        files = [{"file_path": "app/models/user.py", "content": "# models"}]
        result = DocsAgent._extract_files_content(files, "routes")
        assert result == ""


class TestExtractEnvVariables:
    """Tests for DocsAgent._extract_env_variables."""

    def test_detects_os_getenv(self) -> None:
        files = [{"file_path": "config.py", "content": 'os.getenv("SECRET_KEY")'}]
        result = DocsAgent._extract_env_variables(files)
        assert "SECRET_KEY" in result

    def test_detects_os_environ(self) -> None:
        files = [{"file_path": "config.py", "content": 'os.environ["DATABASE_URL"]'}]
        result = DocsAgent._extract_env_variables(files)
        assert "DATABASE_URL" in result

    def test_no_env_vars_returns_none_detected(self) -> None:
        files = [{"file_path": "utils.py", "content": "def helper(): pass"}]
        result = DocsAgent._extract_env_variables(files)
        assert result == "None detected."

    def test_deduplicates_repeated_vars(self) -> None:
        content = 'os.getenv("API_KEY")\nos.getenv("API_KEY")\n'
        files = [{"file_path": "a.py", "content": content}]
        result = DocsAgent._extract_env_variables(files)
        assert result.count("API_KEY") == 1


class TestExtractTestSummary:
    """Tests for DocsAgent._extract_test_summary."""

    def test_empty_string_returns_no_tests(self) -> None:
        result = DocsAgent._extract_test_summary("")
        assert "No tests" in result

    def test_valid_json_lists_file_paths(self) -> None:
        test_doc = json.dumps({
            "test_files": [
                {"file_path": "tests/test_api.py", "description": "API tests"}
            ],
            "potential_bugs": [],
        })
        result = DocsAgent._extract_test_summary(test_doc)
        assert "tests/test_api.py" in result
        assert "API tests" in result

    def test_invalid_json_returns_fallback(self) -> None:
        result = DocsAgent._extract_test_summary("not json at all")
        assert "could not be parsed" in result.lower()

    def test_empty_test_files_list(self) -> None:
        test_doc = json.dumps({"test_files": [], "potential_bugs": []})
        result = DocsAgent._extract_test_summary(test_doc)
        assert "No test files" in result


class TestBuildDocSummaries:
    """Tests for DocsAgent._build_doc_summaries."""

    def test_formats_each_doc(self) -> None:
        docs = [
            {
                "file_name": "README.md",
                "title": "Overview",
                "summary": "Project overview.",
                "sections_covered": ["Intro", "Setup"],
            }
        ]
        result = DocsAgent._build_doc_summaries(docs)
        assert "README.md" in result
        assert "Overview" in result
        assert "Intro" in result

    def test_empty_list_returns_empty_string(self) -> None:
        result = DocsAgent._build_doc_summaries([])
        assert result == ""


class TestWriteToState:
    """Tests for DocsAgent._write_to_state."""

    def _make_doc_files(self) -> list[dict[str, Any]]:
        return [
            {**_readme_response()},
            {**_installation_response()},
            {**_api_response()},
            {**_dev_guide_response()},
            {**_index_response()},
        ]

    def test_adds_all_primary_keys(self) -> None:
        doc_files = self._make_doc_files()
        result = DocsAgent._write_to_state(
            state={"completed_agents": []},
            documentation_document='{"documents": []}',
            doc_files=doc_files,
            assumptions=["assume x"],
            warnings=["warn y"],
            elapsed_seconds=10.0,
        )
        assert "documentation_document" in result
        assert "documentation_files" in result
        assert "documentation_file_names" in result
        assert "documentation_markdown_map" in result
        assert "docs_assumptions" in result
        assert "docs_warnings" in result
        assert "docs_elapsed_seconds" in result

    def test_adds_individual_content_keys(self) -> None:
        doc_files = self._make_doc_files()
        result = DocsAgent._write_to_state(
            state={},
            documentation_document="{}",
            doc_files=doc_files,
            assumptions=[],
            warnings=[],
            elapsed_seconds=0.0,
        )
        assert "readme_content" in result
        assert "installation_guide_content" in result
        assert "api_reference_content" in result
        assert "developer_guide_content" in result
        assert "docs_index_content" in result

    def test_sets_pipeline_status_completed(self) -> None:
        result = DocsAgent._write_to_state(
            state={"pipeline_status": "running"},
            documentation_document="{}",
            doc_files=[],
            assumptions=[],
            warnings=[],
            elapsed_seconds=0.0,
        )
        assert result["pipeline_status"] == "completed"

    def test_appends_docs_to_completed_agents(self) -> None:
        result = DocsAgent._write_to_state(
            state={"completed_agents": ["ba", "architect", "developer", "tester"]},
            documentation_document="{}",
            doc_files=[],
            assumptions=[],
            warnings=[],
            elapsed_seconds=0.0,
        )
        assert "docs" in result["completed_agents"]

    def test_does_not_duplicate_docs_in_completed(self) -> None:
        result = DocsAgent._write_to_state(
            state={"completed_agents": ["docs"]},
            documentation_document="{}",
            doc_files=[],
            assumptions=[],
            warnings=[],
            elapsed_seconds=0.0,
        )
        assert result["completed_agents"].count("docs") == 1

    def test_markdown_map_populated_correctly(self) -> None:
        doc_files = [_readme_response()]
        result = DocsAgent._write_to_state(
            state={},
            documentation_document="{}",
            doc_files=doc_files,
            assumptions=[],
            warnings=[],
            elapsed_seconds=0.0,
        )
        assert "README.md" in result["documentation_markdown_map"]
        assert "# Test Project" in result["documentation_markdown_map"]["README.md"]


# ---------------------------------------------------------------------------
# Group 2: Integration tests – real agent with mocked LLM
# ---------------------------------------------------------------------------


class TestDocsAgentRun:
    """Integration tests for DocsAgent.run()."""

    def test_run_returns_updated_state(self) -> None:
        agent = _make_agent()
        result = agent.run(dict(MINIMAL_STATE))
        assert isinstance(result, dict)
        assert "documentation_document" in result
        assert "documentation_files" in result
        assert result["last_completed_agent"] == "docs"
        assert "docs" in result["completed_agents"]

    def test_five_documents_generated(self) -> None:
        agent = _make_agent()
        result = agent.run(dict(MINIMAL_STATE))
        assert len(result["documentation_files"]) == 5

    def test_documentation_document_is_valid_json(self) -> None:
        agent = _make_agent()
        result = agent.run(dict(MINIMAL_STATE))
        doc = json.loads(result["documentation_document"])
        assert "documents" in doc
        assert "agent" in doc
        assert doc["agent"] == "DocsAgent"

    def test_document_count_in_json_matches_list(self) -> None:
        agent = _make_agent()
        result = agent.run(dict(MINIMAL_STATE))
        doc = json.loads(result["documentation_document"])
        assert doc["total_documents_generated"] == len(result["documentation_files"])

    def test_llm_called_five_times(self) -> None:
        mock_llm = _make_mock_llm()
        agent = _make_agent(mock_llm)
        agent.run(dict(MINIMAL_STATE))
        assert mock_llm.invoke.call_count == 5

    def test_readme_content_populated(self) -> None:
        agent = _make_agent()
        result = agent.run(dict(MINIMAL_STATE))
        assert "readme_content" in result
        assert len(result["readme_content"]) > 0

    def test_all_individual_content_keys_populated(self) -> None:
        agent = _make_agent()
        result = agent.run(dict(MINIMAL_STATE))
        for key in [
            "readme_content",
            "installation_guide_content",
            "api_reference_content",
            "developer_guide_content",
            "docs_index_content",
        ]:
            assert key in result, f"Missing key: {key}"
            assert isinstance(result[key], str)

    def test_pipeline_status_set_to_completed(self) -> None:
        agent = _make_agent()
        result = agent.run(dict(MINIMAL_STATE))
        assert result["pipeline_status"] == "completed"

    def test_elapsed_seconds_is_positive_float(self) -> None:
        agent = _make_agent()
        result = agent.run(dict(MINIMAL_STATE))
        assert isinstance(result["docs_elapsed_seconds"], float)
        assert result["docs_elapsed_seconds"] >= 0.0

    def test_pass_summaries_has_five_entries(self) -> None:
        agent = _make_agent()
        result = agent.run(dict(MINIMAL_STATE))
        doc = json.loads(result["documentation_document"])
        assert len(doc["pass_summaries"]) == 5

    def test_assumptions_aggregated(self) -> None:
        agent = _make_agent()
        result = agent.run(dict(MINIMAL_STATE))
        # README response has one assumption
        assert "Python 3.11 assumed." in result["docs_assumptions"]

    def test_warnings_aggregated(self) -> None:
        agent = _make_agent()
        result = agent.run(dict(MINIMAL_STATE))
        # Installation response has one warning
        assert "Docker required for compose setup." in result["docs_warnings"]


# ---------------------------------------------------------------------------
# Group 3: Edge cases & error handling
# ---------------------------------------------------------------------------


class TestDocsAgentErrorHandling:
    """Error path and edge-case tests."""

    def test_missing_architecture_raises_agent_error(self) -> None:
        state = {**MINIMAL_STATE, "architecture_document": ""}
        agent = _make_agent()
        with pytest.raises(AgentExecutionError) as exc_info:
            agent.run(state)
        assert "architecture_document" in str(exc_info.value)

    def test_missing_generated_code_raises_agent_error(self) -> None:
        state = {**MINIMAL_STATE, "generated_code_document": ""}
        agent = _make_agent()
        with pytest.raises(AgentExecutionError) as exc_info:
            agent.run(state)
        assert "generated_code_document" in str(exc_info.value)

    def test_llm_returns_json_missing_content_key(self) -> None:
        bad_response = {"document_type": "readme", "file_name": "README.md"}
        mock_llm = _make_mock_llm([bad_response] * 5)
        agent = _make_agent(mock_llm)
        with pytest.raises(AgentExecutionError):
            agent.run(dict(MINIMAL_STATE))

    def test_llm_returns_plain_text_raises_error(self) -> None:
        mock_llm = MagicMock(spec=ChatOpenAI)
        mock_response = MagicMock()
        mock_response.content = "Here is your README! (not JSON)"
        mock_llm.invoke.return_value = mock_response
        agent = _make_agent(mock_llm)
        with pytest.raises(AgentExecutionError):
            agent.run(dict(MINIMAL_STATE))

    def test_state_without_test_document_still_succeeds(self) -> None:
        state = {**MINIMAL_STATE, "test_document": ""}
        mock_llm = _make_mock_llm()
        agent = _make_agent(mock_llm)
        result = agent.run(state)
        # Should succeed; test_files_summary will be "No tests generated."
        assert "documentation_document" in result

    def test_state_without_requirements_uses_fallback(self) -> None:
        state = {**MINIMAL_STATE, "requirements_document": ""}
        mock_llm = _make_mock_llm()
        agent = _make_agent(mock_llm)
        result = agent.run(state)
        assert "documentation_document" in result

    def test_assumptions_deduplicated_across_passes(self) -> None:
        """Same assumption from multiple passes should appear once."""
        repeated_assumption = "Python 3.11 assumed."
        responses_with_shared_assumption = []
        for base in ALL_RESPONSES:
            resp = dict(base)
            resp["assumptions"] = [repeated_assumption]
            responses_with_shared_assumption.append(resp)

        mock_llm = _make_mock_llm(responses_with_shared_assumption)
        agent = _make_agent(mock_llm)
        result = agent.run(dict(MINIMAL_STATE))
        assert result["docs_assumptions"].count(repeated_assumption) == 1

    def test_extract_json_from_fenced_response(self) -> None:
        """Agent should salvage JSON wrapped in markdown fences."""
        payload = _readme_response()
        fenced = f"```json\n{json.dumps(payload)}\n```"
        mock_llm = MagicMock(spec=ChatOpenAI)

        side_effects: list[MagicMock] = []
        for i, resp in enumerate(ALL_RESPONSES):
            mr = MagicMock()
            mr.content = fenced if i == 0 else json.dumps(resp)
            side_effects.append(mr)
        mock_llm.invoke.side_effect = side_effects

        agent = _make_agent(mock_llm)
        result = agent.run(dict(MINIMAL_STATE))
        assert "readme_content" in result