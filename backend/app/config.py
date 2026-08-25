"""
Application configuration via pydantic-settings.
Supports multiple LLM providers via LLM_PROVIDER switch.
"""

from __future__ import annotations

import json
import secrets
from functools import lru_cache
from pathlib import Path
from typing import Any

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central application configuration supporting multiple LLM providers."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    # ── Application ───────────────────────────────────────────────
    APP_NAME: str = "AI Software Development Team"
    APP_VERSION: str = "1.0.0"
    APP_ENV: str = "development"
    DEBUG: bool = False
    SECRET_KEY: str = Field(default_factory=lambda: secrets.token_hex(32))

    # ── API ───────────────────────────────────────────────────────
    API_PREFIX: str = "/api/v1"
    ALLOWED_ORIGINS: list[str] = Field(
        default=["http://localhost:3000", "http://localhost:5173"]
    )

    # ── Provider selection ────────────────────────────────────────
    LLM_PROVIDER: str = "nvidia"

    # ── NVIDIA NIM ────────────────────────────────────────────────
    NVIDIA_API_KEY: str = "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"
    NVIDIA_MODEL:   str = "meta/llama-3.1-8b-instruct"
    NVIDIA_BASE_URL: str = "https://integrate.api.nvidia.com/v1"


    # ── Groq ──────────────────────────────────────────────────────
    GROQ_API_KEY: str = ""
    GROQ_MODEL: str = "llama-3.3-70b-versatile"

    # ── Gemini ────────────────────────────────────────────────────
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-1.5-flash"

    # ── Ollama ────────────────────────────────────────────────────
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "llama3.2"

    # ── Together AI ───────────────────────────────────────────────
    TOGETHER_API_KEY: str = ""
    TOGETHER_MODEL: str = "meta-llama/Llama-3-70b-chat-hf"

    # ── OpenAI ────────────────────────────────────────────────────
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4o"

    # ── Shared LLM settings ───────────────────────────────────────
    LLM_MAX_TOKENS: int = 2000
    LLM_TEMPERATURE: float = 0.2
    LLM_REQUEST_TIMEOUT: int = 180

    # ── Database ──────────────────────────────────────────────────
    DATABASE_URL: str = "sqlite+aiosqlite:///./data/ai_dev_team.db"
    DATABASE_ECHO: bool = False

    # ── Storage ───────────────────────────────────────────────────
    STORAGE_ROOT: str = "./storage"
    MAX_STORAGE_MB: int = 500

    # ── Pipeline ──────────────────────────────────────────────────
    MAX_REVISION_ITERATIONS: int = 1
    PIPELINE_RECURSION_LIMIT: int = 25
    PIPELINE_TIMEOUT_SECONDS: int = 600
    WORKER_THREADS: int = 4

    # ── Validators ────────────────────────────────────────────────

    @field_validator("ALLOWED_ORIGINS", mode="before")
    @classmethod
    def parse_origins(cls, v: Any) -> list[str]:
        """Handle all possible formats for ALLOWED_ORIGINS.

        Accepts:
          - JSON array string:  '["http://localhost:3000"]'
          - Comma separated:    'http://localhost:3000,http://localhost:5173'
          - Python list:        ["http://localhost:3000"]

        Args:
            v: Raw value from environment or .env file.

        Returns:
            List of origin strings.
        """
        # Already a list — return as is
        if isinstance(v, list):
            return [str(item).strip() for item in v if item]

        if isinstance(v, str):
            v = v.strip()

            # Empty string — return defaults
            if not v:
                return ["http://localhost:3000", "http://localhost:5173"]

            # Try JSON array format first: ["url1", "url2"]
            if v.startswith("["):
                try:
                    parsed = json.loads(v)
                    if isinstance(parsed, list):
                        return [str(item).strip() for item in parsed if item]
                except json.JSONDecodeError:
                    pass

            # Fall back to comma-separated: url1,url2
            return [item.strip() for item in v.split(",") if item.strip()]

        # Unknown type — return defaults
        return ["http://localhost:3000", "http://localhost:5173"]

    @field_validator("STORAGE_ROOT", mode="before")
    @classmethod
    def resolve_storage(cls, v: str) -> str:
        """Resolve relative path to absolute path.

        Args:
            v: Raw storage root value.

        Returns:
            Absolute path string.
        """
        return str(Path(v).resolve())

    @field_validator("APP_ENV", mode="before")
    @classmethod
    def validate_env(cls, v: str) -> str:
        """Ensure APP_ENV is a valid value.

        Args:
            v: Raw APP_ENV value.

        Returns:
            Validated environment string.

        Raises:
            ValueError: If value is not one of the allowed options.
        """
        allowed = {"development", "staging", "production"}
        if v not in allowed:
            return "development"
        return v

    @model_validator(mode="after")
    def validate_provider_config(self) -> "Settings":
        """Ensure the selected provider has required credentials.

        Returns:
            Self after validation.

        Raises:
            ValueError: If required API key is missing.
        """
        provider = self.LLM_PROVIDER.lower()

        required_keys = {
            "groq":     ("GROQ_API_KEY",    self.GROQ_API_KEY),
            "gemini":   ("GEMINI_API_KEY",  self.GEMINI_API_KEY),
            "together": ("TOGETHER_API_KEY",self.TOGETHER_API_KEY),
            "openai":   ("OPENAI_API_KEY",  self.OPENAI_API_KEY),
            "nvidia":   ("NVIDIA_API_KEY",  self.NVIDIA_API_KEY),
        }

        if provider in required_keys:
            key_name, key_value = required_keys[provider]
            if not key_value or key_value.startswith("your_") or key_value == "":
                raise ValueError(
                    f"\n\n"
                    f"  LLM_PROVIDER='{provider}' requires {key_name} to be set.\n"
                    f"  Open backend/.env and set:\n"
                    f"  {key_name}=\"your_actual_api_key_here\"\n"
                )

        return self

    # ── Computed properties ───────────────────────────────────────

    @property
    def active_model(self) -> str:
        """Return the model name for the currently active provider.

        Returns:
            Model name string.
        """
        model_map = {
            "groq":     self.GROQ_MODEL,
            "gemini":   self.GEMINI_MODEL,
            "ollama":   self.OLLAMA_MODEL,
            "together": self.TOGETHER_MODEL,
            "openai":   self.OPENAI_MODEL,
            "nvidia":   self.NVIDIA_MODEL,
        }
        return model_map.get(self.LLM_PROVIDER.lower(), self.NVIDIA_MODEL)

    @property
    def storage_path(self) -> Path:
        """Return storage root as a Path, creating it if needed.

        Returns:
            Absolute Path to storage directory.
        """
        path = Path(self.STORAGE_ROOT)
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def is_production(self) -> bool:
        """Return True if running in production mode.

        Returns:
            Boolean production flag.
        """
        return self.APP_ENV == "production"

    @property
    def is_development(self) -> bool:
        """Return True if running in development mode.

        Returns:
            Boolean development flag.
        """
        return self.APP_ENV == "development"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached Settings singleton.

    Returns:
        Validated Settings instance.
    """
    return Settings()


settings = get_settings()