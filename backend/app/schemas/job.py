"""Job request/response schemas.

Defines Pydantic models for scraping job operations including
login credentials and scraping configuration.
"""
from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field

from app.schemas.scraping_types import ScrapingType


class JobCreate(BaseModel):
    """Schema for creating a new scraping job."""
    
    url: str = Field(..., description="Target URL to scrape")
    login_url: Optional[str] = Field(
        None, 
        description="Login page URL if authentication is required"
    )
    login_username: Optional[str] = Field(
        None, 
        description="Username for target site login"
    )
    login_password: Optional[str] = Field(
        None, 
        description="Password for target site login"
    )
    scrape_type: ScrapingType = Field(
        default=ScrapingType.GENERAL,
        description="Type of content to scrape"
    )
    max_pages: int = Field(
        default=10,
        ge=1,
        le=1000,
        description="Maximum number of pages to scrape"
    )
    follow_pagination: bool = Field(
        default=True,
        description="Whether to follow pagination links"
    )
    config: Optional[dict] = Field(
        None,
        description="Additional job configuration options"
    )


class JobResponse(BaseModel):
    """Schema for job response data."""
    
    id: UUID = Field(..., description="Job's unique identifier")
    user_id: UUID = Field(..., description="Owner's user ID")
    url: str = Field(..., description="Target URL")
    login_url: Optional[str] = Field(None, description="Login page URL")
    scrape_type: str = Field(..., description="Type of content being scraped")
    status: str = Field(..., description="Current job status")
    max_pages: int = Field(default=10, description="Maximum pages to scrape")
    created_at: datetime = Field(..., description="Job creation timestamp")
    updated_at: Optional[datetime] = Field(None, description="Last update timestamp")
    
    model_config = {"from_attributes": True}


class JobListResponse(BaseModel):
    """Schema for paginated job list response."""
    
    jobs: list[JobResponse] = Field(..., description="List of jobs")
    total: int = Field(..., description="Total number of jobs")
