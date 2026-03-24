"""Result request/response schemas.

Defines Pydantic models for scraped result operations.
"""
from datetime import datetime
from typing import Any, Optional
from uuid import UUID

from pydantic import BaseModel, Field


class ResultResponse(BaseModel):
    """Schema for result response data."""
    
    id: UUID = Field(..., description="Result's unique identifier")
    run_id: UUID = Field(..., description="Parent run's ID")
    data_json: dict[str, Any] = Field(..., description="Extracted data as JSON")
    data_type: str = Field(..., description="Type of data extracted")
    url: str = Field(..., description="Source URL of the data")
    raw_html_path: Optional[str] = Field(None, description="Path to stored raw HTML")
    screenshot_path: Optional[str] = Field(None, description="Path to stored screenshot")
    created_at: datetime = Field(..., description="Result creation timestamp")
    
    model_config = {"from_attributes": True}


class ResultListResponse(BaseModel):
    """Schema for paginated result list response."""
    
    results: list[ResultResponse] = Field(..., description="List of results")
    total: int = Field(..., description="Total number of results")
