"""
End-to-end revision loop tests.

Validates that the tester → developer revision cycle behaves correctly
across all scenarios:
  • No bugs → docs immediately
  • Severe bugs, under cap → route back to developer
  • Severe bugs, cap reached → route to docs anyway
  • Mixed severity → only severe bugs trigger revision
  • Bug IDs carried across iterations
  • Revision history populated correctly
"""

from __future__ import annotations

import json
from typing import Any
from unittest.mock import MagicMock, patch

import pytest

from app.orchestrator.state import (
    MAX_REVISION_ITERATIONS,
    AgentState,
    BugReport,
    classify_bugs,
    build_revision_context,
    build_revision_record,
    get_pipeline_progress,
    has_severe_bugs,
    make_initial_state,
    revision_limit_reached,
    should_revise,
)
from app.orchestrator.edges import (
    route_after_tester,
    route_after_developer,
    route_after_requirements,
    route_after_architect,
    route_after_docs,
)
from app.orchestrator.graph_builder import build_graph
from langgraph.graph import END


# ─────────────────────────────────────────────────────────────────────────────
# Fixtures & helpers
# ─────────────────────────────────────────────────────────────────────────────

def _base_state(max_revisions: int = 3) -> AgentState:
    """Return a minimal but complete initial state."""
    return make_initial_state(
        project_id="test-rev-001",
        project_name="RevisionTestProject",
        project_description="Testing the revision loop.",
        user_requirements="Build a REST API with CRUD.",
        max_revision_iterations=max_revisions,
    )


def _make_bug(
    severity: str,
    bug_id: str | None = None,
    file: str = "app/service.py",
    description: str = "Test bug",
) -> BugReport:
    """Construct a minimal BugReport dict."""
    return {
        "id":          bug_id or f"BUG-{severity.upper()[:3]}-001",
        "file":        file,
        "line":        42,
        "severity":    severity,
        "category":    "logic",
        "description": description,
        "suggestion":  f"Fix the {severity} issue.",
        "iteration":   0,
        "status":      "open",
    }


def _state_with_bugs(
    severe_count: int = 0,
    medium_count: int = 0,
    low_count: int = 0,
    iteration: int = 0,
    max_revisions: int = 3,
) -> AgentState:
    """Build a state that simulates post-tester output with specific bugs."""
    state = _base_state(max_revisions=max_revisions)

    severe_bugs = [_make_bug("critical", f"BUG-C-{i:03d}") for i in range(severe_count)]
    medium_bugs = [_make_bug("medium",   f"BUG-M-{i:03d}") for i in range(medium_count)]
    low_bugs    = [_make_bug("low",      f"BUG-L-{i:03d}") for i in range(low_count)]

    state["current_severe_bugs"] = severe_bugs
    state["current_medium_bugs"] = medium_bugs
    state["current_low_bugs"]    = low_bugs
    state["all_bug_reports"]     = severe_bugs + medium_bugs + low_bugs
    state["potential_bugs"]      = severe_bugs + medium_bugs + low_bugs
    state["revision_iteration"]  = iteration
    state["generated_code_document"] = '{"files": [], "implementation_notes": []}'
    state["test_document"]       = '{"test_files": [], "potential_bugs": []}'

    return state


def _make_generated_code_doc() -> str:
    return json.dumps({
        "agent": "DeveloperAgent",
        "files": [
            {"file_path": "app/main.py", "content": "# main", "description": "Entry"},
        ],
        "implementation_notes": [],
        "missing_information":  [],
    })


def _make_test_doc(bugs: list[BugReport] | None = None) -> str:
    return json.dumps({
        "test_files": [
            {"file_path": "tests/test_main.py", "content": "def test_x(): pass"},
        ],
        "potential_bugs": bugs or [],
        "test_count": 1,
    })


# ─────────────────────────────────────────────────────────────────────────────
# 1. classify_bugs() unit tests
# ─────────────────────────────────────────────────────────────────────────────

class TestClassifyBugs:
    """Tests for the classify_bugs() helper."""

    def test_critical_bug_goes_to_severe(self) -> None:
        bugs = [_make_bug("critical")]
        severe, medium, low = classify_bugs(bugs)
        assert len(severe) == 1
        assert len(medium) == 0
        assert len(low)    == 0

    def test_high_bug_goes_to_severe(self) -> None:
        bugs = [_make_bug("high")]
        severe, medium, low = classify_bugs(bugs)
        assert len(severe) == 1

    def test_medium_bug_goes_to_medium(self) -> None:
        bugs = [_make_bug("medium")]
        severe, medium, low = classify_bugs(bugs)
        assert len(severe) == 0
        assert len(medium) == 1

    def test_low_bug_goes_to_low(self) -> None:
        bugs = [_make_bug("low")]
        severe, medium, low = classify_bugs(bugs)
        assert len(low) == 1

    def test_unknown_severity_goes_to_low(self) -> None:
        bugs = [{"severity": "unknown", "id": "X"}]
        severe, medium, low = classify_bugs(bugs)
        assert len(low) == 1

    def test_mixed_bugs_classified_correctly(self) -> None:
        bugs = [
            _make_bug("critical"),
            _make_bug("high"),
            _make_bug("medium"),
            _make_bug("medium"),
            _make_bug("low"),
        ]
        severe, medium, low = classify_bugs(bugs)
        assert len(severe) == 2
        assert len(medium) == 2
        assert len(low)    == 1

    def test_empty_bug_list(self) -> None:
        severe, medium, low = classify_bugs([])
        assert severe == medium == low == []

    def test_case_insensitive_severity(self) -> None:
        bugs = [
            {"severity": "CRITICAL", "id": "B1"},
            {"severity": "High",     "id": "B2"},
            {"severity": "MEDIUM",   "id": "B3"},
        ]
        severe, medium, low = classify_bugs(bugs)
        assert len(severe) == 2
        assert len(medium) == 1


# ─────────────────────────────────────────────────────────────────────────────
# 2. State helper unit tests
# ─────────────────────────────────────────────────────────────────────────────

class TestHasSevereBugs:
    """Tests for has_severe_bugs()."""

    def test_returns_true_when_severe_bugs_present(self) -> None:
        state = _state_with_bugs(severe_count=2)
        assert has_severe_bugs(state) is True

    def test_returns_false_when_no_severe_bugs(self) -> None:
        state = _state_with_bugs(medium_count=3, low_count=2)
        assert has_severe_bugs(state) is False

    def test_returns_false_on_empty_state(self) -> None:
        state = _base_state()
        assert has_severe_bugs(state) is False


class TestRevisionLimitReached:
    """Tests for revision_limit_reached()."""

    def test_returns_false_when_under_limit(self) -> None:
        state = _state_with_bugs(iteration=1, max_revisions=3)
        assert revision_limit_reached(state) is False

    def test_returns_true_when_at_limit(self) -> None:
        state = _state_with_bugs(iteration=3, max_revisions=3)
        assert revision_limit_reached(state) is True

    def test_returns_true_when_over_limit(self) -> None:
        state = _state_with_bugs(iteration=5, max_revisions=3)
        assert revision_limit_reached(state) is True

    def test_limit_1_returns_true_at_1(self) -> None:
        state = _state_with_bugs(iteration=1, max_revisions=1)
        assert revision_limit_reached(state) is True

    def test_limit_1_returns_false_at_0(self) -> None:
        state = _state_with_bugs(iteration=0, max_revisions=1)
        assert revision_limit_reached(state) is False


class TestShouldRevise:
    """Tests for should_revise()."""

    def test_returns_true_with_severe_bugs_under_cap(self) -> None:
        state = _state_with_bugs(severe_count=2, iteration=0, max_revisions=3)
        assert should_revise(state) is True

    def test_returns_false_with_no_severe_bugs(self) -> None:
        state = _state_with_bugs(medium_count=5, iteration=0, max_revisions=3)
        assert should_revise(state) is False

    def test_returns_false_when_cap_reached_even_with_bugs(self) -> None:
        state = _state_with_bugs(severe_count=3, iteration=3, max_revisions=3)
        assert should_revise(state) is False

    def test_returns_true_on_last_allowed_revision(self) -> None:
        # iteration=2, max=3 → still one revision slot left
        state = _state_with_bugs(severe_count=1, iteration=2, max_revisions=3)
        assert should_revise(state) is True


# ─────────────────────────────────────────────────────────────────────────────
# 3. build_revision_context() tests
# ─────────────────────────────────────────────────────────────────────────────

class TestBuildRevisionContext:
    """Tests for the revision context builder."""

    def test_contains_pass_number(self) -> None:
        state = _state_with_bugs(severe_count=1, iteration=2)
        ctx = build_revision_context(state)
        assert "REVISION PASS 2" in ctx

    def test_lists_severe_bugs(self) -> None:
        state = _state_with_bugs(severe_count=2, iteration=1)
        ctx = build_revision_context(state)
        assert "SEVERE BUGS" in ctx
        assert "MUST FIX" in ctx

    def test_includes_medium_bugs_section(self) -> None:
        state = _state_with_bugs(severe_count=1, medium_count=2, iteration=1)
        ctx = build_revision_context(state)
        assert "MEDIUM BUGS" in ctx

    def test_no_medium_section_when_none(self) -> None:
        state = _state_with_bugs(severe_count=1, medium_count=0, iteration=1)
        ctx = build_revision_context(state)
        assert "MEDIUM BUGS" not in ctx

    def test_contains_instructions(self) -> None:
        state = _state_with_bugs(severe_count=1, iteration=1)
        ctx = build_revision_context(state)
        assert "INSTRUCTIONS" in ctx
        assert "Fix ALL severe bugs" in ctx

    def test_empty_string_on_no_bugs(self) -> None:
        state = _state_with_bugs(severe_count=0, iteration=1)
        ctx = build_revision_context(state)
        # Still returns a header even if bug list is empty
        assert isinstance(ctx, str)


# ─────────────────────────────────────────────────────────────────────────────
# 4. build_revision_record() tests
# ─────────────────────────────────────────────────────────────────────────────

class TestBuildRevisionRecord:
    """Tests for the revision history record builder."""

    def test_contains_correct_iteration(self) -> None:
        state = _state_with_bugs(severe_count=2, iteration=1)
        record = build_revision_record(state)
        assert record["iteration"] == 1

    def test_bug_counts_are_correct(self) -> None:
        state = _state_with_bugs(severe_count=3, medium_count=2, low_count=1, iteration=1)
        record = build_revision_record(state)
        assert record["severe_bug_count"] == 3
        assert record["medium_bug_count"] == 2
        assert record["low_bug_count"]    == 1

    def test_bugs_addressed_contains_ids(self) -> None:
        state = _state_with_bugs(severe_count=2, iteration=1)
        record = build_revision_record(state)
        assert len(record["bugs_addressed"]) == 2

    def test_has_timestamp(self) -> None:
        state = _state_with_bugs(severe_count=1, iteration=1)
        record = build_revision_record(state)
        assert "timestamp" in record
        assert record["timestamp"] != ""


# ─────────────────────────────────────────────────────────────────────────────
# 5. Edge routing unit tests
# ─────────────────────────────────────────────────────────────────────────────

class TestRouteAfterTester:
    """Unit tests for route_after_tester() — the revision loop router."""

    def test_severe_bugs_under_cap_routes_to_developer(self) -> None:
        state = _state_with_bugs(severe_count=3, iteration=0, max_revisions=3)
        assert route_after_tester(state) == "developer"

    def test_no_severe_bugs_routes_to_docs(self) -> None:
        state = _state_with_bugs(severe_count=0, medium_count=5, iteration=0)
        assert route_after_tester(state) == "docs"

    def test_cap_reached_routes_to_docs_despite_bugs(self) -> None:
        state = _state_with_bugs(severe_count=5, iteration=3, max_revisions=3)
        assert route_after_tester(state) == "docs"

    def test_at_last_allowed_iteration_with_bugs_routes_to_developer(self) -> None:
        # iteration=2, max=3 → one slot left
        state = _state_with_bugs(severe_count=2, iteration=2, max_revisions=3)
        assert route_after_tester(state) == "developer"

    def test_failed_pipeline_routes_to_end(self) -> None:
        state = _state_with_bugs(severe_count=3, iteration=0)
        state["pipeline_status"] = "failed"
        assert route_after_tester(state) == END

    def test_max_revisions_1_allows_one_revision(self) -> None:
        # iteration=0, max=1 → one slot → should revise
        state = _state_with_bugs(severe_count=1, iteration=0, max_revisions=1)
        assert route_after_tester(state) == "developer"

    def test_max_revisions_1_cap_reached(self) -> None:
        # iteration=1, max=1 → cap reached → docs
        state = _state_with_bugs(severe_count=1, iteration=1, max_revisions=1)
        assert route_after_tester(state) == "docs"

    def test_only_low_bugs_routes_to_docs(self) -> None:
        state = _state_with_bugs(low_count=10, iteration=0)
        assert route_after_tester(state) == "docs"

    def test_only_medium_bugs_routes_to_docs(self) -> None:
        state = _state_with_bugs(medium_count=5, iteration=0)
        assert route_after_tester(state) == "docs"

    def test_empty_test_document_still_routes_to_docs(self) -> None:
        """Tester failure (empty doc) is non-fatal – proceed to docs."""
        state = _base_state()
        state["test_document"] = ""
        state["generated_code_document"] = _make_generated_code_doc()
        assert route_after_tester(state) == "docs"


class TestRouteAfterDeveloper:
    """Unit tests for route_after_developer()."""

    def test_success_routes_to_tester(self) -> None:
        state = _base_state()
        state["generated_code_document"] = _make_generated_code_doc()
        assert route_after_developer(state) == "tester"

    def test_empty_code_doc_routes_to_end(self) -> None:
        state = _base_state()
        state["generated_code_document"] = ""
        assert route_after_developer(state) == END

    def test_failed_pipeline_routes_to_end(self) -> None:
        state = _base_state()
        state["pipeline_status"] = "failed"
        state["generated_code_document"] = _make_generated_code_doc()
        assert route_after_developer(state) == END


# ─────────────────────────────────────────────────────────────────────────────
# 6. get_pipeline_progress() with revision data
# ─────────────────────────────────────────────────────────────────────────────

class TestGetPipelineProgress:
    """Tests for progress reporting with revision loop fields."""

    def test_reports_revision_iteration(self) -> None:
        state = _state_with_bugs(severe_count=2, iteration=2)
        progress = get_pipeline_progress(state)
        assert progress["revision_iteration"] == 2

    def test_reports_max_iterations(self) -> None:
        state = _base_state(max_revisions=5)
        progress = get_pipeline_progress(state)
        assert progress["max_iterations"] == 5

    def test_reports_severe_bug_count(self) -> None:
        state = _state_with_bugs(severe_count=3)
        progress = get_pipeline_progress(state)
        assert progress["severe_bug_count"] == 3

    def test_reports_total_bugs(self) -> None:
        state = _state_with_bugs(severe_count=2, medium_count=3, low_count=1)
        progress = get_pipeline_progress(state)
        assert progress["total_bugs_found"] == 6

    def test_reports_revision_history(self) -> None:
        state = _base_state()
        state["revision_history"] = [{"iteration": 1, "severe_bug_count": 2}]
        progress = get_pipeline_progress(state)
        assert len(progress["revision_history"]) == 1

    def test_progress_pct_unchanged_by_revisions(self) -> None:
        """Revision iterations should not double-count agent completions."""
        state = _base_state()
        # Developer ran twice (revision), but should count as 1 unique agent
        state["completed_agents"] = [
            "requirements", "architect", "developer", "tester", "developer"
        ]
        progress = get_pipeline_progress(state)
        # 4 unique agents: requirements, architect, developer, tester
        assert progress["progress_pct"] == 80.0


# ─────────────────────────────────────────────────────────────────────────────
# 7. Full graph integration tests (mocked agents)
# ─────────────────────────────────────────────────────────────────────────────

class TestRevisionLoopIntegration:
    """End-to-end graph tests with mocked agents, exercising the loop."""

    # ── Shared mock data ──────────────────────────────────────────────

    _REQUIREMENTS_OUTPUT = {
        "requirements_document":             "## Requirements\n- CRUD",
        "requirements_metadata":             {},
        "requirements_clarification_questions": [],
        "requirements_elapsed_seconds":      1.0,
        "completed_agents":                  ["requirements"],
        "last_completed_agent":              "requirements",
        "current_agent":                     "requirements",
    }

    _ARCHITECT_OUTPUT = {
        "architecture_document":  "## Architecture\n- FastAPI",
        "architecture_metadata":  {},
        "architect_open_questions": [],
        "architect_elapsed_seconds": 1.0,
        "completed_agents":       ["requirements", "architect"],
        "last_completed_agent":   "architect",
        "current_agent":          "architect",
    }

    _DEVELOPER_OUTPUT = {
        "generated_code_document": _make_generated_code_doc(),
        "generated_files":         [{"file_path": "app/main.py"}],
        "generated_file_paths":    ["app/main.py"],
        "developer_implementation_notes": [],
        "developer_missing_info":  [],
        "developer_elapsed_seconds": 5.0,
        "last_completed_agent":    "developer",
        "current_agent":           "developer",
    }

    _DOCS_OUTPUT = {
        "documentation_document":  json.dumps({"agent": "DocsAgent", "documents": []}),
        "documentation_files":     [],
        "documentation_file_names": [],
        "documentation_markdown_map": {},
        "docs_elapsed_seconds":    3.0,
        "pipeline_status":         "completed",
        "last_completed_agent":    "docs",
        "current_agent":           "docs",
    }

    def _tester_output_with_bugs(
        self,
        severe: int = 0,
        medium: int = 0,
        low: int = 0,
        state_base: dict | None = None,
    ) -> dict[str, Any]:
        """Build a tester output dict with specific bug counts."""
        severe_bugs = [_make_bug("critical", f"BUG-C-{i:03d}") for i in range(severe)]
        medium_bugs = [_make_bug("medium",   f"BUG-M-{i:03d}") for i in range(medium)]
        low_bugs    = [_make_bug("low",      f"BUG-L-{i:03d}") for i in range(low)]
        all_bugs    = severe_bugs + medium_bugs + low_bugs

        return {
            "test_document":       _make_test_doc(all_bugs),
            "test_files":          [{"file_path": "tests/test_main.py"}],
            "potential_bugs":      all_bugs,
            "current_severe_bugs": severe_bugs,
            "current_medium_bugs": medium_bugs,
            "current_low_bugs":    low_bugs,
            "all_bug_reports":     all_bugs,
            "test_coverage_estimate": "High",
            "tester_elapsed_seconds": 2.0,
            "last_completed_agent": "tester",
            "current_agent":       "tester",
        }

    # ── Scenario 1: No bugs — goes straight to docs ───────────────────

    def test_no_bugs_pipeline_reaches_completed(self) -> None:
        """Zero severe bugs: pipeline completes without any revision."""
        graph = build_graph()
        initial = make_initial_state(
            project_id="t-no-bugs",
            project_name="NoBugs",
            project_description="Test",
            user_requirements="Build REST API",
        )

        call_counts: dict[str, int] = {"developer": 0, "tester": 0}

        def mock_requirements_run(state):
            return {**state, **self._REQUIREMENTS_OUTPUT,
                    "completed_agents": list(state.get("completed_agents", [])) + ["requirements"]}

        def mock_architect_run(state):
            return {**state, **self._ARCHITECT_OUTPUT,
                    "completed_agents": list(state.get("completed_agents", [])) + ["architect"]}

        def mock_developer_run(state):
            call_counts["developer"] += 1
            completed = list(state.get("completed_agents", [])) + ["developer"]
            return {**state, **self._DEVELOPER_OUTPUT, "completed_agents": completed}

        def mock_tester_run(state):
            call_counts["tester"] += 1
            completed = list(state.get("completed_agents", [])) + ["tester"]
            return {**state, **self._tester_output_with_bugs(0, 0, 0),
                    "completed_agents": completed}

        def mock_docs_run(state):
            completed = list(state.get("completed_agents", [])) + ["docs"]
            return {**state, **self._DOCS_OUTPUT, "completed_agents": completed}

        with (
            patch("app.orchestrator.nodes.BAAgent") as mBA,
            patch("app.orchestrator.nodes.ArchitectAgent") as mArch,
            patch("app.orchestrator.nodes.DeveloperAgent") as mDev,
            patch("app.orchestrator.nodes.TesterAgent") as mTest,
            patch("app.orchestrator.nodes.DocsAgent") as mDocs,
        ):
            mBA.return_value.run.side_effect   = mock_requirements_run
            mArch.return_value.run.side_effect = mock_architect_run
            mDev.return_value.run.side_effect  = mock_developer_run
            mTest.return_value.run.side_effect = mock_tester_run
            mDocs.return_value.run.side_effect = mock_docs_run

            result = graph.invoke(dict(initial), config={"recursion_limit": 25})

        assert result["pipeline_status"] == "completed"
        assert call_counts["developer"]  == 1   # no revision
        assert call_counts["tester"]     == 1
        assert result.get("revision_iteration", 0) == 0

    # ── Scenario 2: One revision, then clean ─────────────────────────

    def test_one_revision_cycle_then_clean(self) -> None:
        """1 revision: tester finds bugs → developer fixes → tester passes."""
        graph = build_graph()
        initial = make_initial_state(
            project_id="t-one-rev",
            project_name="OneRev",
            project_description="Test",
            user_requirements="Build REST API",
        )

        tester_call_count = {"n": 0}
        dev_call_count    = {"n": 0}

        def mock_requirements_run(state):
            return {**state, **self._REQUIREMENTS_OUTPUT,
                    "completed_agents": list(state.get("completed_agents", [])) + ["requirements"]}

        def mock_architect_run(state):
            return {**state, **self._ARCHITECT_OUTPUT,
                    "completed_agents": list(state.get("completed_agents", [])) + ["architect"]}

        def mock_developer_run(state):
            dev_call_count["n"] += 1
            completed = list(state.get("completed_agents", [])) + ["developer"]
            return {**state, **self._DEVELOPER_OUTPUT, "completed_agents": completed}

        def mock_tester_run(state):
            tester_call_count["n"] += 1
            completed = list(state.get("completed_agents", [])) + ["tester"]
            # First call: 2 severe bugs; second call: clean
            if tester_call_count["n"] == 1:
                bug_out = self._tester_output_with_bugs(severe=2)
            else:
                bug_out = self._tester_output_with_bugs(severe=0, medium=1)
            return {**state, **bug_out, "completed_agents": completed}

        def mock_docs_run(state):
            completed = list(state.get("completed_agents", [])) + ["docs"]
            return {**state, **self._DOCS_OUTPUT, "completed_agents": completed}

        with (
            patch("app.orchestrator.nodes.BAAgent") as mBA,
            patch("app.orchestrator.nodes.ArchitectAgent") as mArch,
            patch("app.orchestrator.nodes.DeveloperAgent") as mDev,
            patch("app.orchestrator.nodes.TesterAgent") as mTest,
            patch("app.orchestrator.nodes.DocsAgent") as mDocs,
        ):
            mBA.return_value.run.side_effect   = mock_requirements_run
            mArch.return_value.run.side_effect = mock_architect_run
            mDev.return_value.run.side_effect  = mock_developer_run
            mTest.return_value.run.side_effect = mock_tester_run
            mDocs.return_value.run.side_effect = mock_docs_run

            result = graph.invoke(dict(initial), config={"recursion_limit": 25})

        assert result["pipeline_status"] == "completed"
        assert dev_call_count["n"]    == 2   # initial + 1 revision
        assert tester_call_count["n"] == 2   # initial test + retest

    # ── Scenario 3: Cap reached with persistent bugs ─────────────────

    def test_cap_reached_proceeds_to_docs(self) -> None:
        """After MAX_REVISION_ITERATIONS revisions, proceed to docs."""
        max_rev = 2   # use a small limit for speed
        graph   = build_graph()
        initial = make_initial_state(
            project_id="t-cap",
            project_name="CapTest",
            project_description="Test",
            user_requirements="Build REST API",
            max_revision_iterations=max_rev,
        )

        tester_call_count = {"n": 0}
        dev_call_count    = {"n": 0}

        def mock_requirements_run(state):
            return {**state, **self._REQUIREMENTS_OUTPUT,
                    "completed_agents": list(state.get("completed_agents", [])) + ["requirements"]}

        def mock_architect_run(state):
            return {**state, **self._ARCHITECT_OUTPUT,
                    "completed_agents": list(state.get("completed_agents", [])) + ["architect"]}

        def mock_developer_run(state):
            dev_call_count["n"] += 1
            completed = list(state.get("completed_agents", [])) + ["developer"]
            return {**state, **self._DEVELOPER_OUTPUT, "completed_agents": completed}

        def mock_tester_run(state):
            tester_call_count["n"] += 1
            completed = list(state.get("completed_agents", [])) + ["tester"]
            # Always return severe bugs – developer can never fix them
            return {**state, **self._tester_output_with_bugs(severe=3),
                    "completed_agents": completed}

        def mock_docs_run(state):
            completed = list(state.get("completed_agents", [])) + ["docs"]
            return {**state, **self._DOCS_OUTPUT, "completed_agents": completed}

        with (
            patch("app.orchestrator.nodes.BAAgent") as mBA,
            patch("app.orchestrator.nodes.ArchitectAgent") as mArch,
            patch("app.orchestrator.nodes.DeveloperAgent") as mDev,
            patch("app.orchestrator.nodes.TesterAgent") as mTest,
            patch("app.orchestrator.nodes.DocsAgent") as mDocs,
        ):
            mBA.return_value.run.side_effect   = mock_requirements_run
            mArch.return_value.run.side_effect = mock_architect_run
            mDev.return_value.run.side_effect  = mock_developer_run
            mTest.return_value.run.side_effect = mock_tester_run
            mDocs.return_value.run.side_effect = mock_docs_run

            result = graph.invoke(dict(initial), config={"recursion_limit": 30})

        # Pipeline should STILL complete (not fail) even with remaining bugs
        assert result["pipeline_status"] == "completed"
        # developer ran: 1 initial + max_rev revisions
        assert dev_call_count["n"]    == max_rev + 1
        # tester ran once per developer run
        assert tester_call_count["n"] == max_rev + 1

    # ── Scenario 4: Only medium/low bugs — no revision ────────────────

    def test_medium_and_low_bugs_do_not_trigger_revision(self) -> None:
        """Medium and low bugs must NOT trigger the revision loop."""
        graph = build_graph()
        initial = make_initial_state(
            project_id="t-medium",
            project_name="MediumBugs",
            project_description="Test",
            user_requirements="Build REST API",
        )
        dev_call_count = {"n": 0}

        def mock_requirements_run(state):
            return {**state, **self._REQUIREMENTS_OUTPUT,
                    "completed_agents": list(state.get("completed_agents", [])) + ["requirements"]}

        def mock_architect_run(state):
            return {**state, **self._ARCHITECT_OUTPUT,
                    "completed_agents": list(state.get("completed_agents", [])) + ["architect"]}

        def mock_developer_run(state):
            dev_call_count["n"] += 1
            completed = list(state.get("completed_agents", [])) + ["developer"]
            return {**state, **self._DEVELOPER_OUTPUT, "completed_agents": completed}

        def mock_tester_run(state):
            completed = list(state.get("completed_agents", [])) + ["tester"]
            return {
                **state,
                **self._tester_output_with_bugs(severe=0, medium=5, low=10),
                "completed_agents": completed,
            }

        def mock_docs_run(state):
            completed = list(state.get("completed_agents", [])) + ["docs"]
            return {**state, **self._DOCS_OUTPUT, "completed_agents": completed}

        with (
            patch("app.orchestrator.nodes.BAAgent") as mBA,
            patch("app.orchestrator.nodes.ArchitectAgent") as mArch,
            patch("app.orchestrator.nodes.DeveloperAgent") as mDev,
            patch("app.orchestrator.nodes.TesterAgent") as mTest,
            patch("app.orchestrator.nodes.DocsAgent") as mDocs,
        ):
            mBA.return_value.run.side_effect   = mock_requirements_run
            mArch.return_value.run.side_effect = mock_architect_run
            mDev.return_value.run.side_effect  = mock_developer_run
            mTest.return_value.run.side_effect = mock_tester_run
            mDocs.return_value.run.side_effect = mock_docs_run

            result = graph.invoke(dict(initial), config={"recursion_limit": 25})

        assert result["pipeline_status"] == "completed"
        assert dev_call_count["n"] == 1   # no revision triggered

    # ── Scenario 5: Bug accumulation across iterations ────────────────

    def test_bug_reports_accumulate_across_iterations(self) -> None:
        """all_bug_reports should grow with each tester iteration."""
        # We test the state helper directly (no graph invocation needed)
        from app.orchestrator.callbacks import on_bugs_classified

        state = _base_state()

        # First tester pass: 2 severe bugs
        iter1_bugs = [_make_bug("critical", "BUG-001"), _make_bug("high", "BUG-002")]
        severe1, medium1, low1 = classify_bugs(iter1_bugs)
        state = on_bugs_classified(state, severe1, medium1, low1)

        assert len(state["all_bug_reports"]) == 2
        assert len(state["current_severe_bugs"]) == 2

        # Simulate revision: tester runs again with 1 remaining severe bug
        iter2_bugs = [_make_bug("high", "BUG-003")]
        severe2, medium2, low2 = classify_bugs(iter2_bugs)
        state = on_bugs_classified(state, severe2, medium2, low2)

        # all_bug_reports accumulates; current_severe_bugs is replaced
        assert len(state["all_bug_reports"])     == 3
        assert len(state["current_severe_bugs"]) == 1

    # ── Scenario 6: Revision history populated ────────────────────────

    def test_revision_history_grows_per_revision(self) -> None:
        """revision_history should gain one entry per triggered revision."""
        from app.orchestrator.callbacks import on_revision_triggered

        state = _state_with_bugs(severe_count=3, iteration=0, max_revisions=3)
        state["revision_history"] = []

        # First trigger
        state = on_revision_triggered(state, state["current_severe_bugs"])
        assert len(state["revision_history"]) == 1
        assert state["revision_iteration"]    == 1

        # Second trigger
        state = on_revision_triggered(state, state["current_severe_bugs"])
        assert len(state["revision_history"]) == 2
        assert state["revision_iteration"]    == 2

    # ── Scenario 7: Revision context injected correctly ───────────────

    def test_revision_context_injected_into_state(self) -> None:
        """developer_revision_context must be non-empty after revision triggered."""
        from app.orchestrator.callbacks import on_revision_triggered

        state = _state_with_bugs(severe_count=2, iteration=0, max_revisions=3)
        state["revision_history"] = []
        state = on_revision_triggered(state, state["current_severe_bugs"])

        ctx = state.get("developer_revision_context", "")
        assert len(ctx) > 0
        assert "REVISION PASS" in ctx
        assert "MUST FIX" in ctx

    # ── Scenario 8: Revision skipped event emitted at cap ────────────

    def test_revision_skipped_event_emitted_at_cap(self) -> None:
        """on_revision_skipped must append a 'revision_skipped' event."""
        from app.orchestrator.callbacks import on_revision_skipped

        state = _state_with_bugs(severe_count=2, iteration=3, max_revisions=3)
        state["pipeline_events"] = []
        result = on_revision_skipped(
            state,
            reason="Iteration cap (3) reached with 2 unresolved severe bugs.",
        )

        events = result["pipeline_events"]
        assert any(e["event_type"] == "revision_skipped" for e in events)
        skip_event = next(e for e in events if e["event_type"] == "revision_skipped")
        assert skip_event["data"]["remaining_severe"] == 2