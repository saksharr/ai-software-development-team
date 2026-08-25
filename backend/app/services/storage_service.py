"""
Storage Service — saves pipeline artefacts to the filesystem.

Directory layout:
    storage/
    └── {generation_id}/
        ├── metadata.json
        ├── code/
        │   └── (generated source files)
        ├── tests/
        │   └── (generated test files)
        └── docs/
            └── (generated markdown files)
"""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.utils.logger import get_logger

logger = get_logger(__name__)


class StorageService:
    """Manages filesystem persistence of all pipeline artefacts.

    Attributes:
        storage_root: Absolute path to the top-level storage directory.
    """

    METADATA_FILENAME = "metadata.json"

    def __init__(self, storage_root: Path) -> None:
        """Initialise the StorageService.

        Args:
            storage_root: Absolute path to the storage root directory.
        """
        self.storage_root = Path(storage_root)
        self.storage_root.mkdir(parents=True, exist_ok=True)
        logger.info("StorageService initialised at %s", self.storage_root)

    def save_generation(
        self,
        generation_id: str,
        pipeline_state: dict[str, Any],
        metadata: dict[str, Any] | None = None,
    ) -> dict[str, list[str]]:
        """Persist all artefacts from a completed pipeline run.

        Args:
            generation_id: Unique run identifier used as the directory name.
            pipeline_state: Final LangGraph AgentState dict.
            metadata: Optional extra metadata to write to metadata.json.

        Returns:
            Dictionary mapping category to list of saved file paths:
            {
                "code":  [str, ...],
                "tests": [str, ...],
                "docs":  [str, ...]
            }
        """
        gen_dir = self._make_generation_dir(generation_id)

        # Always return lists — never integers
        saved: dict[str, list[str]] = {
            "code":  [],
            "tests": [],
            "docs":  [],
        }

        # ── Code files ──────────────────────────────────────────────
        code_doc_str = pipeline_state.get("generated_code_document", "")
        if code_doc_str:
            try:
                saved["code"] = self._save_code_files(gen_dir, code_doc_str)
            except Exception as exc:
                logger.warning("Failed to save code files: %s", exc)

        # ── Test files ──────────────────────────────────────────────
        test_doc_str = pipeline_state.get("test_document", "")
        if test_doc_str:
            try:
                saved["tests"] = self._save_test_files(gen_dir, test_doc_str)
            except Exception as exc:
                logger.warning("Failed to save test files: %s", exc)

        # ── Documentation files ─────────────────────────────────────
        markdown_map: dict[str, str] = pipeline_state.get(
            "documentation_markdown_map", {}
        )
        if markdown_map and isinstance(markdown_map, dict):
            try:
                saved["docs"] = self._save_doc_files(gen_dir, markdown_map)
            except Exception as exc:
                logger.warning("Failed to save doc files: %s", exc)

        # ── metadata.json ───────────────────────────────────────────
        try:
            meta = {
                "generation_id":     generation_id,
                "project_name":      pipeline_state.get("project_name", ""),
                "problem_statement": pipeline_state.get("user_requirements", ""),
                "status":            pipeline_state.get("pipeline_status", ""),
                "revision_iterations": pipeline_state.get("revision_iteration", 0),
                "total_bugs":        len(pipeline_state.get("all_bug_reports", [])),
                "saved_at":          datetime.now(timezone.utc).isoformat(),
                "files": {
                    "code":  len(saved["code"]),
                    "tests": len(saved["tests"]),
                    "docs":  len(saved["docs"]),
                },
                **(metadata or {}),
            }
            self._write_json(gen_dir / self.METADATA_FILENAME, meta)
        except Exception as exc:
            logger.warning("Failed to write metadata.json: %s", exc)

        logger.info(
            "Generation '%s' saved — code=%d  tests=%d  docs=%d",
            generation_id,
            len(saved["code"]),
            len(saved["tests"]),
            len(saved["docs"]),
        )
        return saved

    def get_generation_path(self, generation_id: str) -> Path:
        """Return the storage directory for a given generation ID.

        Args:
            generation_id: Unique run identifier.

        Returns:
            Absolute Path to the generation directory.
        """
        return self.storage_root / generation_id

    def generation_exists(self, generation_id: str) -> bool:
        """Return True if the generation directory exists on disk.

        Args:
            generation_id: Unique run identifier.

        Returns:
            True if the directory exists.
        """
        return self.get_generation_path(generation_id).is_dir()

    def list_generations(self) -> list[dict[str, Any]]:
        """List all generation runs stored on disk.

        Returns:
            List of metadata dicts (one per generation directory).
        """
        results: list[dict[str, Any]] = []
        for item in sorted(self.storage_root.iterdir()):
            if not item.is_dir():
                continue
            meta_path = item / self.METADATA_FILENAME
            if meta_path.exists():
                try:
                    results.append(
                        json.loads(meta_path.read_text(encoding="utf-8"))
                    )
                except (json.JSONDecodeError, OSError):
                    pass
        return results

    def read_file(self, generation_id: str, relative_path: str) -> str:
        """Read a single artefact file as UTF-8 text.

        Args:
            generation_id: Unique run identifier.
            relative_path: Path relative to the generation directory.

        Returns:
            File content string.

        Raises:
            FileNotFoundError: If the file does not exist.
        """
        full_path = (
            self.get_generation_path(generation_id) / relative_path
        ).resolve()
        gen_dir = self.get_generation_path(generation_id).resolve()

        # Path traversal guard
        if not str(full_path).startswith(str(gen_dir)):
            raise PermissionError(
                f"Path traversal attempt blocked: {relative_path}"
            )

        if not full_path.is_file():
            raise FileNotFoundError(
                f"File not found: {full_path}"
            )

        return full_path.read_text(encoding="utf-8")

    # ── Private helpers ───────────────────────────────────────────────

    def _make_generation_dir(self, generation_id: str) -> Path:
        """Create and return the generation-specific storage directory.

        Args:
            generation_id: Unique run identifier.

        Returns:
            Absolute Path to the created directory.
        """
        gen_dir = self.storage_root / generation_id
        gen_dir.mkdir(parents=True, exist_ok=True)
        return gen_dir

    def _save_code_files(
        self,
        gen_dir: Path,
        code_doc_str: str,
    ) -> list[str]:
        """Parse developer JSON and write source files to disk.

        Args:
            gen_dir: Generation storage directory.
            code_doc_str: JSON string from DeveloperAgent.

        Returns:
            List of absolute file paths that were written.
        """
        try:
            data = json.loads(code_doc_str)
        except json.JSONDecodeError as exc:
            logger.warning("Cannot parse code document as JSON: %s", exc)
            return []

        code_dir = gen_dir / "code"
        saved: list[str] = []

        for file in data.get("files", []):
            path    = file.get("file_path", "")
            content = file.get("content", "")
            if not path or not content:
                continue
            try:
                abs_path = self._safe_write(code_dir, path, content)
                saved.append(str(abs_path))
            except Exception as exc:
                logger.warning("Failed to write code file %s: %s", path, exc)

        return saved

    def _save_test_files(
        self,
        gen_dir: Path,
        test_doc_str: str,
    ) -> list[str]:
        """Parse tester JSON and write test files to disk.

        Args:
            gen_dir: Generation storage directory.
            test_doc_str: JSON string from TesterAgent.

        Returns:
            List of absolute file paths that were written.
        """
        try:
            data = json.loads(test_doc_str)
        except json.JSONDecodeError as exc:
            logger.warning("Cannot parse test document as JSON: %s", exc)
            return []

        tests_dir = gen_dir / "tests"
        saved: list[str] = []

        for file in data.get("test_files", []):
            path    = file.get("file_path", "")
            content = file.get("content", "")
            if not path or not content:
                continue
            try:
                abs_path = self._safe_write(tests_dir, path, content)
                saved.append(str(abs_path))
            except Exception as exc:
                logger.warning("Failed to write test file %s: %s", path, exc)

        return saved

    def _save_doc_files(
        self,
        gen_dir: Path,
        markdown_map: dict[str, str],
    ) -> list[str]:
        """Write documentation Markdown files to the docs directory.

        Args:
            gen_dir: Generation storage directory.
            markdown_map: Mapping of filename to Markdown content.

        Returns:
            List of absolute file paths that were written.
        """
        docs_dir = gen_dir / "docs"
        saved: list[str] = []

        for file_name, content in markdown_map.items():
            if not isinstance(file_name, str) or not isinstance(content, str):
                continue
            if not content.strip():
                continue

            safe_name = self._sanitise_filename(file_name)
            if not safe_name.endswith(".md"):
                safe_name += ".md"

            try:
                abs_path = self._safe_write(docs_dir, safe_name, content)
                saved.append(str(abs_path))
            except Exception as exc:
                logger.warning("Failed to write doc file %s: %s", file_name, exc)

        return saved

    @staticmethod
    def _safe_write(
        base_dir: Path,
        relative_path: str,
        content: str,
    ) -> Path:
        """Write content to base_dir/relative_path with path-traversal guard.

        Args:
            base_dir: Absolute base directory.
            relative_path: Relative file path (may include subdirectories).
            content: UTF-8 text content to write.

        Returns:
            Absolute Path of the written file.

        Raises:
            PermissionError: If path traversal is detected.
            OSError: If the file cannot be written.
        """
        target = (base_dir / relative_path).resolve()

        # Path traversal guard
        if not str(target).startswith(str(base_dir.resolve())):
            raise PermissionError(
                f"Path traversal blocked: {relative_path}"
            )

        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        return target

    @staticmethod
    def _sanitise_filename(name: str) -> str:
        """Strip path-traversal segments and dangerous characters.

        Args:
            name: Raw file name string.

        Returns:
            Sanitised file name safe for use in docs directory.
        """
        parts     = [p for p in Path(name).parts if p not in {".", ".."}]
        sanitised = "/".join(parts)
        return re.sub(r"[^\w/.\-]", "_", sanitised)

    @staticmethod
    def _write_json(path: Path, data: dict[str, Any]) -> None:
        """Write a dict as formatted JSON to a file.

        Args:
            path: Absolute file path to write.
            data: JSON-serialisable dictionary.
        """
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(data, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )