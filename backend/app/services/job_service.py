"""Job service.

Handles job CRUD operations and validation.
"""
from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.job import Job
from app.schemas.job import JobCreate, JobUpdate
from app.queue.tasks import start_scraping_job


async def create_job(db: AsyncSession, job_data: JobCreate, user_id: int) -> Job:
    """Create a new scraping job.
    
    Args:
        db: Database session
        job_data: Job creation data
        user_id: ID of the owning user
        
    Returns:
        Created job
    """
    job = Job(
        user_id=user_id,
        url=job_data.url,
        scrape_type=job_data.scrape_type.value,
        credentials=job_data.credentials.model_dump() if job_data.credentials else None,
        config=job_data.config.model_dump() if job_data.config else None,
        status="pending",
    )
    db.add(job)
    await db.commit()
    await db.refresh(job)
    
    # Trigger async scraping task
    start_scraping_job.delay(job.id)
    
    return job


async def get_job_by_id(
    db: AsyncSession, job_id: int, user_id: int
) -> Optional[Job]:
    """Get a job by ID for a specific user.
    
    Args:
        db: Database session
        job_id: Job ID
        user_id: User ID for ownership check
        
    Returns:
        Job if found and owned by user, None otherwise
    """
    result = await db.execute(
        select(Job).where(Job.id == job_id, Job.user_id == user_id)
    )
    return result.scalar_one_or_none()


async def get_jobs_by_user(
    db: AsyncSession, user_id: int, skip: int = 0, limit: int = 100
) -> List[Job]:
    """Get all jobs for a user.
    
    Args:
        db: Database session
        user_id: User ID
        skip: Number of records to skip
        limit: Maximum number of records to return
        
    Returns:
        List of jobs
    """
    result = await db.execute(
        select(Job)
        .where(Job.user_id == user_id)
        .offset(skip)
        .limit(limit)
        .order_by(Job.created_at.desc())
    )
    return list(result.scalars().all())


async def update_job(
    db: AsyncSession, job_id: int, job_data: JobUpdate, user_id: int
) -> Optional[Job]:
    """Update an existing job.
    
    Args:
        db: Database session
        job_id: Job ID
        job_data: Job update data
        user_id: User ID for ownership check
        
    Returns:
        Updated job if found and owned by user, None otherwise
    """
    job = await get_job_by_id(db, job_id, user_id)
    if not job:
        return None
    
    update_data = job_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        if value is not None:
            setattr(job, field, value)
    
    await db.commit()
    await db.refresh(job)
    return job


async def cancel_job(
    db: AsyncSession, job_id: int, user_id: int
) -> Optional[Job]:
    """Cancel a running job.
    
    Args:
        db: Database session
        job_id: Job ID
        user_id: User ID for ownership check
        
    Returns:
        Cancelled job if found and owned by user, None otherwise
    """
    job = await get_job_by_id(db, job_id, user_id)
    if not job:
        return None
    
    job.status = "cancelled"
    await db.commit()
    await db.refresh(job)
    return job
