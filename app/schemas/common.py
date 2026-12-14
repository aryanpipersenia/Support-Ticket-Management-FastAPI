"""Shared / generic response schemas."""

from typing import Generic, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


class Page(BaseModel, Generic[T]):
    """Envelope for any paginated list response.

    Using a single generic envelope keeps list endpoints consistent:
    ``{"items": [...], "total": 42, "page": 1, "size": 10, "pages": 5}``.
    """

    items: list[T]
    total: int = Field(description="Total number of matching records")
    page: int = Field(description="Current page number (1-based)")
    size: int = Field(description="Page size")
    pages: int = Field(description="Total number of pages")


class Message(BaseModel):
    """Simple acknowledgement payload."""

    detail: str
