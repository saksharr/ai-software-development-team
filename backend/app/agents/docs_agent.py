"""
Documentation Agent.

Reads requirements, architecture, generated code, and tests to produce
a complete documentation suite.

Uses plain markdown section headers instead of JSON-with-embedded-strings,
which is far more reliable with smaller (8b) models.
"""

from __future__ import annotations

import json
import re
import time
from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage

from app.agents.base_agent import BaseAgent
from app.utils.logger import get_logger

logger = get_logger(__name__)

_SYSTEM = """You are a Senior Technical Writer.

Write complete documentation for the software project.

OUTPUT FORMAT — write each document separated by a header like this:

=== README.md ===
# Project Name
...full content...

=== INSTALLATION_GUIDE.md ===
# Installation Guide
...full content...

=== API_REFERENCE.md ===
# API Reference
...full content...

=== DEVELOPER_GUIDE.md ===
# Developer Guide
...full content...

Write real, detailed content for every section. No placeholders.
Start immediately with the first === header.
"""

# Map from filename → document_type
_DOC_TYPES = {
    "README.md":             "readme",
    "INSTALLATION_GUIDE.md": "installation",
    "API_REFERENCE.md":      "api_reference",
    "DEVELOPER_GUIDE.md":    "developer_guide",
    "index.md":              "index",
}


class DocsAgent(BaseAgent):
    """Documentation Agent that generates project documentation."""

    def __init__(self, llm: Any) -> None:
        super().__init__(llm=llm, agent_name="DocsAgent", temperature=0.3)

    def run(self, state: dict[str, Any]) -> dict[str, Any]:
        """Generate documentation from all pipeline outputs in state.

        Args:
            state: Pipeline state with all agent outputs.

        Returns:
            Updated state with documentation_document and related fields.
        """
        start_time = time.perf_counter()
        project    = state.get("project_name", "Project")
        reqs       = state.get("requirements_document", "")
        arch       = state.get("architecture_document", "")
        code_str   = state.get("generated_code_document", "")
        test_str   = state.get("test_document", "")

        logger.info("DocsAgent running for project: %s", project)

        file_paths = self._extract_file_paths(code_str)
        test_files = self._extract_test_files(test_str)

        messages = [
            SystemMessage(content=_SYSTEM),
            HumanMessage(content=(
                f"Project: {project}\n\n"
                f"Requirements:\n{reqs[:500]}\n\n"
                f"Architecture:\n{arch[:500]}\n\n"
                f"Source files:\n{file_paths}\n\n"
                f"Test files:\n{test_files}\n\n"
                "Write all 4 documentation files now."
            )),
        ]

        raw = self._safe_invoke(messages)

        # ── Parse markdown sections ───────────────────────────────
        documents = _parse_doc_sections(raw, project)

        # ── Fallback: JSON parse ──────────────────────────────────
        if not documents:
            logger.warning("DocsAgent: section parse yielded 0 docs — trying JSON")
            try:
                parsed    = self._extract_json(raw)
                documents = parsed.get("documents", [])
            except ValueError:
                logger.warning("DocsAgent: JSON parse also failed — using raw as README")
                # Last resort: treat entire response as README content
                if raw.strip():
                    documents = [{
                        "document_type":     "readme",
                        "file_name":         "README.md",
                        "title":             project,
                        "content":           raw.strip(),
                        "word_count_estimate": len(raw.split()),
                        "sections_covered":  ["Overview"],
                    }]

        elapsed = round(time.perf_counter() - start_time, 2)

        doc_document = json.dumps({
            "agent":                     "DocsAgent",
            "project_name":              project,
            "total_documents_generated": len(documents),
            "elapsed_seconds":           elapsed,
            "assumptions":               [],
            "warnings":                  [],
            "documents":                 documents,
        }, indent=2)

        markdown_map: dict[str, str] = {
            d.get("file_name", ""): d.get("content", "")
            for d in documents if d.get("file_name") and d.get("content")
        }

        updated = dict(state)
        updated["documentation_document"]      = doc_document
        updated["documentation_files"]         = documents
        updated["documentation_file_names"]    = [d.get("file_name", "") for d in documents]
        updated["documentation_markdown_map"]  = markdown_map
        updated["docs_assumptions"]            = []
        updated["docs_warnings"]               = []
        updated["docs_elapsed_seconds"]        = elapsed

        for doc in documents:
            dtype   = doc.get("document_type", "")
            content = doc.get("content", "")
            if dtype == "readme":
                updated["readme_content"] = content
            elif dtype == "installation":
                updated["installation_guide_content"] = content
            elif dtype == "api_reference":
                updated["api_reference_content"] = content
            elif dtype == "developer_guide":
                updated["developer_guide_content"] = content
            elif dtype == "index":
                updated["docs_index_content"] = content

        updated["pipeline_status"] = "completed"

        completed = list(updated.get("completed_agents", []))
        if "docs" not in completed:
            completed.append("docs")
        updated["completed_agents"]     = completed
        updated["current_agent"]        = "docs"
        updated["last_completed_agent"] = "docs"

        logger.info(
            "DocsAgent completed in %.1fs — %d documents",
            elapsed, len(documents),
        )
        return updated

    @staticmethod
    def _extract_file_paths(code_doc_str: str) -> str:
        """Extract file path list from developer's code document."""
        if not code_doc_str:
            return "No files generated."
        try:
            data  = json.loads(code_doc_str)
            files = data.get("files", [])
            return "\n".join(
                f"• {f.get('file_path', '')} — {f.get('description', '')}"
                for f in files
            ) or "No files."
        except (json.JSONDecodeError, AttributeError):
            return "File list unavailable."

    @staticmethod
    def _extract_test_files(test_doc_str: str) -> str:
        """Extract test file path list from tester's document."""
        if not test_doc_str:
            return "No tests generated."
        try:
            data  = json.loads(test_doc_str)
            files = data.get("test_files", [])
            return "\n".join(
                f"• {f.get('file_path', '')} — {f.get('description', '')}"
                for f in files
            ) or "No tests."
        except (json.JSONDecodeError, AttributeError):
            return "Test file list unavailable."


# ── Parsing helpers ───────────────────────────────────────────────────────────

def _parse_doc_sections(raw: str, project: str) -> list[dict]:
    """Parse documents separated by === FILENAME.md === headers.

    Args:
        raw:     Raw LLM response.
        project: Project name used as fallback title.

    Returns:
        List of document dicts.
    """
    documents: list[dict] = []

    # Split on === FILENAME.md === headers
    parts = re.split(r'={3,}\s*([^\n=]+\.md)\s*={3,}', raw)

    # parts is [preamble, filename1, content1, filename2, content2, ...]
    if len(parts) >= 3:
        for i in range(1, len(parts) - 1, 2):
            file_name = parts[i].strip()
            content   = parts[i + 1].strip() if i + 1 < len(parts) else ""

            if not content or len(content) < 20:
                continue

            doc_type = _DOC_TYPES.get(file_name, "documentation")
            title    = _infer_title(content, file_name)

            documents.append({
                "document_type":     doc_type,
                "file_name":         file_name,
                "title":             title,
                "content":           content,
                "word_count_estimate": len(content.split()),
                "sections_covered":  _infer_sections(content),
            })

    # Fallback: look for # H1 headers separated by blank lines
    if not documents:
        logger.debug("DocsAgent: === split found 0 docs — trying H1 split fallback")
        documents = _parse_h1_sections(raw, project)

    return documents


def _parse_h1_sections(raw: str, project: str) -> list[dict]:
    """Parse big markdown sections separated by H1 headers as fallback."""
    documents: list[dict] = []
    chunks = re.split(r'\n(?=# )', raw)

    known_types = [
        ("readme",          ["readme", "overview", project.lower()]),
        ("installation",    ["install", "setup", "getting started"]),
        ("api_reference",   ["api reference", "api doc", "endpoints"]),
        ("developer_guide", ["developer", "contributing", "architecture"]),
    ]

    used: set[str] = set()
    for chunk in chunks:
        chunk = chunk.strip()
        if len(chunk) < 30:
            continue
        first_line = chunk.splitlines()[0].lstrip("# ").strip().lower()
        doc_type   = "documentation"
        file_name  = ""

        for dtype, keywords in known_types:
            if dtype in used:
                continue
            if any(kw in first_line for kw in keywords):
                doc_type  = dtype
                file_name = next(
                    (k for k, v in _DOC_TYPES.items() if v == dtype),
                    f"{dtype.upper()}.md",
                )
                used.add(dtype)
                break

        if not file_name:
            file_name = f"doc_{len(documents)+1}.md"

        documents.append({
            "document_type":     doc_type,
            "file_name":         file_name,
            "title":             chunk.splitlines()[0].lstrip("# ").strip(),
            "content":           chunk,
            "word_count_estimate": len(chunk.split()),
            "sections_covered":  _infer_sections(chunk),
        })

    return documents


def _infer_title(content: str, filename: str) -> str:
    """Extract title from first H1 line or use filename."""
    m = re.search(r'^#\s+(.+)', content, re.MULTILINE)
    return m.group(1).strip() if m else filename.replace(".md", "").replace("_", " ").title()


def _infer_sections(content: str) -> list[str]:
    """Extract H2 section names from content."""
    return [
        m.group(1).strip()
        for m in re.finditer(r'^##\s+(.+)', content, re.MULTILINE)
    ][:8]