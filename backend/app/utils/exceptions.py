"""
Custom exception hierarchy for the AI Dev Team application.
"""

from __future__ import annotations


class AppError(Exception):
    """Base exception for all application errors."""


class ProjectNotFoundError(AppError):
    """Raised when a project or generation is not found."""


class ArtifactNotFoundError(AppError):
    """Raised when an artifact is not found."""


class AgentExecutionError(AppError):
    """Raised when an agent fails to produce valid output."""


class PipelineError(AppError):
    """Raised for orchestration-level pipeline failures."""


class LLMTimeoutError(AppError):
    """Raised when the LLM call exceeds the timeout."""


class StorageError(AppError):
    """Raised when artifact file I/O fails."""


class ValidationError(AppError):
    """Raised when domain validation fails."""


class AuthenticationError(AppError):
    """Raised when API key authentication fails."""