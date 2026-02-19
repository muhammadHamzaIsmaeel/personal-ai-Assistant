"""Scheduler module for Personal AI Assistant.

Provides APScheduler integration for scheduled
execution of vault operations.

Exports:
- get_scheduler: Get the scheduler singleton
- start_scheduler: Start the scheduler
- shutdown_scheduler: Stop the scheduler
- setup_default_jobs: Set up default scheduled jobs
- add_job: Add a custom job
- remove_job: Remove a job
- list_jobs: List all jobs
- get_scheduler_status: Get scheduler status
"""

from .tasks import (
    add_job,
    get_scheduler,
    get_scheduler_status,
    list_jobs,
    remove_job,
    run_job_now,
    setup_default_jobs,
    shutdown_scheduler,
    start_scheduler,
)

__all__ = [
    "get_scheduler",
    "start_scheduler",
    "shutdown_scheduler",
    "setup_default_jobs",
    "add_job",
    "remove_job",
    "list_jobs",
    "get_scheduler_status",
    "run_job_now",
]
