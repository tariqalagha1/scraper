"""Export service.

Handles export generation orchestration.
"""
from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.export import Export
from app.models.result import Result
from app.models.run import Run
from app.models.job import Job
from app.schemas.export import ExportCreate, ExportFormat
from app.queue.tasks import generate_export


async def create_export(
    db: AsyncSession, export_data: ExportCreate, user_id: int
) -> Export:
    """Create a new export job.
    
    Args:
        db: Database session
        export_data: Export creation data
        user_id: User ID for ownership check
        
    Returns:
        Created export placeholder
    """
    # Verify user owns all results
    for result_id in export_data.result_ids:
        result = await db.execute(
            select(Result)
            .join(Run)
            .join(Job)
            .where(Result.id == result_id, Job.user_id == user_id)
        )
        if not result.scalar_one_or_none():
            raise ValueError(f"Result {result_id} not found or not accessible")
    
    # Create export record for first result (placeholder)
    export = Export(
        result_id=export_data.result_ids[0],
        format=export_data.format.value,
        file_path="",  # Will be updated by task
    )
    db.add(export)
    await db.commit()
    await db.refresh(export)
    
    # Trigger async export generation
    generate_export.delay(export.id, export_data.result_ids, export_data.format.value)
    
    return export


async def get_export_by_id(
    db: AsyncSession, export_id: int, user_id: int
) -> Optional[Export]:
    """Get an export by ID for a specific user.
    
    Args:
        db: Database session
        export_id: Export ID
        user_id: User ID for ownership check
        
    Returns:
        Export if found and owned by user, None otherwise
    """
    result = await db.execute(
        select(Export)
        .join(Result)
        .join(Run)
        .join(Job)
        .where(Export.id == export_id, Job.user_id == user_id)
    )
    return result.scalar_one_or_none()


async def get_exports_by_user(
    db: AsyncSession, user_id: int, skip: int = 0, limit: int = 100
) -> List[Export]:
    """Get all exports for a user.
    
    Args:
        db: Database session
        user_id: User ID
        skip: Number of records to skip
        limit: Maximum number of records to return
        
    Returns:
        List of exports
    """
    result = await db.execute(
        select(Export)
        .join(Result)
        .join(Run)
        .join(Job)
        .where(Job.user_id == user_id)
        .offset(skip)
        .limit(limit)
        .order_by(Export.created_at.desc())
    )
    return list(result.scalars().all())


async def get_export_file_path(
    db: AsyncSession, export_id: int, user_id: int
) -> Optional[str]:
    """Get the file path for an export.
    
    Args:
        db: Database session
        export_id: Export ID
        user_id: User ID for ownership check
        
    Returns:
        File path if found and owned by user, None otherwise
    """
    export = await get_export_by_id(db, export_id, user_id)
    if not export or not export.file_path:
        return None
    return export.file_path
