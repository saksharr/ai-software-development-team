"""
Base Agent — abstract base class for all pipeline agents.
"""

from __future__ import annotations

import json
import re
import time
from abc import ABC, abstractmethod
from typing import Any

from app.utils.logger import get_logger

logger = get_logger(__name__)


class BaseAgent(ABC):
    """Abstract base class for all pipeline agents."""

    def __init__(
        self,
        llm:         Any,
        agent_name:  str,
        temperature: float = 0.2,
        max_tokens:  int   = 4096,
        max_retries: int   = 1,      # 1 retry = 2 total attempts max
    ) -> None:
        self.llm         = llm
        self.agent_name  = agent_name
        self.temperature = temperature
        self.max_tokens  = max_tokens
        self.max_retries = max_retries
        logger.debug("Agent initialised: %s", agent_name)

    @abstractmethod
    def run(self, state: dict[str, Any]) -> dict[str, Any]:
        """Execute the agent logic and return updated state."""

    def _safe_invoke(self, messages: list, attempt: int = 0) -> str:
        """Invoke the LLM with retry and rate limit handling."""
        try:
            response = self.llm.invoke(messages)
            content  = response.content
            logger.debug(
                "[%s] LLM response: %d chars",
                self.agent_name, len(content),
            )
            return content

        except Exception as exc:
            error_str = str(exc)

            # ── Rate limit (429) ──────────────────────────────────
            is_rate_limit = any(x in error_str.lower() for x in [
                "rate_limit_exceeded",
                "rate limit",
                "429",
                "too many requests",
                "quota exceeded",
            ])

            if is_rate_limit:
                wait_match = re.search(
                    r'try again in (\d+)m(\d+)', error_str, re.IGNORECASE
                )
                total_wait = (
                    int(wait_match.group(1)) * 60 + int(wait_match.group(2)) + 5
                    if wait_match else 30
                )
                if attempt < self.max_retries:
                    logger.warning(
                        "[%s] Rate limited. Waiting %ds (attempt %d/%d)",
                        self.agent_name, total_wait,
                        attempt + 1, self.max_retries,
                    )
                    time.sleep(total_wait)
                    return self._safe_invoke(messages, attempt + 1)
                raise RuntimeError(
                    f"[{self.agent_name}] Rate limit exceeded. "
                    f"Check your API quota."
                ) from exc

            # ── Degraded / Bad Request ────────────────────────────
            is_degraded = any(x in error_str for x in [
                "DEGRADED",
                "Bad Request",
                "400",
                "model_not_found",
                "does not exist",
            ])

            if is_degraded:
                raise RuntimeError(
                    f"[{self.agent_name}] Model unavailable or degraded. "
                    f"Change NVIDIA_MODEL in backend/.env to a working model. "
                    f"Recommended: meta/llama-3.1-70b-instruct"
                ) from exc

            # ── Other errors — exponential backoff ────────────────
            if attempt < self.max_retries:
                wait = 2 ** attempt
                logger.warning(
                    "[%s] LLM failed (attempt %d), retrying in %ds: %s",
                    self.agent_name, attempt + 1, wait, exc,
                )
                time.sleep(wait)
                return self._safe_invoke(messages, attempt + 1)

            logger.exception("[%s] LLM failed: %s", self.agent_name, exc)
            raise RuntimeError(
                f"[{self.agent_name}] LLM call failed after "
                f"{self.max_retries} retries: {exc}"
            ) from exc

    def _extract_json(self, raw: str) -> dict[str, Any]:
        """Extract and parse JSON using 8 strategies."""
        if not raw or not raw.strip():
            raise ValueError(f"[{self.agent_name}] Empty LLM response")

        text = raw.strip()

        # Strategy 1: Direct parse
        try:
            result = json.loads(text)
            if isinstance(result, dict):
                return result
        except json.JSONDecodeError:
            pass

        # Strategy 2: Strip markdown fences
        fence_match = re.search(r'```(?:json)?\s*\n([\s\S]*?)\n```', text)
        if fence_match:
            try:
                result = json.loads(fence_match.group(1).strip())
                if isinstance(result, dict):
                    return result
            except json.JSONDecodeError:
                pass

        # Strategy 3: Fix literal newlines inside strings (common LLM issue)
        try:
            fixed  = self._fix_newlines_in_strings(text)
            result = json.loads(fixed)
            if isinstance(result, dict):
                return result
        except (json.JSONDecodeError, ValueError):
            pass

        # Strategy 4: Strip preamble text before first {
        brace_idx = text.find('{')
        if brace_idx > 0:
            candidate = text[brace_idx:]
            try:
                result = json.loads(candidate)
                if isinstance(result, dict):
                    return result
            except json.JSONDecodeError:
                try:
                    result = json.loads(
                        self._fix_newlines_in_strings(candidate)
                    )
                    if isinstance(result, dict):
                        return result
                except (json.JSONDecodeError, ValueError):
                    pass

        # Strategy 5: Depth-matched brace extraction
        try:
            result = self._extract_braces_depth(text)
            if result is not None:
                return result
        except (json.JSONDecodeError, ValueError):
            pass

        # Strategy 6: Depth match + newline fix
        try:
            result = self._extract_braces_depth(
                self._fix_newlines_in_strings(text)
            )
            if result is not None:
                return result
        except (json.JSONDecodeError, ValueError):
            pass

        # Strategy 7: Fix trailing commas
        try:
            fixed  = self._fix_common_json_issues(text)
            result = json.loads(fixed)
            if isinstance(result, dict):
                return result
        except (json.JSONDecodeError, ValueError):
            pass

        # Strategy 8: All fixes combined
        try:
            fixed  = self._fix_newlines_in_strings(
                self._fix_common_json_issues(text)
            )
            result = json.loads(fixed)
            if isinstance(result, dict):
                return result
        except (json.JSONDecodeError, ValueError):
            pass

        logger.warning(
            "[%s] All JSON strategies failed.\n"
            "  Length: %d | First 100: %s | Last 100: %s",
            self.agent_name, len(text),
            repr(text[:100]), repr(text[-100:]),
        )
        raise ValueError(
            f"[{self.agent_name}] Cannot extract JSON from LLM response"
        )

    @staticmethod
    def _fix_newlines_in_strings(text: str) -> str:
        """Replace bare newlines inside JSON strings with escape sequences."""
        result      = []
        in_string   = False
        escape_next = False

        for ch in text:
            if escape_next:
                result.append(ch)
                escape_next = False
                continue
            if ch == '\\':
                result.append(ch)
                escape_next = True
                continue
            if ch == '"':
                in_string = not in_string
                result.append(ch)
                continue
            if in_string and ch == '\n':
                result.append('\\n')
                continue
            if in_string and ch == '\t':
                result.append('\\t')
                continue
            if in_string and ch == '\r':
                continue
            result.append(ch)

        return ''.join(result)

    @staticmethod
    def _extract_braces_depth(text: str) -> dict[str, Any] | None:
        """Find outermost balanced { } block using depth counting."""
        start = text.find('{')
        if start == -1:
            return None

        depth       = 0
        in_string   = False
        escape_next = False

        for i in range(start, len(text)):
            ch = text[i]
            if escape_next:
                escape_next = False
                continue
            if ch == '\\':
                escape_next = True
                continue
            if ch == '"':
                in_string = not in_string
                continue
            if in_string:
                continue
            if ch == '{':
                depth += 1
            elif ch == '}':
                depth -= 1
                if depth == 0:
                    candidate = text[start:i + 1]
                    result    = json.loads(candidate)
                    return result if isinstance(result, dict) else None

        return None

    @staticmethod
    def _fix_common_json_issues(text: str) -> str:
        """Fix trailing commas and extract the JSON object."""
        start = text.find('{')
        end   = text.rfind('}')
        if start == -1 or end == -1 or end <= start:
            raise ValueError("No JSON braces found")

        candidate = text[start:end + 1]
        candidate = re.sub(r',\s*([}\]])', r'\1', candidate)

        if '"' not in candidate and "'" in candidate:
            candidate = candidate.replace("'", '"')

        return candidate