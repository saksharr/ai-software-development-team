"""
Unit and integration tests for the Developer Agent.

Tests are structured in three groups:
  1. Unit tests – pure logic, no LLM calls (fully mocked)
  2. Integration tests – real prompt formatting, mocked LLM
  3. Edge-case tests – error paths, malformed LLM responses
"""

from __future__ import annotations

import json
from typing import Any
from unittest.mock import MagicMock, patch

import pytest
from langchain_openai import ChatOpenAI

from app.agents.developer_agent import DeveloperAgent
from app.utils.exceptions import AgentExecutionError, InvalidLLMResponseError


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

MINIMAL_STATE: dict[str, Any] = {
    "project_id": "proj-001",
    "project_name": "TestProject",
    "project_description": "A test project for unit testing.",
    "user_requirements": "Build a REST API with CRUD for users.",
    "requirements_document": "## Requirements\n- User CRUD\n- Auth",
    "architecture_document": (
        "## Architecture\n"
        "- FastAPI backend\n"
        "- SQLite via SQLAlchemy\n"
        "- Pydantic v2 schemas\n"
        "- JWT authentication\n"
    ),
    "completed_agents": ["ba", "architect"],
    "pipeline_status": "running",
}

MOCK_LLM_RESPONSE: dict[str, Any] = {
    "summary": "Generated utility files.",
    "files": [
        {
            "file_path": "backend/app/utils/logger.py",
            "description": "Structured logging utility.",
            "language": "python",
            "dependencies": ["logging"],
            "content": (
                '"""Logger utility."""\nimport logging\n\n'
                "def get_logger(name: str) -> logging.Logger:\n"
                '    """Return a configured logger."""\n'
                "    return logging.getLogger(name)\n"
            ),
        }
    ],
    "implementation_notes": ["Used stdlib logging."],
    "missing_information": [],
}


def _make_mock_llm(response_dict: dict | None = None) -> MagicMock:
    """Build a MagicMock that mimics ChatOpenAI.invoke().

    Args:
        response_dict: JSON-serialisable dict to return as content.
            Defaults to MOCK_LLM_RESPONSE.

    Returns:
        Configured MagicMock instance.
    """
    payload = response_dict if response_dict is not None else MOCK_LLM_RESPONSE
    mock_llm = MagicMock(spec=ChatOpenAI)
    mock_response = MagicMock()
    mock_response.content = json.dumps(payload)
    mock_llm.invoke.return_value = mock_response
    return mock_llm


def _make_agent(
    mock_llm: MagicMock | None = None,
    enable_multi_pass: bool = False,
) -> DeveloperAgent:
    """Construct a DeveloperAgent with an optional mock LLM.

    Args:
        mock_llm: Pre-configured mock.  If None a fresh mock is created.
        enable_multi_pass: Whether to enable multi-pass mode.

    Returns:
        DeveloperAgent instance.
    """
    llm = mock_llm or _make_mock_llm()
    return DeveloperAgent(
        llm=llm,
        temperature=0.0,
        max_tokens=1024,
        enable_multi_pass=enable_multi_pass,
    )


# ---------------------------------------------------------------------------
# Group 1: Unit tests – no LLM calls
# ---------------------------------------------------------------------------


class TestDeduplicateFiles:
    """Tests for DeveloperAgent._deduplicate_files."""

    def test_removes_duplicate_paths_last_wins(self) -> None:
        """Later entry for same path should win."""
        files = [
            {"file_path": "a.py", "content": "v1"},
            {"file_path": "b.py", "content": "only"},
            {"file_path": "a.py", "content": "v2"},
        ]
        result = DeveloperAgent._deduplicate_files(files)
        paths = [f["file_path"] for f in result]
        assert paths.count("a.py") == 1
        assert next(f for f in result if f["file_path"] == "a.py")["content"] == "v2"

    def test_empty_list_returns_empty(self) -> None:
        """Empty input should return empty list."""
        assert DeveloperAgent._deduplicate_files([]) == []

    def test_no_duplicates_unchanged(self) -> None:
        """List with unique paths should be returned unchanged."""
        files = [
            {"file_path": "a.py", "content": "x"},
            {"file_path": "b.py", "content": "y"},
        ]
        result = DeveloperAgent._deduplicate_files(files)
        assert len(result) == 2


class TestFilesToSummary:
    """Tests for DeveloperAgent._files_to_summary."""

    def test_empty_returns_none_string(self) -> None:
        """Empty file list should return 'None'."""
        assert DeveloperAgent._files_to_summary([]) == "None"

    def test_formats_paths_and_descriptions(self) -> None:
        """Should list each file with bullet point."""
        files = [{"file_path": "app/main.py", "description": "Entry point"}]
        result = DeveloperAgent._files_to_summary(files)
        assert "app/main.py" in result
        assert "Entry point" in result
        assert "•" in result


class TestExtractJsonFromResponse:
    """Tests for DeveloperAgent._extract_json_from_response."""

    def test_extracts_json_from_fenced_response(self) -> None:
        """Should strip markdown fences and parse the inner JSON."""
        agent = _make_agent()
        payload = {"files": [], "summary": "ok"}
        raw = f"```json\n{json.dumps(payload)}\n```"
        result = agent._extract_json_from_response(raw)
        assert result["summary"] == "ok"

    def test_raises_on_no_json(self) -> None:
        """Should raise InvalidLLMResponseError when no JSON found."""
        agent = _make_agent()
        with pytest.raises(InvalidLLMResponseError):
            agent._extract_json_from_response("This is plain text with no JSON.")

    def test_raises_on_malformed_json(self) -> None:
        """Should raise InvalidLLMResponseError on malformed JSON."""
        agent = _make_agent()
        with pytest.raises(InvalidLLMResponseError):
            agent._extract_json_from_response("{bad json: [")


class TestWriteToState:
    """Tests for DeveloperAgent._write_to_state."""

    def test_adds_required_keys(self) -> None:
        """All expected keys should appear in the returned state."""
        result = DeveloperAgent._write_to_state(
            state={"completed_agents": ["ba"]},
            generated_code_document='{"files": []}',
            all_files=[],
            implementation_notes=["note1"],
            missing_info=[],
            elapsed_seconds=1.5,
        )
        assert "generated_code_document" in result
        assert "generated_files" in result
        assert "generated_file_paths" in result
        assert "developer_implementation_notes" in result
        assert "developer_elapsed_seconds" in result

    def test_appends_developer_to_completed_agents(self) -> None:
        """'developer' should be added to completed_agents."""
        result = DeveloperAgent._write_to_state(
            state={"completed_agents": ["ba", "architect"]},
            generated_code_document="{}",
            all_files=[],
            implementation_notes=[],
            missing_info=[],
            elapsed_seconds=0.0,
        )
        assert "developer" in result["completed_agents"]

    def test_does_not_duplicate_developer_in_completed(self) -> None:
        """Running twice should not add 'developer' twice."""
        result = DeveloperAgent._write_to_state(
            state={"completed_agents": ["ba", "architect", "developer"]},
            generated_code_document="{}",
            all_files=[],
            implementation_notes=[],
            missing_info=[],
            elapsed_seconds=0.0,
        )
        assert result["completed_agents"].count("developer") == 1


# ---------------------------------------------------------------------------
# Group 2: Integration tests – mocked LLM, real agent logic
# ---------------------------------------------------------------------------


class TestDeveloperAgentSinglePass:
    """Integration tests using single-pass mode (simpler flow)."""

    def test_run_returns_updated_state(self) -> None:
        """run() should return a dict containing all expected output keys."""
        agent = _make_agent(enable_multi_pass=False)
        result = agent.run(dict(MINIMAL_STATE))

        assert isinstance(result, dict)
        assert "generated_code_document" in result
        assert "generated_files" in result
        assert "generated_file_paths" in result
        assert result["last_completed_agent"] == "developer"
        assert "developer" in result["completed_agents"]

    def test_generated_code_document_is_valid_json(self) -> None:
        """generated_code_document should be parseable as JSON."""
        agent = _make_agent(enable_multi_pass=False)
        result = agent.run(dict(MINIMAL_STATE))
        doc = json.loads(result["generated_code_document"])

        assert "files" in doc
        assert "agent" in doc
        assert doc["agent"] == "DeveloperAgent"

    def test_generated_files_list_matches_document(self) -> None:
        """generated_files list should match files in the code document."""
        agent = _make_agent(enable_multi_pass=False)
        result = agent.run(dict(MINIMAL_STATE))
        doc = json.loads(result["generated_code_document"])

        assert len(result["generated_files"]) == len(doc["files"])

    def test_llm_called_once_in_single_pass(self) -> None:
        """Single-pass mode should invoke the LLM exactly once."""
        mock_llm = _make_mock_llm()
        agent = _make_agent(mock_llm=mock_llm, enable_multi_pass=False)
        agent.run(dict(MINIMAL_STATE))

        assert mock_llm.invoke.call_count == 1

    def test_missing_architecture_raises_error(self) -> None:
        """run() should raise AgentExecutionError if architecture is absent."""
        state_without_arch = {**MINIMAL_STATE, "architecture_document": ""}
        agent = _make_agent(enable_multi_pass=False)

        with pytest.raises(AgentExecutionError) as exc_info:
            agent.run(state_without_arch)

        assert "architecture_document" in str(exc_info.value)


class TestDeveloperAgentMultiPass:
    """Integration tests using multi-pass mode."""

    def test_run_multi_pass_returns_correct_keys(self) -> None:
        """Multi-pass run() should return all expected state keys."""
        agent = _make_agent(enable_multi_pass=True)
        result = agent.run(dict(MINIMAL_STATE))

        assert "generated_code_document" in result
        assert "generated_files" in result
        assert "developer_elapsed_seconds" in result

    def test_llm_called_six_times_in_multi_pass(self) -> None:
        """Multi-pass mode executes 6 LLM calls (5 focused + 1 integration)."""
        mock_llm = _make_mock_llm()
        agent = _make_agent(mock_llm=mock_llm, enable_multi_pass=True)
        agent.run(dict(MINIMAL_STATE))

        assert mock_llm.invoke.call_count == 6

    def test_multi_pass_deduplicates_files(self) -> None:
        """If multiple passes return the same file path, it should appear once."""
        # All 6 passes return the same file path
        duplicate_response = {
            **MOCK_LLM_RESPONSE,
            "files": [
                {
                    "file_path": "backend/app/utils/logger.py",
                    "description": "Logger",
                    "language": "python",
                    "dependencies": [],
                    "content": "# logger",
                }
            ],
        }
        mock_llm = _make_mock_llm(duplicate_response)
        agent = _make_agent(mock_llm=mock_llm, enable_multi_pass=True)
        result = agent.run(dict(MINIMAL_STATE))

        paths = result["generated_file_paths"]
        assert paths.count("backend/app/utils/logger.py") == 1


# ---------------------------------------------------------------------------
# Group 3: Edge-case / error-path tests
# ---------------------------------------------------------------------------


class TestDeveloperAgentErrorHandling:
    """Tests for error handling and resilience."""

    def test_llm_returns_plain_text_raises_invalid_response(self) -> None:
        """Non-JSON LLM response should raise InvalidLLMResponseError."""
        mock_llm = MagicMock(spec=ChatOpenAI)
        mock_response = MagicMock()
        mock_response.content = "Sure, here is the code you asked for! (no JSON)"
        mock_llm.invoke.return_value = mock_response

        agent = _make_agent(mock_llm=mock_llm, enable_multi_pass=False)

        with pytest.raises(AgentExecutionError):
            agent.run(dict(MINIMAL_STATE))

    def test_llm_returns_json_without_files_key(self) -> None:
        """JSON missing 'files' key should raise InvalidLLMResponseError."""
        bad_response = {"summary": "ok", "notes": []}
        mock_llm = _make_mock_llm(bad_response)
        agent = _make_agent(mock_llm=mock_llm, enable_multi_pass=False)

        with pytest.raises(AgentExecutionError):
            agent.run(dict(MINIMAL_STATE))

    def test_implementation_notes_deduplicated(self) -> None:
        """Duplicate implementation notes should be removed."""
        response_with_dupes = {
            **MOCK_LLM_RESPONSE,
            "implementation_notes": ["note A", "note A", "note B"],
        }
        mock_llm = _make_mock_llm(response_with_dupes)
        agent = _make_agent(mock_llm=mock_llm, enable_multi_pass=False)
        result = agent.run(dict(MINIMAL_STATE))

        notes = result["developer_implementation_notes"]
        assert notes.count("note A") == 1

    def test_pipeline_status_preserved_on_success(self) -> None:
        """pipeline_status from input state should be preserved on success."""
        agent = _make_agent(enable_multi_pass=False)
        result = agent.run(dict(MINIMAL_STATE))
        # Status should not have been changed to 'failed'
        assert result.get("pipeline_status") != "failed"

    def test_elapsed_seconds_is_positive_float(self) -> None:
        """developer_elapsed_seconds should be a non-negative float."""
        agent = _make_agent(enable_multi_pass=False)
        result = agent.run(dict(MINIMAL_STATE))
        assert isinstance(result["developer_elapsed_seconds"], float)
        assert result["developer_elapsed_seconds"] >= 0.0