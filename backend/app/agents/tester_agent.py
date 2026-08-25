"""
Tester Agent.

Reads generated code and produces a pytest test suite.
Uses plain-text / markdown output instead of JSON-with-embedded-code
to avoid escaping failures on smaller models.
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

_SYSTEM = """You are a QA Automation Engineer specialising in Python pytest.

Write a complete test suite for the provided project.

OUTPUT FORMAT — use this pattern for every test file:

### File: tests/test_<name>.py
```python
# test code here
```

Then after all test files, output a bug list in this exact format:

BUGS:
- BUG-001 | high | app/services/user_service.py | Missing null check before query | Add input validation
- BUG-002 | medium | app/routes/auth.py | No rate limiting | Add slowapi rate limiter

Severity levels: critical, high, medium, low
Start immediately with the first ### File: header. No preamble.
"""


class TesterAgent(BaseAgent):
    """Tester Agent that generates pytest test suites."""

    def __init__(self, llm: Any) -> None:
        super().__init__(llm=llm, agent_name="TesterAgent", temperature=0.1)

    def run(self, state: dict[str, Any]) -> dict[str, Any]:
        """Generate tests and bug reports from generated code.

        Args:
            state: Current pipeline state containing generated_code_document.

        Returns:
            Updated state with test_document, test_files, and potential_bugs.
        """
        start_time   = time.perf_counter()
        project      = state.get("project_name", "Project")
        code_doc_str = state.get("generated_code_document", "")

        logger.info("TesterAgent running for project: %s", project)

        code_summary = self._summarise_code(code_doc_str)

        messages = [
            SystemMessage(content=_SYSTEM),
            HumanMessage(content=(
                f"Project: {project}\n\n"
                f"Source code summary:\n{code_summary}\n\n"
                "Generate the complete pytest test suite and bug list now."
            )),
        ]

        raw = self._safe_invoke(messages)

        # ── Parse test files (markdown) ───────────────────────────
        test_files = _parse_test_files(raw)

        # ── Parse bug list (plain text) ───────────────────────────
        bugs = _parse_bugs(raw)

        # ── Fallback: JSON parse if markdown failed ────────────────
        if not test_files:
            logger.warning("TesterAgent: markdown parse yielded 0 files — trying JSON")
            try:
                parsed     = self._extract_json(raw)
                test_files = parsed.get("test_files", [])
                if not bugs:
                    bugs   = parsed.get("potential_bugs", [])
            except ValueError:
                logger.warning("TesterAgent: JSON parse also failed — using empty test suite")

        elapsed = round(time.perf_counter() - start_time, 2)

        test_document = json.dumps({
            "test_files":     test_files,
            "potential_bugs": bugs,
            "test_count":     len(test_files),
        }, indent=2)

        updated = dict(state)
        updated["test_document"]          = test_document
        updated["test_files"]             = test_files
        updated["potential_bugs"]         = bugs
        updated["test_coverage_estimate"] = "Medium"
        updated["tester_elapsed_seconds"] = elapsed

        completed = list(updated.get("completed_agents", []))
        if "tester" not in completed:
            completed.append("tester")
        updated["completed_agents"]     = completed
        updated["current_agent"]        = "tester"
        updated["last_completed_agent"] = "tester"

        logger.info(
            "TesterAgent completed in %.1fs — %d test files, %d bugs",
            elapsed, len(test_files), len(bugs),
        )
        return updated

    @staticmethod
    def _summarise_code(code_doc_str: str) -> str:
        """Build a detailed summary of generated files for the test prompt."""
        if not code_doc_str:
            return "No code available."
        try:
            data  = json.loads(code_doc_str)
            files = data.get("files", [])
            lines = []
            for f in files:  # all files, no cap
                path    = f.get("file_path", "")
                content = f.get("content", "")
                # Skip config / env / non-testable files
                if path.endswith((".env", ".ini", ".cfg", ".toml", "requirements.txt")):
                    continue
                # Send up to 1200 chars of each file so the LLM sees real logic
                preview = content[:1200]
                if len(content) > 1200:
                    preview += f"\n# ... ({len(content) - 1200} more chars)"
                lines.append(f"FILE: {path}\n{preview}\n")
            return "\n---\n".join(lines) if lines else "No files."
        except (json.JSONDecodeError, AttributeError):
            return code_doc_str[:3000]


# ── Parsing helpers ───────────────────────────────────────────────────────────

def _parse_test_files(raw: str) -> list[dict]:
    """Extract test files from ### File: ... ``` ... ``` blocks."""
    files: list[dict] = []
    pattern = re.compile(
        r'###\s+[Ff]ile:\s*([^\n`]+)\n'
        r'```(?:\w+)?\n'
        r'([\s\S]*?)'
        r'```',
        re.MULTILINE,
    )
    for m in pattern.finditer(raw):
        path    = m.group(1).strip().strip('`').strip()
        content = m.group(2).strip()
        if path and len(content) > 10:
            files.append({
                "file_path":   path,
                "description": "pytest test file",
                "content":     content,
            })

    # Fallback: plain python blocks
    if not files:
        plain = re.compile(r'```python\n([\s\S]+?)```', re.MULTILINE)
        for i, m in enumerate(plain.finditer(raw)):
            content = m.group(1).strip()
            if "def test_" in content and len(content) > 30:
                files.append({
                    "file_path":   f"tests/test_suite_{i+1}.py",
                    "description": "pytest test file",
                    "content":     content,
                })

    return files


def _parse_bugs(raw: str) -> list[dict]:
    """Parse bug lines from the BUGS: section.

    Expected format:
        - BUG-001 | high | file.py | description | suggestion
    """
    bugs: list[dict] = []

    # Find the BUGS: section
    bugs_section = ""
    m = re.search(r'BUGS?:\s*\n([\s\S]+?)(?:\n#{1,3}\s|\Z)', raw, re.IGNORECASE)
    if m:
        bugs_section = m.group(1)
    else:
        # Try from end of last ``` block
        last_fence = raw.rfind("```")
        if last_fence != -1:
            bugs_section = raw[last_fence + 3:]

    if not bugs_section:
        return bugs

    line_re = re.compile(
        r'-\s*(BUG-\d+)\s*\|\s*(\w+)\s*\|\s*([^\|]+)\s*\|\s*([^\|]+)\s*(?:\|\s*(.+))?'
    )
    for i, line in enumerate(bugs_section.splitlines()):
        lm = line_re.search(line)
        if lm:
            bugs.append({
                "id":          lm.group(1).strip(),
                "severity":    lm.group(2).strip().lower(),
                "file":        lm.group(3).strip(),
                "description": lm.group(4).strip(),
                "suggestion":  (lm.group(5) or "").strip(),
                "status":      "open",
            })
        elif line.strip().startswith("-") and "|" in line and i < 30:
            # Best-effort parse of less-structured bug line
            parts = [p.strip() for p in line.lstrip("-").split("|")]
            if len(parts) >= 3:
                bugs.append({
                    "id":          f"BUG-{i+1:03d}",
                    "severity":    parts[0].lower() if parts[0] in {
                        "critical", "high", "medium", "low"
                    } else "medium",
                    "file":        parts[1] if len(parts) > 1 else "",
                    "description": parts[2] if len(parts) > 2 else parts[0],
                    "suggestion":  parts[3] if len(parts) > 3 else "",
                    "status":      "open",
                })

    return bugs