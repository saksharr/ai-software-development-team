# run_requirements_agent.py

"""
Standalone runner to test the Requirements Analyst Agent end-to-end.

Usage:
    export OPENAI_API_KEY="sk-..."
    python run_requirements_agent.py

This script:
    1. Creates an initial PipelineState with a sample problem statement
    2. Compiles and invokes the LangGraph with just the requirements node
    3. Prints the generated SRS document to stdout
    4. Displays timing and token usage statistics
"""

from __future__ import annotations

import asyncio
import os
import json
from datetime import datetime

from backend.app.workflow.state import (
    create_initial_state,
    default_pipeline_config,
    state_summary,
)
from backend.app.workflow.graph import get_compiled_graph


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


async def main():
    print("=" * 70)
    print("  AI SOFTWARE DEV TEAM — Requirements Analyst Agent")
    print("=" * 70)
    print()

    # ── Validate environment ──────────────────────────────────────────────────
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        print("ERROR: OPENAI_API_KEY environment variable not set.")
        return

    print(f"Project    : {SAMPLE_PROJECT_NAME}")
    print(f"Model      : gpt-4o")
    print(f"Started at : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()

    # ── Build pipeline config ─────────────────────────────────────────────────
    config = default_pipeline_config()
    config["streaming"] = False  # Disable streaming for clean terminal output

    # ── Create initial state ──────────────────────────────────────────────────
    initial_state = create_initial_state(
        project_id        = "test-project-001",
        project_name      = SAMPLE_PROJECT_NAME,
        problem_statement = SAMPLE_PROBLEM_STATEMENT.strip(),
        config            = config,
    )

    # ── Compile graph ─────────────────────────────────────────────────────────
    graph = get_compiled_graph()

    # ── Run graph ─────────────────────────────────────────────────────────────
    print("Running Requirements Analyst Agent...")
    print("-" * 70)

    run_config = {
        "configurable": {
            "thread_id"    : "test-thread-001",
            "openai_api_key": api_key,
        }
    }

    try:
        final_state = await graph.ainvoke(initial_state, config=run_config)

    except Exception as e:
        print(f"\nERROR: Graph execution failed: {e}")
        raise

    # ── Display results ───────────────────────────────────────────────────────
    print()
    print("=" * 70)
    print("  PIPELINE STATE SUMMARY")
    print("=" * 70)
    summary = state_summary(final_state)
    for key, value in summary.items():
        print(f"  {key:<22}: {value}")

    # ── Display requirements artifact ─────────────────────────────────────────
    artifact = final_state.get("requirements")

    if not artifact:
        print("\nERROR: No requirements artifact in final state.")
        return

    print()
    print("=" * 70)
    print("  REQUIREMENTS ARTIFACT SUMMARY")
    print("=" * 70)
    print(f"  Status      : {artifact['status']}")
    print(f"  Version     : {artifact['version']}")
    print(f"  Actors      : {', '.join(artifact['actors'])}")
    print(f"  FR Count    : {len(artifact['functional_requirements'])}")
    print(f"  NFR Count   : {len(artifact['non_functional_requirements'])}")
    print(f"  Use Cases   : {len(artifact['use_cases'])}")
    print(f"  Constraints : {len(artifact['constraints'])}")
    print(f"  Assumptions : {len(artifact['assumptions'])}")
    print(f"  Created At  : {artifact['created_at']}")
    print(f"  Completed At: {artifact['completed_at']}")
    print(f"  Doc Length  : {len(artifact['raw_content'])} chars")

    # ── Display parsed functional requirements ────────────────────────────────
    print()
    print("=" * 70)
    print("  PARSED FUNCTIONAL REQUIREMENTS")
    print("=" * 70)
    for fr in artifact["functional_requirements"][:5]:  # Show first 5
        print(f"  {fr['id']}: [{fr['priority'].upper()}] {fr['title']}")
        print(f"         Actor: {fr['actor']}")
    if len(artifact["functional_requirements"]) > 5:
        print(f"  ... and {len(artifact['functional_requirements']) - 5} more")

    # ── Display timing ────────────────────────────────────────────────────────
    timestamps = final_state["timestamps"]
    agent_timings = timestamps["agent_timings"].get(
        "requirements_agent", []
    )

    if agent_timings:
        ts = agent_timings[-1]
        print()
        print("=" * 70)
        print("  TIMING & TOKENS")
        print("=" * 70)
        print(f"  Duration    : {ts.get('duration_sec', 0):.2f}s")
        print(f"  Tokens Used : {ts.get('tokens_used', 0):,}")
        print(f"  Total Tokens: {timestamps['total_tokens_used']:,}")

    # ── Display logs ──────────────────────────────────────────────────────────
    print()
    print("=" * 70)
    print("  PIPELINE LOGS")
    print("=" * 70)
    for log in final_state["logs"]:
        level   = log["level"]
        agent   = log["agent"]
        message = log["message"]
        ts_str  = log["timestamp"][11:19]  # HH:MM:SS
        print(f"  [{ts_str}] [{level:<8}] [{agent:<22}] {message}")

    # ── Write document to file ────────────────────────────────────────────────
    output_file = "requirements_output.md"
    with open(output_file, "w", encoding="utf-8") as f:
        f.write(artifact["raw_content"])

    print()
    print("=" * 70)
    print(f"  SRS document saved to: {output_file}")
    print("=" * 70)


if __name__ == "__main__":
    asyncio.run(main())