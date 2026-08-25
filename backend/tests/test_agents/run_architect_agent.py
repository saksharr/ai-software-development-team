# run_architect_agent.py

"""
End-to-end runner for the Requirements → Architect pipeline.

Usage:
    export OPENAI_API_KEY="sk-..."
    python run_architect_agent.py

Runs:
    1. Requirements Analyst Agent  → SRS document
    2. Software Architect Agent    → Architecture document
    3. Prints both artifacts + timing statistics
    4. Saves architecture document to architecture_output.md
"""

from __future__ import annotations

import asyncio
import os
from datetime import datetime

from backend.app.workflow.graph import get_compiled_graph
from backend.app.workflow.state import (
    create_initial_state,
    default_pipeline_config,
    state_summary,
)

SAMPLE_PROBLEM_STATEMENT = """
Build a task management REST API for small development teams.

The platform should allow:
- Team members to create, update, and delete tasks
- Tasks to have titles, descriptions, due dates, priorities (low/medium/high/critical),
  and status (todo/in-progress/review/done)
- Users to register and log in with email and password
- Tasks to be assigned to specific team members
- Team leads to create projects and organize tasks within them
- Users to add comments to tasks
- Filtering and searching tasks by status, priority, assignee, and due date
- Email notifications when tasks are assigned or due dates are approaching

Technical constraints:
- REST API using Python
- JWT-based authentication
- Must support at least 100 concurrent users
- API response time under 300ms for standard operations
- Data must be persisted in a relational database
"""

SAMPLE_PROJECT_NAME = "Team Task Manager API"


def _print_section_header(title: str) -> None:
    print()
    print("=" * 70)
    print(f"  {title}")
    print("=" * 70)


def _print_artifact_summary(label: str, artifact: dict | None) -> None:
    if not artifact:
        print(f"  {label}: NOT AVAILABLE")
        return

    print(f"  Status      : {artifact.get('status', 'N/A')}")
    print(f"  Version     : {artifact.get('version', 'N/A')}")
    print(f"  Created At  : {artifact.get('created_at', 'N/A')}")
    print(f"  Completed At: {artifact.get('completed_at', 'N/A')}")
    print(f"  Doc Length  : {len(artifact.get('raw_content', ''))} chars")


async def main() -> None:
    _print_section_header("AI SOFTWARE DEV TEAM — Requirements + Architecture Pipeline")
    print(f"  Project    : {SAMPLE_PROJECT_NAME}")
    print(f"  Started at : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    # ── Validate API key ──────────────────────────────────────────────────────
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        print("\nERROR: OPENAI_API_KEY environment variable not set.")
        return

    # ── Build pipeline config ─────────────────────────────────────────────────
    config = default_pipeline_config()
    config["streaming"] = False

    # ── Create initial state ──────────────────────────────────────────────────
    initial_state = create_initial_state(
        project_id        = "test-project-002",
        project_name      = SAMPLE_PROJECT_NAME,
        problem_statement = SAMPLE_PROBLEM_STATEMENT.strip(),
        config            = config,
    )

    # ── Compile and run graph ─────────────────────────────────────────────────
    graph      = get_compiled_graph()
    run_config = {
        "configurable": {
            "thread_id"     : "test-thread-002",
            "openai_api_key": api_key,
        }
    }

    print("\nRunning pipeline (Requirements → Architecture)...")
    print("-" * 70)

    try:
        final_state = await graph.ainvoke(initial_state, config=run_config)
    except Exception as e:
        print(f"\nFATAL ERROR: {e}")
        raise

    # ── Pipeline summary ──────────────────────────────────────────────────────
    _print_section_header("PIPELINE STATE SUMMARY")
    for key, value in state_summary(final_state).items():
        print(f"  {key:<25}: {value}")

    # ── Requirements artifact summary ─────────────────────────────────────────
    _print_section_header("REQUIREMENTS ARTIFACT")
    req = final_state.get("requirements")
    _print_artifact_summary("Requirements", req)
    if req:
        print(f"  Functional Reqs : {len(req.get('functional_requirements', []))}")
        print(f"  Non-Functional  : {len(req.get('non_functional_requirements', []))}")
        print(f"  Actors          : {', '.join(req.get('actors', []))}")

    # ── Architecture artifact summary ─────────────────────────────────────────
    _print_section_header("ARCHITECTURE ARTIFACT")
    arch = final_state.get("architecture")
    _print_artifact_summary("Architecture", arch)
    if arch:
        print(f"  Components      : {len(arch.get('components', []))}")
        print(f"  Data Models     : {len(arch.get('data_models', []))}")
        print(f"  Design Patterns : {len(arch.get('design_patterns', []))}")
        print(f"  Security Notes  : {len(arch.get('security_notes', []))}")
        print()
        print("  Tech Stack:")
        for role, tech in arch.get("tech_stack", {}).items():
            print(f"    {role:<15}: {tech}")

        print()
        print("  System Components:")
        for comp in arch.get("components", [])[:5]:
            print(f"    - {comp['name']} ({comp.get('type', 'N/A')}): "
                  f"{comp.get('description', '')[:80]}")

        print()
        print("  Data Models:")
        for model in arch.get("data_models", [])[:5]:
            print(f"    - {model[:100]}")

    # ── Timing summary ────────────────────────────────────────────────────────
    _print_section_header("TIMING & TOKEN USAGE")
    timestamps = final_state["timestamps"]

    for role_value, timing_list in timestamps["agent_timings"].items():
        for ts in timing_list:
            if ts.get("completed_at"):
                print(
                    f"  {role_value:<25}: "
                    f"{ts.get('duration_sec', 0):.2f}s | "
                    f"{ts.get('tokens_used', 0):,} tokens"
                )

    print(f"\n  Total tokens used : {timestamps['total_tokens_used']:,}")

    # ── Logs ──────────────────────────────────────────────────────────────────
    _print_section_header("PIPELINE LOGS")
    for log in final_state["logs"]:
        level   = log["level"]
        agent   = log["agent"][:22]
        message = log["message"][:80]
        ts_str  = log["timestamp"][11:19]
        print(f"  [{ts_str}] [{level:<8}] [{agent:<22}] {message}")

    # ── Write architecture document ───────────────────────────────────────────
    if arch and arch.get("raw_content"):
        output_file = "architecture_output.md"
        with open(output_file, "w", encoding="utf-8") as f:
            f.write(arch["raw_content"])
        _print_section_header(f"SAVED: Architecture document → {output_file}")

    # Write requirements document too
    if req and req.get("raw_content"):
        output_file = "requirements_output.md"
        with open(output_file, "w", encoding="utf-8") as f:
            f.write(req["raw_content"])
        print(f"  SAVED: Requirements document → {output_file}")


if __name__ == "__main__":
    asyncio.run(main())