"""Async job processing package using Celery with Redis broker.

Provides task definitions and configuration for background processing
of scraping jobs, exports, and analysis operations.

Exports:
    celery_app: Configured Celery application instance
    run_scraping_job: Task for executing scraping pipelines
    run_export: Task for generating export files
    run_analysis: Task for AI analysis on results
"""
from app.queue.celery_app import celery_app
from app.queue.tasks import basic_async_task, generate_export, ping, run_analysis, run_export, run_scraping_job
from app.queue.callbacks import (
    on_task_success,
    on_task_failure,
    on_task_retry,
    on_task_revoked,
    on_task_started,
)

__all__ = [
    "celery_app",
    "ping",
    "basic_async_task",
    "run_scraping_job",
    "run_export",
    "generate_export",
    "run_analysis",
    "on_task_success",
    "on_task_failure",
    "on_task_retry",
    "on_task_revoked",
    "on_task_started",
]
