"""
Task scheduler for Personal AI Assistant.

Provides APScheduler integration for scheduled execution of vault operations
including dashboard refresh, approval reminders, and watcher health checks.
"""

import atexit
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Optional

from apscheduler.events import EVENT_JOB_ERROR, EVENT_JOB_EXECUTED
from apscheduler.executors.pool import ThreadPoolExecutor
from apscheduler.jobstores.sqlalchemy import SQLAlchemyJobStore
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger

from ..utils.config import get_vault_path
from ..utils.logging_config import get_logger
from ..utils.vault import log_audit_event, update_dashboard
from ..workflows.approval import check_and_mark_expired, get_pending_approvals

logger = get_logger("scheduler")

# Scheduler singleton
_scheduler: Optional[BackgroundScheduler] = None


def get_scheduler_db_path() -> Path:
    """Get the path to the scheduler database."""
    vault_path = get_vault_path()
    scheduler_dir = vault_path / ".scheduler"
    scheduler_dir.mkdir(exist_ok=True)
    return scheduler_dir / "jobs.db"


def get_scheduler() -> BackgroundScheduler:
    """
    Get or create the scheduler singleton.

    Returns:
        The BackgroundScheduler instance.
    """
    global _scheduler

    if _scheduler is not None:
        return _scheduler

    db_path = get_scheduler_db_path()

    jobstores = {
        "default": SQLAlchemyJobStore(url=f"sqlite:///{db_path}"),
    }

    executors = {
        "default": ThreadPoolExecutor(10),
    }

    job_defaults = {
        "coalesce": True,
        "max_instances": 1,
        "misfire_grace_time": 300,  # 5 minutes
    }

    _scheduler = BackgroundScheduler(
        jobstores=jobstores,
        executors=executors,
        job_defaults=job_defaults,
    )

    # Add event listeners
    _scheduler.add_listener(_job_executed_listener, EVENT_JOB_EXECUTED)
    _scheduler.add_listener(_job_error_listener, EVENT_JOB_ERROR)

    # Shutdown on exit
    atexit.register(shutdown_scheduler)

    logger.info(f"Scheduler initialized with database: {db_path}")
    return _scheduler


def _job_executed_listener(event):
    """Log successful job execution."""
    logger.debug(f"Job executed: {event.job_id}")


def _job_error_listener(event):
    """Log job execution error."""
    logger.error(f"Job error: {event.job_id} - {event.exception}")
    log_audit_event(
        event_type="scheduler_job_error",
        target_id=event.job_id,
        action="job_execution",
        actor="scheduler",
        details={"error": str(event.exception)},
    )


def start_scheduler() -> BackgroundScheduler:
    """
    Start the scheduler.

    Returns:
        The running scheduler instance.
    """
    scheduler = get_scheduler()

    if not scheduler.running:
        scheduler.start()
        logger.info("Scheduler started")

    return scheduler


def shutdown_scheduler() -> None:
    """Shutdown the scheduler gracefully."""
    global _scheduler

    if _scheduler is not None and _scheduler.running:
        _scheduler.shutdown(wait=True)
        logger.info("Scheduler shutdown")
        _scheduler = None


# ============================================================================
# Default Scheduled Jobs
# ============================================================================


def job_refresh_dashboard(vault_path: Optional[Path] = None) -> None:
    """
    Scheduled job to refresh the dashboard.

    Args:
        vault_path: Path to vault.
    """
    if vault_path is None:
        vault_path = get_vault_path()

    try:
        update_dashboard(vault_path)
        logger.debug("Dashboard refreshed by scheduler")
    except Exception as e:
        logger.error(f"Dashboard refresh failed: {e}")


def job_check_expired_approvals(vault_path: Optional[Path] = None) -> None:
    """
    Scheduled job to check and mark expired approvals.

    Args:
        vault_path: Path to vault.
    """
    if vault_path is None:
        vault_path = get_vault_path()

    try:
        expired = check_and_mark_expired(vault_path)
        if expired:
            logger.info(f"Marked {len(expired)} approvals as expired")
    except Exception as e:
        logger.error(f"Expired approval check failed: {e}")


def job_approval_reminder(vault_path: Optional[Path] = None) -> None:
    """
    Scheduled job to log reminder about pending approvals.

    Args:
        vault_path: Path to vault.
    """
    if vault_path is None:
        vault_path = get_vault_path()

    try:
        pending = get_pending_approvals(vault_path)
        pending_count = len([p for p in pending if p.get("status") == "pending"])

        if pending_count > 0:
            logger.info(f"Reminder: {pending_count} pending approval(s) require attention")

            # Log to audit
            log_audit_event(
                event_type="approval_reminder",
                target_id="system",
                action="daily_reminder",
                actor="scheduler",
                details={"pending_count": pending_count},
                vault_path=vault_path,
            )

    except Exception as e:
        logger.error(f"Approval reminder failed: {e}")


def job_watcher_health_check(vault_path: Optional[Path] = None) -> None:
    """
    Scheduled job to check watcher health.

    Args:
        vault_path: Path to vault.
    """
    if vault_path is None:
        vault_path = get_vault_path()

    try:
        import yaml

        watcher_state_dir = vault_path / "Logs" / "watcher-state"
        if not watcher_state_dir.exists():
            return

        now = datetime.now()
        stale_threshold = 3600  # 1 hour

        for checkpoint_file in watcher_state_dir.glob("*.yaml"):
            with open(checkpoint_file) as f:
                checkpoint = yaml.safe_load(f) or {}

            last_poll = checkpoint.get("last_poll")
            if last_poll:
                last_poll_dt = datetime.fromisoformat(last_poll)
                age = (now - last_poll_dt).total_seconds()

                if age > stale_threshold:
                    watcher_name = checkpoint_file.stem
                    logger.warning(
                        f"Watcher '{watcher_name}' is stale (last poll: {int(age/60)} minutes ago)"
                    )

    except Exception as e:
        logger.error(f"Watcher health check failed: {e}")


# ============================================================================
# Job Management
# ============================================================================


def setup_default_jobs(vault_path: Optional[Path] = None) -> None:
    """
    Set up the default scheduled jobs.

    Args:
        vault_path: Path to vault.
    """
    if vault_path is None:
        vault_path = get_vault_path()

    scheduler = get_scheduler()

    # Dashboard refresh - every hour
    scheduler.add_job(
        job_refresh_dashboard,
        IntervalTrigger(hours=1),
        id="dashboard_refresh",
        replace_existing=True,
        kwargs={"vault_path": vault_path},
    )
    logger.info("Scheduled job: dashboard_refresh (hourly)")

    # Expired approval check - every 15 minutes
    scheduler.add_job(
        job_check_expired_approvals,
        IntervalTrigger(minutes=15),
        id="check_expired_approvals",
        replace_existing=True,
        kwargs={"vault_path": vault_path},
    )
    logger.info("Scheduled job: check_expired_approvals (every 15 min)")

    # Approval reminder - daily at 9 AM
    scheduler.add_job(
        job_approval_reminder,
        CronTrigger(hour=9, minute=0),
        id="approval_reminder",
        replace_existing=True,
        kwargs={"vault_path": vault_path},
    )
    logger.info("Scheduled job: approval_reminder (daily at 9 AM)")

    # Watcher health check - every 30 minutes
    scheduler.add_job(
        job_watcher_health_check,
        IntervalTrigger(minutes=30),
        id="watcher_health_check",
        replace_existing=True,
        kwargs={"vault_path": vault_path},
    )
    logger.info("Scheduled job: watcher_health_check (every 30 min)")


def add_job(
    job_id: str,
    func: Callable,
    trigger: str,
    **trigger_args,
) -> None:
    """
    Add a custom job to the scheduler.

    Args:
        job_id: Unique identifier for the job.
        func: Function to execute.
        trigger: Trigger type ('interval', 'cron', 'date').
        **trigger_args: Arguments for the trigger.
    """
    scheduler = get_scheduler()

    if trigger == "interval":
        trigger_obj = IntervalTrigger(**trigger_args)
    elif trigger == "cron":
        trigger_obj = CronTrigger(**trigger_args)
    else:
        raise ValueError(f"Unknown trigger type: {trigger}")

    scheduler.add_job(
        func,
        trigger_obj,
        id=job_id,
        replace_existing=True,
    )
    logger.info(f"Added job: {job_id}")


def remove_job(job_id: str) -> bool:
    """
    Remove a job from the scheduler.

    Args:
        job_id: Job identifier.

    Returns:
        True if removed, False if not found.
    """
    scheduler = get_scheduler()

    try:
        scheduler.remove_job(job_id)
        logger.info(f"Removed job: {job_id}")
        return True
    except Exception:
        logger.warning(f"Job not found: {job_id}")
        return False


def list_jobs() -> list[dict[str, Any]]:
    """
    List all scheduled jobs.

    Returns:
        List of job information dictionaries.
    """
    scheduler = get_scheduler()
    jobs = []

    for job in scheduler.get_jobs():
        next_run = job.next_run_time
        jobs.append({
            "id": job.id,
            "name": job.name or job.id,
            "next_run": next_run.isoformat() if next_run else None,
            "trigger": str(job.trigger),
        })

    return jobs


def get_scheduler_status() -> dict[str, Any]:
    """
    Get scheduler status.

    Returns:
        Status dictionary.
    """
    scheduler = get_scheduler()
    jobs = list_jobs()

    return {
        "running": scheduler.running,
        "job_count": len(jobs),
        "jobs": jobs,
        "db_path": str(get_scheduler_db_path()),
    }


def run_job_now(job_id: str) -> bool:
    """
    Trigger a job to run immediately.

    Args:
        job_id: Job identifier.

    Returns:
        True if triggered, False if not found.
    """
    scheduler = get_scheduler()

    job = scheduler.get_job(job_id)
    if job:
        job.modify(next_run_time=datetime.now())
        logger.info(f"Triggered job: {job_id}")
        return True
    else:
        logger.warning(f"Job not found: {job_id}")
        return False
