"""
Generation Service — orchestrates the full pipeline run.
"""

from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.schemas.generate_schemas import (
    ArchitectureOutput,
    BugReportSchema,
    CodeOutput,
    DocumentationFileSchema,
    DocumentationOutput,
    GenerateRequest,
    GenerateResponse,
    GeneratedFileSchema,
    GenerationStatusResponse,
    PipelineMetrics,
    RequirementsOutput,
    RevisionRecordSchema,
    StorageInfo,
    TestFileSchema,
    TestOutput,
)
from app.config import settings
from app.models.generation import Generation
from app.orchestrator.state import make_initial_state, get_pipeline_progress
from app.orchestrator.graph_builder import pipeline_graph
from app.orchestrator.callbacks import on_pipeline_start, on_pipeline_end
from app.services.storage_service import StorageService
from app.utils.exceptions import GenerationNotFoundError
from app.utils.logger import get_logger

import asyncio
from concurrent.futures import ThreadPoolExecutor

logger = get_logger(__name__)

_executor = ThreadPoolExecutor(max_workers=4, thread_name_prefix="pipeline")


class GenerationService:
    """Orchestrates end-to-end pipeline generation runs."""

    def __init__(
        self,
        db: AsyncSession,
        storage_service: StorageService,
        artifact_service: Any = None,
    ) -> None:
        """Initialise GenerationService.

        Args:
            db: Injected async database session.
            storage_service: Injected storage service.
            artifact_service: Optional artifact service.
        """
        self.db               = db
        self.storage_service  = storage_service
        self.artifact_service = artifact_service
        logger.debug("GenerationService initialised")

    async def generate(self, request: GenerateRequest) -> GenerateResponse:
        """Execute the full pipeline and return a structured response.

        Args:
            request: Validated GenerateRequest from the route.

        Returns:
            Populated GenerateResponse with all agent outputs.
        """
        generation_id = str(uuid.uuid4())
        project_name  = request.project_name or request.problem_statement[:60]

        logger.info(
            "Generation starting  id=%s  project='%s'",
            generation_id, project_name,
        )

        # Step 1: Create DB record
        db_record = await self._create_db_record(
            generation_id=generation_id,
            project_name=project_name,
            problem_statement=request.problem_statement,
        )

        # Step 2: Build initial state
        initial_state = make_initial_state(
            project_id=generation_id,
            project_name=project_name,
            project_description=request.problem_statement[:200],
            user_requirements=request.problem_statement,
            max_revision_iterations=request.max_revision_iterations,
        )
        initial_state = on_pipeline_start(dict(initial_state))

        # Step 3: Run pipeline ONCE in thread pool
        loop = asyncio.get_running_loop()
        try:
            final_state = await asyncio.wait_for(
                loop.run_in_executor(
                    _executor,
                    lambda: pipeline_graph.invoke(
                        initial_state,
                        config={
                            "recursion_limit": settings.PIPELINE_RECURSION_LIMIT
                        },
                    ),
                ),
                timeout=settings.PIPELINE_TIMEOUT_SECONDS,
            )
            error = final_state.get("error_message")

        except asyncio.TimeoutError:
            logger.error("Pipeline timed out")
            final_state = dict(initial_state)
            final_state["pipeline_status"] = "failed"
            final_state["error_message"]   = "Pipeline timed out."
            error = final_state["error_message"]

        except Exception as exc:
            logger.exception("Pipeline failed: %s", exc)
            final_state = dict(initial_state)
            final_state["pipeline_status"] = "failed"
            final_state["error_message"]   = str(exc)
            error = str(exc)

        # Step 4: Emit pipeline end event
        success = final_state.get("pipeline_status") == "completed"
        final_state = on_pipeline_end(dict(final_state), success=success)

        # Step 5: Save artifacts (non-fatal if it fails)
        saved_artifacts: dict[str, list[str]] = {}
        if success:
            try:
                saved_artifacts = self.storage_service.save_generation(
                    generation_id=generation_id,
                    pipeline_state=dict(final_state),
                )
                logger.info(
                    "Artifacts saved  code=%d  tests=%d  docs=%d",
                    len(saved_artifacts.get("code", [])),
                    len(saved_artifacts.get("tests", [])),
                    len(saved_artifacts.get("docs", [])),
                )
            except Exception as exc:
                logger.warning("Artifact save failed (non-fatal): %s", exc)

        # Step 6: Update DB record
        await self._update_db_record(
            db_record=db_record,
            final_state=final_state,
            storage_path=str(settings.storage_path / generation_id),
            error=error,
        )

        # Step 7: Build and return response
        response = self._build_response(
            generation_id=generation_id,
            project_name=project_name,
            problem_statement=request.problem_statement,
            final_state=dict(final_state),
            saved_artifacts=saved_artifacts,
            error=error,
        )

        logger.info(
            "Generation finished  id=%s  status=%s  files=%d",
            generation_id,
            response.status,
            response.metrics.total_files_generated,
        )
        return response

    async def get_status(self, generation_id: str) -> GenerationStatusResponse:
        """Return current status of a generation run."""
        record = await self._get_record_or_404(generation_id)
        return GenerationStatusResponse(
            generation_id=generation_id,
            status=record.status,
            message=record.error_message or f"Status: {record.status}",
            created_at=record.created_at,
        )

    async def get_result(self, generation_id: str) -> GenerateResponse:
        """Return the full result for a completed generation run."""
        record = await self._get_record_or_404(generation_id)

        final_state: dict[str, Any] = {
            "project_name":            record.project_name,
            "user_requirements":       record.problem_statement,
            "requirements_document":   record.requirements_document or "",
            "architecture_document":   record.architecture_document or "",
            "generated_code_document": record.generated_code_document or "",
            "test_document":           record.test_document or "",
            "documentation_document":  record.documentation_document or "",
            "revision_history":        record.revision_history or [],
            "all_bug_reports":         record.all_bug_reports or [],
            "total_elapsed_seconds":   record.total_elapsed_seconds,
            "revision_iteration":      record.revision_iterations,
            "pipeline_status":         record.status,
            "current_severe_bugs":     [],
            "pipeline_events":         [],
            "generated_files":         [],
            "test_files":              [],
            "documentation_files":     [],
        }

        # Rebuild generated_files from stored document
        code_str = record.generated_code_document or ""
        if code_str:
            try:
                code_data = json.loads(code_str)
                final_state["generated_files"] = code_data.get("files", [])
            except json.JSONDecodeError:
                pass

        return self._build_response(
            generation_id=generation_id,
            project_name=record.project_name,
            problem_statement=record.problem_statement,
            final_state=final_state,
            saved_artifacts={},
            error=record.error_message,
        )

    async def list_generations(
        self, page: int = 1, page_size: int = 20
    ) -> dict[str, Any]:
        """Return paginated list of generation records."""
        offset = (page - 1) * page_size
        stmt = (
            select(Generation)
            .order_by(Generation.created_at.desc())
            .offset(offset)
            .limit(page_size)
        )
        result  = await self.db.execute(stmt)
        records = result.scalars().all()
        return {
            "items":     [r.to_dict() for r in records],
            "total":     len(records),
            "page":      page,
            "page_size": page_size,
        }

    # ── Database helpers ──────────────────────────────────────────────

    async def _create_db_record(
        self,
        generation_id: str,
        project_name: str,
        problem_statement: str,
    ) -> Generation:
        """Create pending Generation DB record."""
        record = Generation(
            generation_id=generation_id,
            project_name=project_name,
            problem_statement=problem_statement,
            status="pending",
        )
        self.db.add(record)
        await self.db.flush()
        logger.debug("DB record created  id=%s", generation_id)
        return record

    async def _update_db_record(
        self,
        db_record: Generation,
        final_state: dict[str, Any],
        storage_path: str,
        error: str | None,
    ) -> Generation:
        """Update Generation DB record with pipeline outputs."""
        db_record.status                  = final_state.get("pipeline_status", "failed")
        db_record.requirements_document   = final_state.get("requirements_document", "")
        db_record.architecture_document   = final_state.get("architecture_document", "")
        db_record.generated_code_document = final_state.get("generated_code_document", "")
        db_record.test_document           = final_state.get("test_document", "")
        db_record.documentation_document  = final_state.get("documentation_document", "")
        db_record.revision_history        = final_state.get("revision_history", [])
        db_record.all_bug_reports         = final_state.get("all_bug_reports", [])
        db_record.storage_path            = storage_path
        db_record.total_elapsed_seconds   = final_state.get("total_elapsed_seconds", 0.0)
        db_record.revision_iterations     = final_state.get("revision_iteration", 0)
        db_record.total_bugs_found        = len(final_state.get("all_bug_reports", []))
        db_record.error_message           = error
        db_record.completed_at            = datetime.now(timezone.utc)
        await self.db.flush()
        return db_record

    async def _get_record_or_404(self, generation_id: str) -> Generation:
        """Fetch Generation record or raise GenerationNotFoundError."""
        stmt   = select(Generation).where(
            Generation.generation_id == generation_id
        )
        result = await self.db.execute(stmt)
        record = result.scalar_one_or_none()
        if record is None:
            raise GenerationNotFoundError(generation_id)
        return record

    # ── Response builder ──────────────────────────────────────────────

    def _build_response(
        self,
        generation_id: str,
        project_name: str,
        problem_statement: str,
        final_state: dict[str, Any],
        saved_artifacts: dict[str, list[str]],
        error: str | None,
    ) -> GenerateResponse:
        """Build GenerateResponse from final pipeline state."""
        pipeline_status = final_state.get("pipeline_status", "failed")
        display_status  = "completed" if pipeline_status == "completed" else "failed"

        return GenerateResponse(
            generation_id=generation_id,
            project_name=project_name,
            problem_statement=problem_statement,
            status=display_status,
            error=error,
            requirements=self._build_requirements(final_state),
            architecture=self._build_architecture(final_state),
            code=self._build_code(final_state),
            tests=self._build_tests(final_state),
            documentation=self._build_documentation(final_state),
            revision_history=self._build_revision_history(final_state),
            # CORRECT
            storage=StorageInfo(
                generation_id=generation_id,
                storage_path=str(settings.storage_path / generation_id),
                code_files=saved_artifacts.get("code", []),
                test_files=saved_artifacts.get("tests", []),
                doc_files=saved_artifacts.get("docs", []),
                total_files_saved=(
                    len(saved_artifacts.get("code", [])) +
                    len(saved_artifacts.get("tests", [])) +
                    len(saved_artifacts.get("docs", []))
                ),
                total_bytes=0,
            ),
            metrics=PipelineMetrics(
                total_elapsed_seconds=final_state.get("total_elapsed_seconds", 0.0),
                revision_iterations=final_state.get("revision_iteration", 0),
                max_revision_iterations=final_state.get("max_revision_iterations", 2),
                total_bugs_found=len(final_state.get("all_bug_reports", [])),
                total_files_generated=len(final_state.get("generated_files", [])),
                total_test_files=len(final_state.get("test_files", [])),
                total_doc_files=len(final_state.get("documentation_files", [])),
                pipeline_events_count=len(final_state.get("pipeline_events", [])),
            ),
            completed_at=datetime.now(timezone.utc),
        )

    @staticmethod
    def _build_requirements(state: dict[str, Any]) -> RequirementsOutput | None:
        doc = state.get("requirements_document", "")
        if not doc:
            return None
        return RequirementsOutput(
            document=doc,
            clarification_questions=state.get(
                "requirements_clarification_questions", []
            ),
            elapsed_seconds=state.get("requirements_elapsed_seconds", 0.0),
        )

    @staticmethod
    def _build_architecture(state: dict[str, Any]) -> ArchitectureOutput | None:
        doc = state.get("architecture_document", "")
        if not doc:
            return None
        return ArchitectureOutput(
            document=doc,
            open_questions=state.get("architect_open_questions", []),
            elapsed_seconds=state.get("architect_elapsed_seconds", 0.0),
        )

    @staticmethod
    def _build_code(state: dict[str, Any]) -> CodeOutput | None:
        doc_str = state.get("generated_code_document", "")
        if not doc_str:
            return None

        files: list[GeneratedFileSchema] = []
        try:
            doc = json.loads(doc_str)
            for f in doc.get("files", []):
                files.append(GeneratedFileSchema(
                    file_path=f.get("file_path", ""),
                    description=f.get("description", ""),
                    language=f.get("language", "python"),
                    dependencies=f.get("dependencies", []),
                    content=f.get("content", ""),
                ))
        except (json.JSONDecodeError, KeyError):
            pass

        return CodeOutput(
            files=files,
            file_count=len(files),
            implementation_notes=state.get("developer_implementation_notes", []),
            missing_info=state.get("developer_missing_info", []),
            elapsed_seconds=state.get("developer_elapsed_seconds", 0.0),
        )

    @staticmethod
    def _build_tests(state: dict[str, Any]) -> TestOutput | None:
        doc_str = state.get("test_document", "")
        if not doc_str:
            return None

        test_files: list[TestFileSchema] = []
        bugs: list[BugReportSchema] = []
        try:
            doc = json.loads(doc_str)
            for f in doc.get("test_files", []):
                test_files.append(TestFileSchema(
                    file_path=f.get("file_path", ""),
                    description=f.get("description", ""),
                    content=f.get("content", ""),
                ))
            for b in doc.get("potential_bugs", []):
                bugs.append(BugReportSchema(
                    id=b.get("id", "BUG-???"),
                    file=b.get("file", ""),
                    line=b.get("line"),
                    severity=b.get("severity", "low"),
                    category=b.get("category", "logic"),
                    description=b.get("description", ""),
                    suggestion=b.get("suggestion", ""),
                    status=b.get("status", "open"),
                    iteration=b.get("iteration", 0),
                ))
        except (json.JSONDecodeError, KeyError):
            pass

        return TestOutput(
            test_files=test_files,
            test_file_count=len(test_files),
            potential_bugs=bugs,
            severe_bug_count=sum(
                1 for b in bugs if b.severity in {"critical", "high"}
            ),
            coverage_estimate=state.get("test_coverage_estimate", ""),
            elapsed_seconds=state.get("tester_elapsed_seconds", 0.0),
        )

    @staticmethod
    def _build_documentation(
        state: dict[str, Any],
    ) -> DocumentationOutput | None:
        doc_str = state.get("documentation_document", "")
        if not doc_str:
            return None

        documents: list[DocumentationFileSchema] = []
        try:
            doc_data = json.loads(doc_str)
            for d in doc_data.get("documents", []):
                documents.append(DocumentationFileSchema(
                    document_type=d.get("document_type", ""),
                    file_name=d.get("file_name", ""),
                    title=d.get("title", ""),
                    content=d.get("content", ""),
                    word_count_estimate=d.get("word_count_estimate", 0),
                ))
        except (json.JSONDecodeError, KeyError):
            pass

        return DocumentationOutput(
            documents=documents,
            document_count=len(documents),
            assumptions=state.get("docs_assumptions", []),
            warnings=state.get("docs_warnings", []),
            elapsed_seconds=state.get("docs_elapsed_seconds", 0.0),
        )

    @staticmethod
    def _build_revision_history(
        state: dict[str, Any],
    ) -> list[RevisionRecordSchema]:
        """Build revision history list from state."""
        history: list[RevisionRecordSchema] = []
        for record in state.get("revision_history", []):
            history.append(RevisionRecordSchema(
                iteration=record.get("iteration", 0),
                timestamp=record.get("timestamp", ""),
                severe_bug_count=record.get("severe_bug_count", 0),
                medium_bug_count=record.get("medium_bug_count", 0),
                low_bug_count=record.get("low_bug_count", 0),
                bugs_addressed=record.get("bugs_addressed", []),
                triggered_by=record.get("triggered_by", ""),
            ))
        return history