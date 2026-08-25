"""
Pipeline Runner — orchestrates graph.invoke() and persists results.
"""

from __future__ import annotations

import asyncio
import json
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.database.session import AsyncSessionLocal
from app.models.generation import Generation
from app.models.artifact import Artifact
from app.orchestrator.graph_builder import get_pipeline_graph, get_graph_metadata
from app.orchestrator.state import make_initial_state
from app.api.websocket.connection_manager import manager as ws_manager
from app.config import settings
from app.utils.logger import get_logger

logger = get_logger(__name__)


class PipelineRunner:
    """Runs the LangGraph pipeline and persists all outputs."""

    async def run_pipeline(
        self,
        project_id:          str,
        project_name:        str,
        project_description: str,
        user_requirements:   str,
        language:            str = "Python",
        additional_notes:    str = "",
    ) -> dict[str, Any]:
        """Execute the full 5-agent pipeline and return a result dict
        whose structure exactly matches what ResultsPage.jsx expects.
        """
        start_time = time.perf_counter()
        logger.info("PipelineRunner starting  project=%s", project_id)

        initial_state = make_initial_state(
            project_id          = project_id,
            project_name        = project_name,
            project_description = project_description,
            user_requirements   = user_requirements,
            language            = language,
            additional_notes    = additional_notes,
        )

        graph = get_pipeline_graph()

        await ws_manager.broadcast(project_id, {
            "event_type": "pipeline_start",
            "project_id": project_id,
            "timestamp":  datetime.now(timezone.utc).isoformat(),
            "message":    f"Pipeline started for '{project_name}'",
        })

        # Capture the event loop NOW (in the async context) so that
        # synchronous node functions running in the thread pool can
        # retrieve it via state['_event_loop'] and schedule WS broadcasts.
        loop = asyncio.get_event_loop()
        initial_state["_event_loop"] = loop

        # Run graph in thread pool (it's synchronous)
        try:
            final_state = await asyncio.wait_for(
                loop.run_in_executor(
                    None,
                    lambda: graph.invoke(
                        initial_state,
                        config={"recursion_limit": settings.PIPELINE_RECURSION_LIMIT},
                    ),
                ),
                timeout=settings.PIPELINE_TIMEOUT_SECONDS,
            )
        except asyncio.TimeoutError:
            logger.error(
                "Pipeline timed out after %ds  project=%s",
                settings.PIPELINE_TIMEOUT_SECONDS, project_id,
            )
            final_state = dict(initial_state)
            final_state["pipeline_status"] = "failed"
            final_state["error_message"]   = (
                f"Pipeline timed out after {settings.PIPELINE_TIMEOUT_SECONDS}s. "
                "Try a simpler project description or increase PIPELINE_TIMEOUT_SECONDS."
            )
        except Exception as exc:
            logger.exception("Graph invoke failed: %s", exc)
            final_state = dict(initial_state)
            final_state["pipeline_status"] = "failed"
            final_state["error_message"]   = str(exc)

        elapsed = round(time.perf_counter() - start_time, 2)
        success = final_state.get("pipeline_status") == "completed"

        # ── Save artifacts to disk ────────────────────────────────────
        artifacts_on_disk = await self._save_artifacts_to_disk(
            project_id, final_state
        )

        # ── Persist to database ───────────────────────────────────────
        await self._save_to_database(
            project_id, project_name, final_state, elapsed,
            artifacts_on_disk, success
        )

        # ── Build result dict (what frontend actually needs) ──────────
        result = self._build_result(
            project_id, project_name, final_state,
            elapsed, success, artifacts_on_disk
        )

        # ── Broadcast completion ──────────────────────────────────────
        await ws_manager.broadcast(project_id, {
            "event_type": "pipeline_end",
            "project_id": project_id,
            "timestamp":  datetime.now(timezone.utc).isoformat(),
            "success":    success,
            "message":    "Pipeline completed!" if success else "Pipeline failed.",
            "data": {
                "elapsed_seconds":      elapsed,
                "generated_file_count": result.get("generated_file_count", 0),
                "test_file_count":      result.get("test_file_count", 0),
                "doc_file_count":       result.get("doc_file_count", 0),
            },
        })

        logger.info(
            "PipelineRunner complete  project=%s  success=%s  elapsed=%.2fs",
            project_id, success, elapsed,
        )
        return result

    # ── Disk saving ───────────────────────────────────────────────────────

    async def _save_artifacts_to_disk(
        self,
        project_id: str,
        state: dict[str, Any],
    ) -> list[dict[str, Any]]:
        """Write artifact files to storage/ directory.

        Returns list of artifact metadata dicts.
        """
        storage_path = Path(settings.STORAGE_ROOT) / project_id
        storage_path.mkdir(parents=True, exist_ok=True)

        specs = [
            {
                "type":         "requirements",
                "display_name": "Requirements Document",
                "file_name":    "requirements.md",
                "content":      state.get("requirements_document", ""),
                "content_type": "text/markdown",
                "description":  "Software Requirements Specification",
            },
            {
                "type":         "architecture",
                "display_name": "Architecture Document",
                "file_name":    "architecture.md",
                "content":      state.get("architecture_document", ""),
                "content_type": "text/markdown",
                "description":  "System Architecture Specification",
            },
            {
                "type":         "code",
                "display_name": "Generated Source Code",
                "file_name":    "generated_code.json",
                "content":      state.get("generated_code_document", ""),
                "content_type": "application/json",
                "description":  "All generated Python source files",
            },
            {
                "type":         "tests",
                "display_name": "Test Suite",
                "file_name":    "test_suite.json",
                "content":      state.get("test_document", ""),
                "content_type": "application/json",
                "description":  "Pytest test suite and bug reports",
            },
            {
                "type":         "readme",
                "display_name": "Documentation",
                "file_name":    "documentation.json",
                "content":      state.get("documentation_document", ""),
                "content_type": "application/json",
                "description":  "Complete project documentation",
            },
        ]

        saved = []
        for spec in specs:
            content = spec["content"]
            if not content or not content.strip():
                continue
            file_path = storage_path / spec["file_name"]
            try:
                file_path.write_text(content, encoding="utf-8")
                saved.append({
                    "artifact_id":     str(uuid.uuid4()),
                    "project_id":      project_id,
                    "artifact_type":   spec["type"],
                    "file_name":       spec["file_name"],
                    "display_name":    spec["display_name"],
                    "content_type":    spec["content_type"],
                    "file_size_bytes": file_path.stat().st_size,
                    "description":     spec["description"],
                    "file_path":       str(file_path),
                })
                logger.info("Saved artifact: %s (%d bytes)", spec["file_name"], file_path.stat().st_size)
            except Exception as exc:
                logger.warning("Failed to save %s: %s", spec["file_name"], exc)

        return saved

    # ── Database saving ───────────────────────────────────────────────────

    async def _save_to_database(
        self,
        project_id:   str,
        project_name: str,
        state:        dict[str, Any],
        elapsed:      float,
        artifacts:    list[dict[str, Any]],
        success:      bool,
    ) -> None:
        """Persist generation and artifact records to SQLite."""
        try:
            async with AsyncSessionLocal() as db:
                gen = Generation(
                    generation_id           = project_id,
                    project_name            = project_name,
                    problem_statement       = state.get("user_requirements", ""),
                    status                  = state.get("pipeline_status", "failed"),
                    requirements_document   = state.get("requirements_document", ""),
                    architecture_document   = state.get("architecture_document", ""),
                    generated_code_document = state.get("generated_code_document", ""),
                    test_document           = state.get("test_document", ""),
                    documentation_document  = state.get("documentation_document", ""),
                    revision_history        = state.get("revision_history", []),
                    all_bug_reports         = state.get("all_bug_reports", []),
                    storage_path            = str(Path(settings.STORAGE_ROOT) / project_id),
                    total_elapsed_seconds   = elapsed,
                    revision_iterations     = state.get("revision_iteration", 0),
                    total_bugs_found        = len(state.get("all_bug_reports", [])),
                    error_message           = state.get("error_message"),
                    completed_at            = datetime.now(timezone.utc) if success else None,
                )
                db.add(gen)
                await db.flush()

                for art_data in artifacts:
                    db.add(Artifact(
                        artifact_id     = art_data["artifact_id"],
                        generation_id   = gen.id,
                        project_id      = project_id,
                        artifact_type   = art_data["artifact_type"],
                        file_name       = art_data["file_name"],
                        display_name    = art_data["display_name"],
                        content_type    = art_data["content_type"],
                        file_size_bytes = art_data["file_size_bytes"],
                        description     = art_data["description"],
                        file_path       = art_data["file_path"],
                    ))

                await db.commit()
                logger.info(
                    "DB: persisted generation %s with %d artifacts",
                    project_id, len(artifacts),
                )
        except Exception as exc:
            logger.exception("Database persistence failed: %s", exc)

    # ── Result builder ────────────────────────────────────────────────────

    def _build_result(
        self,
        project_id:   str,
        project_name: str,
        state:        dict[str, Any],
        elapsed:      float,
        success:      bool,
        artifacts:    list[dict[str, Any]],
    ) -> dict[str, Any]:
        """Build the result dict in the shape ResultsPage.jsx expects.

        ResultsPage reads:
          result.project_name
          result.pipeline_status
          result.total_elapsed_seconds
          result.generated_file_count
          result.requirements_document   ← direct string
          result.architecture_document   ← direct string
          result.generated_files         ← list of file dicts
          result.test_files              ← list of test file dicts
          result.potential_bugs          ← list of bug dicts
          result.documentation_files     ← list of doc dicts
          result.artifacts               ← dict by type for downloads
        """
        generated_files = state.get("generated_files", [])
        test_files      = state.get("test_files", [])
        doc_files       = state.get("documentation_files", [])
        bugs            = state.get("all_bug_reports", [])

        return {
            # Identity
            "project_id":          project_id,
            "generation_id":       project_id,
            "project_name":        project_name,
            "success":             success,
            "pipeline_status":     state.get("pipeline_status", "failed"),
            "total_elapsed_seconds": elapsed,

            # Agent outputs — direct strings for display
            "requirements_document":  state.get("requirements_document", ""),
            "architecture_document":  state.get("architecture_document", ""),

            # File lists — for the code/test/docs viewers
            "generated_files":     generated_files,
            "test_files":          test_files,
            "documentation_files": doc_files,
            "potential_bugs":      bugs,

            # Counts
            "generated_file_count": len(generated_files),
            "test_file_count":      len(test_files),
            "doc_file_count":       len(doc_files),
            "total_bugs_found":     len(bugs),

            # Revision info
            "revision_iteration": state.get("revision_iteration", 0),

            # Artifacts by type for downloads
            "artifacts": {a["artifact_type"]: a for a in artifacts},

            # Events log
            "events": state.get("pipeline_events", []),

            # Error
            "error": state.get("error_message"),
        }

    def get_pipeline_topology(self) -> dict[str, Any]:
        return get_graph_metadata()