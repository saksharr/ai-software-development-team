"""
Full pipeline graph integration tests.

These tests exercise the complete graph topology using mocked agents.
All LLM calls are intercepted – no real API calls are made.
"""

from __future__ import annotations

import json
from typing import Any
from unittest.mock import MagicMock, patch

import pytest

from app.orchestrator.graph_builder import (
    EDGE_REGISTRY,
    NODE_REGISTRY,
    build_graph,
    get_graph_metadata,
)
from app.orchestrator.state import (
    AgentState,
    get_pipeline_progress,
    make_initial_state,
    validate_state_transition,
)

# ─────────────────────────────────────────────────────────────────────────────
# Fixtures
# ─────────────────────────────────────────────────────────────────────────────

SAMPLE_PROJECT = {
    "project_id":          "test-001",
    "project_name":        "TestProject",
    "project_description": "A test project.",
    "user_requirements":   "Build a REST API with CRUD for users and products.",
}


def _make_initial_state() -> AgentState:
    return make_initial_state(**SAMPLE_PROJECT)


def _mock_agent_output(agent_name: str) -> dict[str, Any]:
    """Generate a minimal but valid agent output for a given agent."""
    base = {
        "requirements": {
            "requirements_document":   "## Requirements\n- User CRUD\n- Auth",
            "requirements_metadata":   {"entities": ["User"]},
            "requirements_clarification_questions": [],
            "requirements_elapsed_seconds": 1.0,
            "completed_agents": ["requirements"],
            "last_completed_agent": "requirements",
            "current_agent": "requirements",
        },
        "architect": {
            "architecture_document":  "## Architecture\n- FastAPI + SQLite",
            "architecture_metadata":  {"tech_stack": {"backend": "FastAPI"}},
            "architect_open_questions": [],
            "architect_elapsed_seconds": 1.5,
            "completed_agents": ["requirements", "architect"],
            "last_completed_agent": "architect",
            "current_agent": "architect",
        },
        "developer": {
            "generated_code_document": json.dumps({
                "agent": "DeveloperAgent",
                "files": [{"file_path": "app/main.py", "content": "# main"}],
                "implementation_notes": [],
                "missing_information": [],
            }),
            "generated_files":      [{"file_path": "app/main.py"}],
            "generated_file_paths": ["app/main.py"],
            "developer_implementation_notes": [],
            "developer_missing_info": [],
            "developer_elapsed_seconds": 5.0,
            "completed_agents": ["requirements", "architect", "developer"],
            "last_completed_agent": "developer",
            "current_agent": "developer",
        },
        "tester": {
            "test_document": json.dumps({
                "test_files": [{"file_path": "tests/test_main.py", "content": "def test_x(): pass"}],
                "potential_bugs": [],
                "test_count": 1,
            }),
            "test_files":              [{"file_path": "tests/test_main.py"}],
            "test_coverage_estimate":  "High",
            "potential_bugs":          [],
            "tester_elapsed_seconds":  2.0,
            "completed_agents": ["requirements", "architect", "developer", "tester"],
            "last_completed_agent": "tester",
            "current_agent": "tester",
        },
        "docs": {
            "documentation_document": json.dumps({
                "agent": "DocsAgent",
                "documents": [{"file_name": "README.md", "document_type": "readme", "content": "# Readme"}],
            }),
            "documentation_files":       [{"file_name": "README.md"}],
            "documentation_file_names":  ["README.md"],
            "documentation_markdown_map": {"README.md": "# Readme"},
            "readme_content":            "# Readme",
            "docs_elapsed_seconds":      3.0,
            "pipeline_status":           "completed",
            "completed_agents": ["requirements", "architect", "developer", "tester", "docs"],
            "last_completed_agent": "docs",
            "current_agent": "docs",
        },
    }
    return base[agent_name]


# ─────────────────────────────────────────────────────────────────────────────
# Graph topology tests
# ─────────────────────────────────────────────────────────────────────────────

class TestGraphTopology:
    """Tests for graph structure – no LLM calls."""

    def test_node_registry_has_five_nodes(self) -> None:
        assert len(NODE_REGISTRY) == 5

    def test_node_registry_names_correct(self) -> None:
        names = [n for n, _ in NODE_REGISTRY]
        assert names == ["requirements", "architect", "developer", "tester", "docs"]

    def test_edge_registry_has_five_entries(self) -> None:
        assert len(EDGE_REGISTRY) == 5

    def test_edge_sources_match_node_names(self) -> None:
        node_names = {n for n, _ in NODE_REGISTRY}
        for source, _, _ in EDGE_REGISTRY:
            assert source in node_names, f"Edge source '{source}' not in NODE_REGISTRY"

    def test_get_graph_metadata_returns_all_nodes(self) -> None:
        meta = get_graph_metadata()
        assert len(meta["nodes"]) == 5

    def test_get_graph_metadata_entry_and_terminal(self) -> None:
        meta = get_graph_metadata()
        assert meta["entry_node"]    == "requirements"
        assert meta["terminal_node"] == "docs"

    def test_build_graph_returns_compiled_graph(self) -> None:
        graph = build_graph()
        assert graph is not None
        assert hasattr(graph, "invoke")
        assert hasattr(graph, "stream")


# ─────────────────────────────────────────────────────────────────────────────
# State helper tests
# ─────────────────────────────────────────────────────────────────────────────

class TestMakeInitialState:
    """Tests for make_initial_state()."""

    def test_returns_agent_state_with_correct_project_fields(self) -> None:
        state = _make_initial_state()
        assert state["project_id"]          == "test-001"
        assert state["project_name"]        == "TestProject"
        assert state["user_requirements"]   != ""

    def test_all_list_fields_initialised_empty(self) -> None:
        state = _make_initial_state()
        for key in [
            "completed_agents", "pipeline_events",
            "requirements_clarification_questions",
            "generated_files", "generated_file_paths",
            "test_files", "documentation_files",
        ]:
            assert isinstance(state.get(key), list), f"{key} should be a list"
            assert len(state[key]) == 0, f"{key} should be empty"

    def test_pipeline_status_is_pending(self) -> None:
        state = _make_initial_state()
        assert state["pipeline_status"] == "pending"

    def test_retry_count_is_zero(self) -> None:
        state = _make_initial_state()
        assert state["retry_count"] == 0

    def test_start_time_is_set(self) -> None:
        state = _make_initial_state()
        assert state.get("pipeline_start_time", "") != ""


class TestGetPipelineProgress:
    """Tests for get_pipeline_progress()."""

    def test_empty_completed_agents_gives_zero_pct(self) -> None:
        state = _make_initial_state()
        progress = get_pipeline_progress(state)
        assert progress["progress_pct"] == 0.0

    def test_one_completed_agent_gives_twenty_pct(self) -> None:
        state = _make_initial_state()
        state["completed_agents"] = ["requirements"]
        progress = get_pipeline_progress(state)
        assert progress["progress_pct"] == 20.0

    def test_all_agents_gives_one_hundred_pct(self) -> None:
        state = _make_initial_state()
        state["completed_agents"] = [
            "requirements", "architect", "developer", "tester", "docs"
        ]
        progress = get_pipeline_progress(state)
        assert progress["progress_pct"] == 100.0

    def test_progress_contains_required_keys(self) -> None:
        state = _make_initial_state()
        progress = get_pipeline_progress(state)
        for key in ["status", "current_agent", "completed_agents",
                    "progress_pct", "elapsed_seconds", "error"]:
            assert key in progress


class TestValidateStateTransition:
    """Tests for validate_state_transition()."""

    def test_valid_transition_returns_empty_errors(self) -> None:
        prev = _make_initial_state()
        curr = {**dict(prev), **_mock_agent_output("requirements")}
        errors = validate_state_transition(prev, curr, "requirements")
        assert errors == []

    def test_missing_from_completed_agents_returns_error(self) -> None:
        prev = _make_initial_state()
        curr = dict(prev)
        curr["last_completed_agent"] = "requirements"
        curr["requirements_document"] = "## Reqs"
        # Intentionally NOT adding to completed_agents
        errors = validate_state_transition(prev, curr, "requirements")
        assert any("completed_agents" in e for e in errors)

    def test_empty_primary_output_returns_error(self) -> None:
        prev = _make_initial_state()
        curr = {**dict(prev)}
        curr["completed_agents"] = ["requirements"]
        curr["last_completed_agent"] = "requirements"
        curr["requirements_document"] = ""  # empty output
        errors = validate_state_transition(prev, curr, "requirements")
        assert any("requirements_document" in e for e in errors)


# ─────────────────────────────────────────────────────────────────────────────
# Graph execution tests (mocked agents)
# ─────────────────────────────────────────────────────────────────────────────

class TestGraphExecution:
    """Integration tests for full graph execution with mocked agents."""

    def _patch_all_agents(self):
        """Context manager that patches all five agent run() methods."""
        import unittest.mock as mock

        patches = []
        agent_map = {
            "app.orchestrator.nodes.BAAgent":        "requirements",
            "app.orchestrator.nodes.ArchitectAgent": "architect",
            "app.orchestrator.nodes.DeveloperAgent": "developer",
            "app.orchestrator.nodes.TesterAgent":    "tester",
            "app.orchestrator.nodes.DocsAgent":      "docs",
        }

        class PatchContext:
            def __init__(self, agent_map: dict) -> None:
                self._agent_map = agent_map
                self._patches: list = []
                self._mocks: dict = {}

            def __enter__(self):
                for class_path, agent_name in self._agent_map.items():
                    output = _mock_agent_output(agent_name)

                    p = mock.patch(class_path)
                    mock_cls = p.start()

                    # Make run() return a state that merges in the output
                    def make_run(out: dict):
                        def run(state: dict) -> dict:
                            return {**state, **out}
                        return run

                    mock_cls.return_value.run.side_effect = make_run(output)
                    self._patches.append(p)
                    self._mocks[agent_name] = mock_cls
                return self._mocks

            def __exit__(self, *args):
                for p in self._patches:
                    p.stop()

        return PatchContext(agent_map)

    def test_full_pipeline_reaches_completed_status(self) -> None:
        """Happy path: all agents succeed → pipeline_status='completed'."""
        graph = build_graph()
        initial = _make_initial_state()

        with self._patch_all_agents():
            result = graph.invoke(dict(initial), config={"recursion_limit": 25})

        assert result["pipeline_status"] == "completed"

    def test_full_pipeline_all_agents_completed(self) -> None:
        """All five agents should appear in completed_agents."""
        graph = build_graph()
        initial = _make_initial_state()

        with self._patch_all_agents():
            result = graph.invoke(dict(initial), config={"recursion_limit": 25})

        expected = {"requirements", "architect", "developer", "tester", "docs"}
        assert expected.issubset(set(result.get("completed_agents", [])))

    def test_pipeline_fails_if_requirements_agent_raises(self) -> None:
        """If Requirements Agent raises, pipeline should be 'failed'."""
        graph = build_graph()
        initial = _make_initial_state()

        with patch("app.orchestrator.nodes.BAAgent") as mock_ba:
            from app.utils.exceptions import AgentExecutionError
            mock_ba.return_value.run.side_effect = AgentExecutionError(
                "BAAgent", "LLM refused to respond"
            )
            result = graph.invoke(dict(initial), config={"recursion_limit": 25})

        assert result["pipeline_status"] == "failed"
        assert "requirements" not in result.get("completed_agents", [])

    def test_pipeline_stops_if_requirements_document_empty(self) -> None:
        """Empty requirements_document should terminate pipeline at edge."""
        graph = build_graph()
        initial = _make_initial_state()

        with patch("app.orchestrator.nodes.BAAgent") as mock_ba:
            mock_ba.return_value.run.return_value = {
                **dict(initial),
                "requirements_document": "",   # empty → edge routes to END
                "completed_agents": ["requirements"],
                "last_completed_agent": "requirements",
            }
            result = graph.invoke(dict(initial), config={"recursion_limit": 25})

        # Architect should NOT have run
        assert "architect" not in result.get("completed_agents", [])


# ─────────────────────────────────────────────────────────────────────────────
# Edge routing tests
# ─────────────────────────────────────────────────────────────────────────────

class TestEdgeRouting:
    """Unit tests for all routing functions."""

    def _base_state(self) -> AgentState:
        return _make_initial_state()

    # route_after_requirements
    def test_route_requirements_success(self) -> None:
        from app.orchestrator.edges import route_after_requirements
        state = self._base_state()
        state["requirements_document"] = "## Requirements\n- CRUD"
        assert route_after_requirements(state) == "architect"

    def test_route_requirements_failure_status(self) -> None:
        from app.orchestrator.edges import route_after_requirements
        from langgraph.graph import END
        state = self._base_state()
        state["pipeline_status"] = "failed"
        state["requirements_document"] = "## Requirements"
        assert route_after_requirements(state) == END

    def test_route_requirements_empty_document(self) -> None:
        from app.orchestrator.edges import route_after_requirements
        from langgraph.graph import END
        state = self._base_state()
        state["requirements_document"] = ""
        assert route_after_requirements(state) == END

    # route_after_architect
    def test_route_architect_success(self) -> None:
        from app.orchestrator.edges import route_after_architect
        state = self._base_state()
        state["architecture_document"] = "## Architecture"
        assert route_after_architect(state) == "developer"

    def test_route_architect_failure(self) -> None:
        from app.orchestrator.edges import route_after_architect
        from langgraph.graph import END
        state = self._base_state()
        state["pipeline_status"] = "failed"
        assert route_after_architect(state) == END

    # route_after_developer
    def test_route_developer_success(self) -> None:
        from app.orchestrator.edges import route_after_developer
        state = self._base_state()
        state["generated_code_document"] = '{"files": []}'
        assert route_after_developer(state) == "tester"

    def test_route_developer_failure(self) -> None:
        from app.orchestrator.edges import route_after_developer
        from langgraph.graph import END
        state = self._base_state()
        state["pipeline_status"] = "failed"
        assert route_after_developer(state) == END

    # route_after_tester
    def test_route_tester_success(self) -> None:
        from app.orchestrator.edges import route_after_tester
        state = self._base_state()
        state["test_document"] = '{"test_files": []}'
        assert route_after_tester(state) == "docs"

    def test_route_tester_empty_document_still_goes_to_docs(self) -> None:
        """Tester failure is non-fatal – docs still runs."""
        from app.orchestrator.edges import route_after_tester
        state = self._base_state()
        state["test_document"] = ""
        assert route_after_tester(state) == "docs"

    def test_route_tester_pipeline_failed(self) -> None:
        from app.orchestrator.edges import route_after_tester
        from langgraph.graph import END
        state = self._base_state()
        state["pipeline_status"] = "failed"
        assert route_after_tester(state) == END

    # route_after_docs
    def test_route_docs_always_ends(self) -> None:
        from app.orchestrator.edges import route_after_docs
        from langgraph.graph import END
        state = self._base_state()
        state["pipeline_status"] = "completed"
        assert route_after_docs(state) == END

    def test_route_docs_failed_also_ends(self) -> None:
        from app.orchestrator.edges import route_after_docs
        from langgraph.graph import END
        state = self._base_state()
        state["pipeline_status"] = "failed"
        assert route_after_docs(state) == END