"""
CLI entry point for Personal AI Assistant.

Provides commands for:
- init-vault: Initialize vault folder structure
- watch: Start the file system watcher
- dashboard: Refresh dashboard with current state
- approve: Approve a pending approval request
- reject: Reject a pending approval request
- approvals: List and show approval requests
- gmail: Gmail watcher commands (auth, watch, test, status)
- mcp-server: Start MCP server for Claude integration
"""

import argparse
import sys
from pathlib import Path

from ..utils import get_vault_path, setup_logging
from ..utils.vault import ensure_vault_structure, ensure_silver_tier_structure, update_dashboard


def cmd_init_vault(args: argparse.Namespace) -> int:
    """Initialize vault folder structure."""
    logger = setup_logging("cli")

    vault_path = Path(args.vault_path) if args.vault_path else get_vault_path()
    logger.info(f"Initializing vault at: {vault_path}")

    try:
        ensure_vault_structure(vault_path)
        logger.info("Vault structure initialized successfully")

        # Update dashboard
        update_dashboard(vault_path)
        logger.info("Dashboard updated")

        print(f"✓ Vault initialized at: {vault_path}")
        print("  Folders created: Inbox, Needs_Action, Done, Skills, Logs")
        print("  Files created: Dashboard.md, Company_Handbook.md")
        return 0

    except Exception as e:
        logger.error(f"Failed to initialize vault: {e}")
        print(f"✗ Error: {e}", file=sys.stderr)
        return 1


def cmd_watch(args: argparse.Namespace) -> int:
    """Start watchers."""
    logger = setup_logging("cli")

    vault_path = Path(args.vault_path) if args.vault_path else get_vault_path()
    watchers_arg = getattr(args, "watchers", "file")
    with_scheduler = getattr(args, "scheduler", False)

    # Parse watcher list
    watcher_list = [w.strip() for w in watchers_arg.split(",")]

    logger.info(f"Starting watchers: {watcher_list}")

    try:
        # Single watcher - use simple mode
        if len(watcher_list) == 1 and watcher_list[0] == "file":
            from ..watchers.file_watcher import FileWatcher

            watcher = FileWatcher(vault_path)
            print(f"✓ File watcher started, monitoring: {vault_path / 'Inbox'}")
            print("  Press Ctrl+C to stop")

            # Optionally start scheduler
            if with_scheduler:
                from ..scheduler import setup_default_jobs, start_scheduler
                start_scheduler()
                setup_default_jobs(vault_path)
                print("  Scheduler: Running")

            watcher.start()
            return 0

        # Multiple watchers - use manager
        from ..watchers.manager import WatcherManager

        manager = WatcherManager(vault_path=vault_path)

        for watcher_name in watcher_list:
            try:
                manager.add_watcher(watcher_name)
            except ValueError as e:
                print(f"✗ {e}", file=sys.stderr)
                return 1

        print(f"✓ Starting {len(watcher_list)} watcher(s): {', '.join(watcher_list)}")
        print(f"  Vault: {vault_path}")

        # Optionally start scheduler
        if with_scheduler:
            from ..scheduler import setup_default_jobs, start_scheduler
            start_scheduler()
            setup_default_jobs(vault_path)
            print("  Scheduler: Running")

        print("  Press Ctrl+C to stop")
        print()

        manager.run()
        return 0

    except KeyboardInterrupt:
        logger.info("Watcher stopped by user")
        print("\n✓ Watcher(s) stopped")
        return 0

    except Exception as e:
        logger.error(f"Watcher error: {e}")
        print(f"✗ Error: {e}", file=sys.stderr)
        return 1


def cmd_dashboard(args: argparse.Namespace) -> int:
    """Refresh dashboard with current state."""
    logger = setup_logging("cli")

    vault_path = Path(args.vault_path) if args.vault_path else get_vault_path()

    try:
        update_dashboard(vault_path)
        print(f"✓ Dashboard updated: {vault_path / 'Dashboard.md'}")
        return 0

    except Exception as e:
        logger.error(f"Failed to update dashboard: {e}")
        print(f"✗ Error: {e}", file=sys.stderr)
        return 1


# ============================================================================
# Silver Tier: Approval Workflow Commands
# ============================================================================


def cmd_approve(args: argparse.Namespace) -> int:
    """Approve a pending approval request."""
    logger = setup_logging("cli")

    vault_path = Path(args.vault_path) if args.vault_path else get_vault_path()
    approval_id = args.approval_id

    try:
        from ..workflows.approval import approve_task, get_approval_by_id

        # Verify approval exists
        approval = get_approval_by_id(approval_id, vault_path)
        if not approval:
            print(f"✗ Approval not found: {approval_id}", file=sys.stderr)
            return 1

        if approval.get("status") != "pending":
            print(f"✗ Approval is not pending (status: {approval.get('status')})", file=sys.stderr)
            return 1

        # Show approval details
        print(f"Approving: {approval_id}")
        print(f"  Action: {approval.get('action')}")
        print(f"  Risk Level: {approval.get('risk_level')}")

        # Approve
        result_path = approve_task(approval_id, approved_by="user", vault_path=vault_path)

        if result_path:
            print(f"✓ Approved: {approval_id}")
            print(f"  Moved to: {result_path.parent.name}/")
            return 0
        else:
            print(f"✗ Failed to approve: {approval_id}", file=sys.stderr)
            return 1

    except Exception as e:
        logger.error(f"Approve error: {e}")
        print(f"✗ Error: {e}", file=sys.stderr)
        return 1


def cmd_reject(args: argparse.Namespace) -> int:
    """Reject a pending approval request."""
    logger = setup_logging("cli")

    vault_path = Path(args.vault_path) if args.vault_path else get_vault_path()
    approval_id = args.approval_id
    reason = args.reason

    if not reason:
        print("✗ Rejection reason is required (--reason)", file=sys.stderr)
        return 1

    try:
        from ..workflows.approval import get_approval_by_id, reject_task

        # Verify approval exists
        approval = get_approval_by_id(approval_id, vault_path)
        if not approval:
            print(f"✗ Approval not found: {approval_id}", file=sys.stderr)
            return 1

        if approval.get("status") != "pending":
            print(f"✗ Approval is not pending (status: {approval.get('status')})", file=sys.stderr)
            return 1

        # Show approval details
        print(f"Rejecting: {approval_id}")
        print(f"  Action: {approval.get('action')}")
        print(f"  Reason: {reason}")

        # Reject
        result_path = reject_task(approval_id, reason=reason, rejected_by="user", vault_path=vault_path)

        if result_path:
            print(f"✓ Rejected: {approval_id}")
            print(f"  Moved to: {result_path.parent.name}/")
            return 0
        else:
            print(f"✗ Failed to reject: {approval_id}", file=sys.stderr)
            return 1

    except Exception as e:
        logger.error(f"Reject error: {e}")
        print(f"✗ Error: {e}", file=sys.stderr)
        return 1


def cmd_approvals_list(args: argparse.Namespace) -> int:
    """List pending approval requests."""
    logger = setup_logging("cli")

    vault_path = Path(args.vault_path) if args.vault_path else get_vault_path()

    try:
        from ..workflows.approval import get_approval_summary

        summary = get_approval_summary(vault_path)

        print(f"Pending Approvals ({summary['pending']}):")
        print()

        if not summary["approvals"]:
            print("  No pending approvals.")
            return 0

        # Print header
        print(f"{'ID':<35} | {'Action':<15} | {'Expires':<12} | {'Risk':<6}")
        print("-" * 75)

        for approval in summary["approvals"]:
            if approval.get("status") != "pending":
                continue

            aid = approval.get("id", "?")[:35]
            action = approval.get("action", "?")[:15]
            expires = approval.get("expires_at", "")[:10]
            risk = approval.get("risk_level", "medium")[:6]

            print(f"{aid:<35} | {action:<15} | {expires:<12} | {risk:<6}")

        print()
        print(f"Total: {summary['pending']} pending, {summary['expired']} expired")

        return 0

    except Exception as e:
        logger.error(f"Approvals list error: {e}")
        print(f"✗ Error: {e}", file=sys.stderr)
        return 1


def cmd_approvals_show(args: argparse.Namespace) -> int:
    """Show details of a specific approval request."""
    logger = setup_logging("cli")

    vault_path = Path(args.vault_path) if args.vault_path else get_vault_path()
    approval_id = args.approval_id

    try:
        from ..workflows.approval import get_approval_by_id

        approval = get_approval_by_id(approval_id, vault_path)

        if not approval:
            print(f"✗ Approval not found: {approval_id}", file=sys.stderr)
            return 1

        print(f"Approval: {approval.get('id')}")
        print(f"  Status: {approval.get('status')}")
        print(f"  Action: {approval.get('action')}")
        print(f"  Risk Level: {approval.get('risk_level')}")
        print(f"  Created: {approval.get('created_at')}")
        print(f"  Expires: {approval.get('expires_at')}")

        if approval.get("task_id"):
            print(f"  Task ID: {approval.get('task_id')}")

        if approval.get("approved_at"):
            print(f"  Approved At: {approval.get('approved_at')}")
            print(f"  Approved By: {approval.get('approved_by')}")

        if approval.get("rejected_at"):
            print(f"  Rejected At: {approval.get('rejected_at')}")
            print(f"  Reason: {approval.get('rejection_reason')}")

        print()
        print("Content:")
        print("-" * 40)
        print(approval.get("body", "")[:500])

        return 0

    except Exception as e:
        logger.error(f"Approvals show error: {e}")
        print(f"✗ Error: {e}", file=sys.stderr)
        return 1


def cmd_init_silver(args: argparse.Namespace) -> int:
    """Initialize Silver Tier vault structure."""
    logger = setup_logging("cli")

    vault_path = Path(args.vault_path) if args.vault_path else get_vault_path()
    logger.info(f"Initializing Silver Tier at: {vault_path}")

    try:
        ensure_silver_tier_structure(vault_path)
        logger.info("Silver Tier structure initialized successfully")

        # Update dashboard
        update_dashboard(vault_path)
        logger.info("Dashboard updated")

        print(f"✓ Silver Tier initialized at: {vault_path}")
        print("  Additional folders: Pending_Approval, Plans, Inbox/media, Logs/audit, Logs/watcher-state")
        return 0

    except Exception as e:
        logger.error(f"Failed to initialize Silver Tier: {e}")
        print(f"✗ Error: {e}", file=sys.stderr)
        return 1


# ============================================================================
# Gmail Watcher Commands (T030)
# ============================================================================


def cmd_gmail_auth(args: argparse.Namespace) -> int:
    """Authenticate with Gmail API."""
    logger = setup_logging("cli")

    try:
        from ..integrations.gmail_client import GmailClient

        client = GmailClient()
        force = getattr(args, "force", False)

        print("Starting Gmail OAuth2 authentication...")
        if client.authenticate(force_reauth=force):
            email = client.get_email_address()
            print(f"✓ Gmail authenticated successfully as: {email}")
            return 0
        else:
            print("✗ Gmail authentication failed", file=sys.stderr)
            return 1

    except Exception as e:
        logger.error(f"Gmail auth error: {e}")
        print(f"✗ Error: {e}", file=sys.stderr)
        return 1


def cmd_gmail_watch(args: argparse.Namespace) -> int:
    """Start Gmail watcher."""
    logger = setup_logging("cli")

    vault_path = Path(args.vault_path) if args.vault_path else get_vault_path()

    try:
        from ..watchers.gmail_watcher import GmailWatcher

        watcher = GmailWatcher(vault_path=vault_path)

        print(f"✓ Starting Gmail watcher")
        print(f"  Vault: {vault_path}")
        print(f"  Poll interval: {watcher.poll_interval}s")
        print(f"  Filters: {len(watcher.filters)} configured")
        print("  Press Ctrl+C to stop")
        print()

        watcher.start()
        return 0

    except KeyboardInterrupt:
        print("\n✓ Gmail watcher stopped")
        return 0

    except Exception as e:
        logger.error(f"Gmail watch error: {e}")
        print(f"✗ Error: {e}", file=sys.stderr)
        return 1


def cmd_gmail_test(args: argparse.Namespace) -> int:
    """Test Gmail connection."""
    logger = setup_logging("cli")

    try:
        from ..integrations.gmail_client import GmailClient

        client = GmailClient()

        print("Testing Gmail API connection...")
        if not client.authenticate():
            print("✗ Authentication failed", file=sys.stderr)
            return 1

        if client.test_connection():
            email = client.get_email_address()
            history_id = client.get_history_id()

            print(f"✓ Connection successful")
            print(f"  Email: {email}")
            print(f"  History ID: {history_id}")

            # Fetch recent emails as test
            if getattr(args, "fetch", False):
                print("\nFetching recent emails...")
                emails = client.fetch_emails(max_results=5)
                for email_data in emails:
                    print(f"  - {email_data['subject'][:50]} (from: {email_data['sender']})")

            return 0
        else:
            print("✗ Connection test failed", file=sys.stderr)
            return 1

    except Exception as e:
        logger.error(f"Gmail test error: {e}")
        print(f"✗ Error: {e}", file=sys.stderr)
        return 1


def cmd_gmail_status(args: argparse.Namespace) -> int:
    """Show Gmail watcher status."""
    logger = setup_logging("cli")

    vault_path = Path(args.vault_path) if args.vault_path else get_vault_path()

    try:
        import yaml

        checkpoint_path = vault_path / "Logs" / "watcher-state" / "gmail.yaml"

        if not checkpoint_path.exists():
            print("Gmail watcher has not been run yet.")
            return 0

        with open(checkpoint_path) as f:
            checkpoint = yaml.safe_load(f)

        print("Gmail Watcher Status:")
        print(f"  Status: {checkpoint.get('status', 'unknown')}")
        print(f"  Last Poll: {checkpoint.get('last_poll', 'never')}")
        print(f"  History ID: {checkpoint.get('history_id', 'N/A')}")
        print(f"  Processed Count: {checkpoint.get('processed_count', 0)}")

        return 0

    except Exception as e:
        logger.error(f"Gmail status error: {e}")
        print(f"✗ Error: {e}", file=sys.stderr)
        return 1


# ============================================================================
# WhatsApp Watcher Commands (T066)
# ============================================================================


def cmd_whatsapp_auth(args: argparse.Namespace) -> int:
    """Start WhatsApp authentication (QR code display)."""
    logger = setup_logging("cli")

    vault_path = Path(args.vault_path) if args.vault_path else get_vault_path()

    try:
        from ..watchers.whatsapp_watcher import WhatsAppWatcher

        print("Starting WhatsApp authentication...")
        print("A QR code will be displayed. Scan it with your phone.")
        print("Press Ctrl+C to cancel.")
        print()

        watcher = WhatsAppWatcher(vault_path=vault_path)
        watcher.start()

        return 0

    except KeyboardInterrupt:
        print("\n✓ Authentication cancelled")
        return 0

    except Exception as e:
        logger.error(f"WhatsApp auth error: {e}")
        print(f"✗ Error: {e}", file=sys.stderr)
        return 1


def cmd_whatsapp_watch(args: argparse.Namespace) -> int:
    """Start WhatsApp watcher."""
    logger = setup_logging("cli")

    vault_path = Path(args.vault_path) if args.vault_path else get_vault_path()

    try:
        from ..watchers.whatsapp_watcher import WhatsAppWatcher

        watcher = WhatsAppWatcher(vault_path=vault_path)

        print(f"✓ Starting WhatsApp watcher")
        print(f"  Vault: {vault_path}")
        print(f"  Monitored chats: {watcher.monitored_chats or 'all'}")
        print("  Press Ctrl+C to stop")
        print()

        watcher.start()
        return 0

    except KeyboardInterrupt:
        print("\n✓ WhatsApp watcher stopped")
        return 0

    except Exception as e:
        logger.error(f"WhatsApp watch error: {e}")
        print(f"✗ Error: {e}", file=sys.stderr)
        return 1


def cmd_whatsapp_status(args: argparse.Namespace) -> int:
    """Show WhatsApp watcher status."""
    logger = setup_logging("cli")

    vault_path = Path(args.vault_path) if args.vault_path else get_vault_path()

    try:
        import yaml

        checkpoint_path = vault_path / "Logs" / "watcher-state" / "whatsapp.yaml"

        if not checkpoint_path.exists():
            print("WhatsApp watcher has not been run yet.")
            return 0

        with open(checkpoint_path) as f:
            checkpoint = yaml.safe_load(f)

        print("WhatsApp Watcher Status:")
        print(f"  Status: {checkpoint.get('status', 'unknown')}")
        print(f"  Last Poll: {checkpoint.get('last_poll', 'never')}")
        print(f"  Processed Count: {checkpoint.get('processed_count', 0)}")
        print(f"  Monitored Chats: {checkpoint.get('monitored_chats', [])}")

        return 0

    except Exception as e:
        logger.error(f"WhatsApp status error: {e}")
        print(f"✗ Error: {e}", file=sys.stderr)
        return 1


# ============================================================================
# Scheduler Commands (T083)
# ============================================================================


def cmd_scheduler_start(args: argparse.Namespace) -> int:
    """Start the scheduler with default jobs."""
    logger = setup_logging("cli")

    vault_path = Path(args.vault_path) if args.vault_path else get_vault_path()

    try:
        from ..scheduler import setup_default_jobs, start_scheduler, get_scheduler_status

        print("Starting scheduler...")

        scheduler = start_scheduler()
        setup_default_jobs(vault_path)

        status = get_scheduler_status()
        print(f"✓ Scheduler started")
        print(f"  Jobs: {status['job_count']}")
        print(f"  Database: {status['db_path']}")
        print()

        for job in status["jobs"]:
            print(f"  - {job['id']}: next run at {job['next_run'] or 'not scheduled'}")

        print()
        print("Press Ctrl+C to stop")

        # Keep running
        import time
        while True:
            time.sleep(1)

    except KeyboardInterrupt:
        from ..scheduler import shutdown_scheduler
        shutdown_scheduler()
        print("\n✓ Scheduler stopped")
        return 0

    except Exception as e:
        logger.error(f"Scheduler start error: {e}")
        print(f"✗ Error: {e}", file=sys.stderr)
        return 1


def cmd_scheduler_list(args: argparse.Namespace) -> int:
    """List scheduled jobs."""
    logger = setup_logging("cli")

    try:
        from ..scheduler import get_scheduler, list_jobs

        # Initialize scheduler to read jobs from DB
        get_scheduler()
        jobs = list_jobs()

        print(f"Scheduled Jobs ({len(jobs)}):")
        print()

        if not jobs:
            print("  No jobs scheduled.")
            return 0

        print(f"{'ID':<25} | {'Next Run':<25} | {'Trigger':<30}")
        print("-" * 85)

        for job in jobs:
            job_id = job["id"][:25]
            next_run = (job["next_run"] or "not scheduled")[:25]
            trigger = str(job["trigger"])[:30]
            print(f"{job_id:<25} | {next_run:<25} | {trigger:<30}")

        return 0

    except Exception as e:
        logger.error(f"Scheduler list error: {e}")
        print(f"✗ Error: {e}", file=sys.stderr)
        return 1


def cmd_scheduler_run(args: argparse.Namespace) -> int:
    """Run a job immediately."""
    logger = setup_logging("cli")

    job_id = args.job_id

    try:
        from ..scheduler import get_scheduler, run_job_now, start_scheduler

        scheduler = start_scheduler()

        if run_job_now(job_id):
            print(f"✓ Job triggered: {job_id}")
            return 0
        else:
            print(f"✗ Job not found: {job_id}", file=sys.stderr)
            return 1

    except Exception as e:
        logger.error(f"Scheduler run error: {e}")
        print(f"✗ Error: {e}", file=sys.stderr)
        return 1


def cmd_scheduler_status(args: argparse.Namespace) -> int:
    """Show scheduler status."""
    logger = setup_logging("cli")

    try:
        from ..scheduler import get_scheduler, get_scheduler_status

        get_scheduler()
        status = get_scheduler_status()

        print("Scheduler Status:")
        print(f"  Running: {status['running']}")
        print(f"  Jobs: {status['job_count']}")
        print(f"  Database: {status['db_path']}")

        return 0

    except Exception as e:
        logger.error(f"Scheduler status error: {e}")
        print(f"✗ Error: {e}", file=sys.stderr)
        return 1


# ============================================================================
# LinkedIn Commands (T078)
# ============================================================================


def cmd_linkedin_auth(args: argparse.Namespace) -> int:
    """Authenticate with LinkedIn."""
    logger = setup_logging("cli")

    vault_path = Path(args.vault_path) if args.vault_path else get_vault_path()

    try:
        from ..integrations.linkedin_client import LinkedInClient

        username = input("LinkedIn Email: ")
        import getpass
        password = getpass.getpass("LinkedIn Password: ")

        print("Authenticating with LinkedIn...")
        client = LinkedInClient(vault_path=vault_path)

        if client.authenticate(username, password):
            print("✓ LinkedIn authentication successful")
            print("  Credentials stored securely in keyring")
            return 0
        else:
            print("✗ LinkedIn authentication failed", file=sys.stderr)
            return 1

    except Exception as e:
        logger.error(f"LinkedIn auth error: {e}")
        print(f"✗ Error: {e}", file=sys.stderr)
        return 1


def cmd_linkedin_test(args: argparse.Namespace) -> int:
    """Test LinkedIn connection."""
    logger = setup_logging("cli")

    vault_path = Path(args.vault_path) if args.vault_path else get_vault_path()

    try:
        from ..integrations.linkedin_client import LinkedInClient

        client = LinkedInClient(vault_path=vault_path)

        print("Testing LinkedIn connection...")

        # Try cookie auth
        if not client.authenticate_with_cookies():
            print("✗ Not authenticated. Run: pai linkedin auth", file=sys.stderr)
            return 1

        if client.test_connection():
            can_post, wait_time = client.can_post()
            profile = client.get_profile()

            print("✓ LinkedIn connection successful")
            if profile:
                print(f"  Name: {profile.get('firstName', '')} {profile.get('lastName', '')}")
            print(f"  Can Post: {'Yes' if can_post else f'No (wait {wait_time}s)'}")
            return 0
        else:
            print("✗ LinkedIn connection test failed", file=sys.stderr)
            return 1

    except Exception as e:
        logger.error(f"LinkedIn test error: {e}")
        print(f"✗ Error: {e}", file=sys.stderr)
        return 1


def cmd_linkedin_status(args: argparse.Namespace) -> int:
    """Show LinkedIn status."""
    logger = setup_logging("cli")

    vault_path = Path(args.vault_path) if args.vault_path else get_vault_path()

    try:
        from ..integrations.linkedin_client import LinkedInClient

        client = LinkedInClient(vault_path=vault_path)

        print("LinkedIn Status:")

        # Check if authenticated
        if client.authenticate_with_cookies():
            print("  Authenticated: Yes")
            can_post, wait_time = client.can_post()
            print(f"  Can Post: {'Yes' if can_post else f'No (wait {wait_time}s)'}")
            print(f"  Rate Limit: {client.rate_limit_seconds}s between posts")
        else:
            print("  Authenticated: No")
            print("  Run: pai linkedin auth")

        return 0

    except Exception as e:
        logger.error(f"LinkedIn status error: {e}")
        print(f"✗ Error: {e}", file=sys.stderr)
        return 1


def cmd_linkedin_draft(args: argparse.Namespace) -> int:
    """Create a LinkedIn post draft for approval."""
    logger = setup_logging("cli")

    vault_path = Path(args.vault_path) if args.vault_path else get_vault_path()
    content = args.content

    try:
        from ..workflows.approval import create_approval_request
        from ..utils.vault import parse_task_file

        if not content:
            # Read from stdin or prompt
            print("Enter post content (end with Ctrl+D on empty line):")
            lines = []
            try:
                import sys as sys_module
                for line in sys_module.stdin:
                    lines.append(line.rstrip())
            except EOFError:
                pass
            content = "\n".join(lines)

        if not content.strip():
            print("✗ No content provided")
            return 1

        # Create approval request for the post
        post_body = f"""## Post Content

{content.strip()}

---

**Character Count**: {len(content)}
**Estimated Read Time**: {len(content.split()) // 200 + 1} min
"""

        approval_path = create_approval_request(
            action="post_linkedin",
            payload=post_body,
            risk_level="high",
            timeout_hours=168,  # 1 week
            task_id=None,
            vault_path=vault_path,
        )

        if approval_path:
            # Read the created file to get metadata
            task_data = parse_task_file(approval_path)
            metadata = task_data.get("metadata", {})

            print(f"✓ LinkedIn post draft created")
            print(f"  Approval ID: {metadata.get('id', approval_path.stem)}")
            print(f"  Status: Pending approval")
            print(f"  Expires: {metadata.get('expires_at', 'N/A')}")
            print()
            print(f"To approve: pai approve {metadata.get('id', approval_path.stem)}")
            print(f"To reject:  pai reject {metadata.get('id', approval_path.stem)} --reason 'your reason'")
        else:
            print("✓ Action auto-approved (no approval needed)")

        return 0

    except Exception as e:
        logger.error(f"LinkedIn draft error: {e}")
        print(f"✗ Error: {e}")
        return 1


def cmd_linkedin_revoke(args: argparse.Namespace) -> int:
    """Revoke LinkedIn credentials."""
    logger = setup_logging("cli")

    vault_path = Path(args.vault_path) if args.vault_path else get_vault_path()

    try:
        from ..integrations.linkedin_client import LinkedInClient

        client = LinkedInClient(vault_path=vault_path)

        if client.revoke_credentials():
            print("✓ LinkedIn credentials revoked")
            return 0
        else:
            print("✗ Failed to revoke credentials", file=sys.stderr)
            return 1

    except Exception as e:
        logger.error(f"LinkedIn revoke error: {e}")
        print(f"✗ Error: {e}", file=sys.stderr)
        return 1


# ============================================================================
# MCP Server Commands (T042)
# ============================================================================


def cmd_mcp_server(args: argparse.Namespace) -> int:
    """Start MCP server for Claude integration."""
    logger = setup_logging("cli")

    vault_path = Path(args.vault_path) if args.vault_path else get_vault_path()
    transport = getattr(args, "transport", "stdio")
    port = getattr(args, "port", 3000)

    try:
        from ..mcp.server import run_mcp_server

        print(f"Starting MCP server...")
        print(f"  Vault: {vault_path}")
        print(f"  Transport: {transport}")
        if transport == "sse":
            print(f"  Port: {port}")

        run_mcp_server(vault_path=vault_path, transport=transport, port=port)
        return 0

    except KeyboardInterrupt:
        print("\n✓ MCP server stopped")
        return 0

    except Exception as e:
        logger.error(f"MCP server error: {e}")
        print(f"✗ Error: {e}", file=sys.stderr)
        return 1


def main() -> int:
    """Main entry point."""
    parser = argparse.ArgumentParser(
        prog="pai",
        description="Personal AI Assistant - Silver Tier",
    )
    parser.add_argument(
        "--vault-path",
        "-v",
        help="Path to Obsidian vault (default: from .env or ./personal-ai-assistant-vault)",
    )

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # init-vault command
    init_parser = subparsers.add_parser(
        "init-vault",
        help="Initialize vault folder structure",
    )
    init_parser.set_defaults(func=cmd_init_vault)

    # watch command
    watch_parser = subparsers.add_parser(
        "watch",
        help="Start watchers (file, gmail, whatsapp)",
    )
    watch_parser.add_argument(
        "--watchers",
        "-w",
        default="file",
        help="Comma-separated list of watchers to run (file,gmail,whatsapp). Default: file",
    )
    watch_parser.add_argument(
        "--scheduler",
        "-s",
        action="store_true",
        help="Also start the task scheduler",
    )
    watch_parser.add_argument(
        "--verbose",
        "-V",
        action="store_true",
        help="Enable verbose logging",
    )
    watch_parser.set_defaults(func=cmd_watch)

    # dashboard command
    dash_parser = subparsers.add_parser(
        "dashboard",
        help="Refresh dashboard with current state",
    )
    dash_parser.add_argument(
        "--refresh",
        "-r",
        action="store_true",
        help="Force refresh",
    )
    dash_parser.set_defaults(func=cmd_dashboard)

    # ========================================================================
    # Silver Tier Commands
    # ========================================================================

    # init-silver command
    init_silver_parser = subparsers.add_parser(
        "init-silver",
        help="Initialize Silver Tier vault structure",
    )
    init_silver_parser.set_defaults(func=cmd_init_silver)

    # approve command
    approve_parser = subparsers.add_parser(
        "approve",
        help="Approve a pending approval request",
    )
    approve_parser.add_argument(
        "approval_id",
        help="ID of the approval to approve",
    )
    approve_parser.set_defaults(func=cmd_approve)

    # reject command
    reject_parser = subparsers.add_parser(
        "reject",
        help="Reject a pending approval request",
    )
    reject_parser.add_argument(
        "approval_id",
        help="ID of the approval to reject",
    )
    reject_parser.add_argument(
        "--reason",
        "-r",
        required=True,
        help="Reason for rejection (required)",
    )
    reject_parser.set_defaults(func=cmd_reject)

    # approvals command with subcommands
    approvals_parser = subparsers.add_parser(
        "approvals",
        help="List and manage approval requests",
    )
    approvals_subparsers = approvals_parser.add_subparsers(dest="approvals_command")

    # approvals list
    approvals_list_parser = approvals_subparsers.add_parser(
        "list",
        help="List pending approval requests",
    )
    approvals_list_parser.set_defaults(func=cmd_approvals_list)

    # approvals show
    approvals_show_parser = approvals_subparsers.add_parser(
        "show",
        help="Show details of an approval request",
    )
    approvals_show_parser.add_argument(
        "approval_id",
        help="ID of the approval to show",
    )
    approvals_show_parser.set_defaults(func=cmd_approvals_show)

    # Default for approvals command (list)
    approvals_parser.set_defaults(func=cmd_approvals_list)

    # ========================================================================
    # Gmail Watcher Commands
    # ========================================================================

    gmail_parser = subparsers.add_parser(
        "gmail",
        help="Gmail watcher commands",
    )
    gmail_subparsers = gmail_parser.add_subparsers(dest="gmail_command")

    # gmail auth
    gmail_auth_parser = gmail_subparsers.add_parser(
        "auth",
        help="Authenticate with Gmail API",
    )
    gmail_auth_parser.add_argument(
        "--force",
        "-f",
        action="store_true",
        help="Force re-authentication",
    )
    gmail_auth_parser.set_defaults(func=cmd_gmail_auth)

    # gmail watch
    gmail_watch_parser = gmail_subparsers.add_parser(
        "watch",
        help="Start Gmail watcher",
    )
    gmail_watch_parser.set_defaults(func=cmd_gmail_watch)

    # gmail test
    gmail_test_parser = gmail_subparsers.add_parser(
        "test",
        help="Test Gmail connection",
    )
    gmail_test_parser.add_argument(
        "--fetch",
        "-f",
        action="store_true",
        help="Fetch recent emails as test",
    )
    gmail_test_parser.set_defaults(func=cmd_gmail_test)

    # gmail status
    gmail_status_parser = gmail_subparsers.add_parser(
        "status",
        help="Show Gmail watcher status",
    )
    gmail_status_parser.set_defaults(func=cmd_gmail_status)

    # Default for gmail command
    gmail_parser.set_defaults(func=cmd_gmail_status)

    # ========================================================================
    # WhatsApp Watcher Commands
    # ========================================================================

    whatsapp_parser = subparsers.add_parser(
        "whatsapp",
        help="WhatsApp watcher commands",
    )
    whatsapp_subparsers = whatsapp_parser.add_subparsers(dest="whatsapp_command")

    # whatsapp auth
    whatsapp_auth_parser = whatsapp_subparsers.add_parser(
        "auth",
        help="Start WhatsApp authentication",
    )
    whatsapp_auth_parser.set_defaults(func=cmd_whatsapp_auth)

    # whatsapp watch
    whatsapp_watch_parser = whatsapp_subparsers.add_parser(
        "watch",
        help="Start WhatsApp watcher",
    )
    whatsapp_watch_parser.set_defaults(func=cmd_whatsapp_watch)

    # whatsapp status
    whatsapp_status_parser = whatsapp_subparsers.add_parser(
        "status",
        help="Show WhatsApp watcher status",
    )
    whatsapp_status_parser.set_defaults(func=cmd_whatsapp_status)

    # Default for whatsapp command
    whatsapp_parser.set_defaults(func=cmd_whatsapp_status)

    # ========================================================================
    # Scheduler Commands
    # ========================================================================

    scheduler_parser = subparsers.add_parser(
        "scheduler",
        help="Task scheduler commands",
    )
    scheduler_subparsers = scheduler_parser.add_subparsers(dest="scheduler_command")

    # scheduler start
    scheduler_start_parser = scheduler_subparsers.add_parser(
        "start",
        help="Start the scheduler with default jobs",
    )
    scheduler_start_parser.set_defaults(func=cmd_scheduler_start)

    # scheduler list
    scheduler_list_parser = scheduler_subparsers.add_parser(
        "list",
        help="List scheduled jobs",
    )
    scheduler_list_parser.set_defaults(func=cmd_scheduler_list)

    # scheduler run
    scheduler_run_parser = scheduler_subparsers.add_parser(
        "run",
        help="Run a job immediately",
    )
    scheduler_run_parser.add_argument(
        "job_id",
        help="ID of the job to run",
    )
    scheduler_run_parser.set_defaults(func=cmd_scheduler_run)

    # scheduler status
    scheduler_status_parser = scheduler_subparsers.add_parser(
        "status",
        help="Show scheduler status",
    )
    scheduler_status_parser.set_defaults(func=cmd_scheduler_status)

    # Default for scheduler command
    scheduler_parser.set_defaults(func=cmd_scheduler_status)

    # ========================================================================
    # LinkedIn Commands
    # ========================================================================

    linkedin_parser = subparsers.add_parser(
        "linkedin",
        help="LinkedIn posting commands",
    )
    linkedin_subparsers = linkedin_parser.add_subparsers(dest="linkedin_command")

    # linkedin auth
    linkedin_auth_parser = linkedin_subparsers.add_parser(
        "auth",
        help="Authenticate with LinkedIn",
    )
    linkedin_auth_parser.set_defaults(func=cmd_linkedin_auth)

    # linkedin test
    linkedin_test_parser = linkedin_subparsers.add_parser(
        "test",
        help="Test LinkedIn connection",
    )
    linkedin_test_parser.set_defaults(func=cmd_linkedin_test)

    # linkedin status
    linkedin_status_parser = linkedin_subparsers.add_parser(
        "status",
        help="Show LinkedIn status",
    )
    linkedin_status_parser.set_defaults(func=cmd_linkedin_status)

    # linkedin draft
    linkedin_draft_parser = linkedin_subparsers.add_parser(
        "draft",
        help="Create a LinkedIn post draft for approval",
    )
    linkedin_draft_parser.add_argument(
        "content",
        nargs="?",
        help="Post content (or read from stdin if not provided)",
    )
    linkedin_draft_parser.set_defaults(func=cmd_linkedin_draft)

    # linkedin revoke
    linkedin_revoke_parser = linkedin_subparsers.add_parser(
        "revoke",
        help="Revoke LinkedIn credentials",
    )
    linkedin_revoke_parser.set_defaults(func=cmd_linkedin_revoke)

    # Default for linkedin command
    linkedin_parser.set_defaults(func=cmd_linkedin_status)

    # ========================================================================
    # MCP Server Command
    # ========================================================================

    mcp_parser = subparsers.add_parser(
        "mcp-server",
        help="Start MCP server for Claude integration",
    )
    mcp_parser.add_argument(
        "--transport",
        "-t",
        choices=["stdio", "sse"],
        default="stdio",
        help="Transport type (default: stdio)",
    )
    mcp_parser.add_argument(
        "--port",
        "-p",
        type=int,
        default=3000,
        help="Port for SSE transport (default: 3000)",
    )
    mcp_parser.set_defaults(func=cmd_mcp_server)

    args = parser.parse_args()

    if args.command is None:
        parser.print_help()
        return 0

    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
