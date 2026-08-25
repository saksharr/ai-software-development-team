"""
Common Pydantic response schemas shared across all routes.
"""

from __future__ import annotations

from typing import Any, Generic, Optional, TypeVar

from pydantic import BaseModel

DataT = TypeVar("DataT")


class APIResponse(BaseModel, Generic[DataT]):
    """Generic wrapper for all successful API responses."""
    success: bool    = True
    message: str     = "OK"
    data:    DataT | None = None


class ErrorDetail(BaseModel):
    """Single field-level validation error."""
    code:    str            = ""
    field:   str            = ""
    message: str            = ""
    context: dict[str, Any] = {}


class ErrorResponse(BaseModel):
    """Standard error response body."""
    success:  bool               = False
    error:    str                = "ERROR"
    message:  str                = "An error occurred."
    details:  list[ErrorDetail]  = []