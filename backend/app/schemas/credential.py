from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class CredentialCreate(BaseModel):
    provider: str = Field(..., min_length=2, max_length=50)
    api_key: str = Field(..., min_length=1, max_length=4096)


class CredentialResponse(BaseModel):
    id: UUID
    provider: str
    key_mask: str
    is_active: bool
    created_at: datetime
    updated_at: datetime | None = None

    model_config = {"from_attributes": True}


class CredentialListResponse(BaseModel):
    credentials: list[CredentialResponse]
    total: int
