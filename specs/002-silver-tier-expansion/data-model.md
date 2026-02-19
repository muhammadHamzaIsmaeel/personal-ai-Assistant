# Data Model: Silver Tier Expansion

**Feature**: 002-silver-tier-expansion
**Date**: 2026-02-18

## Entity Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                        Core Entities                             │
├─────────────────────────────────────────────────────────────────┤
│  Task (extended)      │  ApprovalRequest   │  OAuthCredential   │
│  ─────────────────    │  ────────────────  │  ────────────────  │
│  Base task + source   │  Action approval   │  API credentials   │
│  type fields          │  with metadata     │  per service       │
└─────────────────────────────────────────────────────────────────┘
         │                       │                      │
         ▼                       ▼                      ▼
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   EmailTask     │    │   AuditRecord   │    │   MCPTool       │
│   WhatsAppTask  │    │   ScheduledJob  │    │   WatcherState  │
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

---

## Entity Definitions

### Task (Extended from Bronze Tier)

Base task entity with additional fields for multi-source support.

```yaml
# YAML Frontmatter Schema
id: string                    # Format: task-YYYYMMDD-HHMMSS-XXXX
source: string                # Path to original file/resource
source_type: enum             # file | email | whatsapp | manual
status: enum                  # pending | in_progress | done | error | rejected
created_at: datetime          # ISO 8601 format
processed_at: datetime | null
error_message: string | null
result_summary: string | null
skill_used: string | null
requires_approval: boolean    # NEW: Routes to /Pending_Approval if true
approved_at: datetime | null  # NEW: When approval was granted
approved_by: string | null    # NEW: Who approved (default: user)
```

**Validation Rules**:
- `id` must match pattern `task-\d{8}-\d{6}-[a-f0-9]{4}`
- `source_type` must be one of: file, email, whatsapp, manual
- `status` transitions: pending → in_progress → done/error/rejected
- `requires_approval` defaults to false
- `approved_at` required if status changes from pending while `requires_approval=true`

---

### EmailTask (extends Task)

Task created from Gmail email.

```yaml
# Additional YAML fields
source_type: email            # Fixed value
email_id: string              # Gmail message ID
sender: string                # Email address
sender_name: string | null    # Display name if available
subject: string               # Email subject line
received_at: datetime         # When email was received
body_excerpt: string          # First 500 characters of body
labels: list[string]          # Gmail labels
thread_id: string | null      # Gmail thread ID for conversations
has_attachments: boolean      # Whether email has attachments
attachment_names: list[string]# Names of attachments
```

**Validation Rules**:
- `email_id` must be valid Gmail message ID
- `body_excerpt` max 500 characters
- `sender` must be valid email format

---

### WhatsAppTask (extends Task)

Task created from WhatsApp message.

```yaml
# Additional YAML fields
source_type: whatsapp         # Fixed value
message_id: string            # WhatsApp message ID
chat_name: string             # Name of chat/group
chat_id: string               # WhatsApp chat ID
sender: string                # Phone number or contact name
sender_id: string             # WhatsApp user ID
message_text: string          # Full message content
received_at: datetime         # When message was received
is_group: boolean             # Whether from group chat
has_media: boolean            # Whether message has media
media_type: string | null     # image | video | document | audio | sticker
media_path: string | null     # Path to saved media file
```

**Validation Rules**:
- `chat_id` and `sender_id` must be valid WhatsApp IDs
- `media_path` required if `has_media=true`
- Media files stored in `/Inbox/media/` subfolder

---

### ApprovalRequest

Request for human approval before executing an action.

```yaml
# YAML Frontmatter Schema
id: string                    # Format: approval-YYYYMMDD-HHMMSS-XXXX
type: approval_request        # Fixed value
action: enum                  # send_email | post_linkedin | execute_task | external_api
task_id: string | null        # Reference to originating task
created_at: datetime          # ISO 8601 format
expires_at: datetime          # When approval expires (default: +24h)
status: enum                  # pending | approved | rejected | expired
approved_at: datetime | null
rejected_at: datetime | null
rejection_reason: string | null
risk_level: enum              # low | medium | high
```

**Action Payload** (in Markdown body):
```markdown
## Action Details
[Description of action]

## Payload
[Specific content - email draft, LinkedIn post, etc.]

## Risk Assessment
[Why approval is needed, potential impact]

## Rollback Plan
[How to undo if needed]
```

**Validation Rules**:
- `id` must match pattern `approval-\d{8}-\d{6}-[a-f0-9]{4}`
- `expires_at` must be after `created_at`
- Status transitions: pending → approved/rejected/expired
- `rejection_reason` required if status=rejected

---

### OAuthCredential

Stored OAuth2 credentials for external services.

```python
# Stored in keyring (not files)
@dataclass
class OAuthCredential:
    service: str          # gmail | linkedin
    access_token: str     # Current access token
    refresh_token: str    # Long-lived refresh token
    expires_at: datetime  # When access_token expires
    scopes: list[str]     # Granted OAuth scopes
    created_at: datetime  # When credential was created
    last_refreshed: datetime | null
```

**Storage**:
- Keyring service name: `personal-ai-assistant`
- Key format: `{service}_oauth` (e.g., `gmail_oauth`)
- Value: JSON-encoded credential object

**Validation Rules**:
- `service` must be one of: gmail, linkedin
- `refresh_token` required for automatic refresh
- Token refresh triggered when `expires_at < now + 5min`

---

### AuditRecord

Audit trail for approval decisions and external actions.

```yaml
# Stored in /Logs/audit/YYYY-MM-DD.log (JSONL format)
{
  "id": "audit-YYYYMMDD-HHMMSS-XXXX",
  "timestamp": "2026-02-18T14:30:52Z",
  "event_type": "approval_granted | approval_rejected | action_executed | action_failed",
  "actor": "user | system | scheduler",
  "target_id": "approval-xxx | task-xxx",
  "action": "send_email | post_linkedin | ...",
  "details": {
    "reason": "...",
    "result": "success | failure",
    "error": "..."
  }
}
```

**Validation Rules**:
- One file per day, append-only
- JSONL format (one JSON object per line)
- Immutable after write (audit integrity)

---

### ScheduledJob

Scheduled task definition for APScheduler.

```python
@dataclass
class ScheduledJob:
    id: str                   # Unique job identifier
    name: str                 # Human-readable name
    trigger_type: str         # cron | interval | date
    trigger_config: dict      # Trigger-specific configuration
    function: str             # Dotted path to function
    args: list | None         # Function arguments
    enabled: bool             # Whether job is active
    last_run: datetime | null
    next_run: datetime | null
    created_at: datetime
```

**Trigger Configurations**:
```python
# Cron trigger
{"hour": 8, "minute": 0}  # Daily at 8:00 AM

# Interval trigger
{"hours": 1}  # Every hour

# Date trigger
{"run_date": "2026-02-20T09:00:00"}  # One-time
```

---

### MCPTool

MCP tool definition for Claude integration.

```python
@dataclass
class MCPTool:
    name: str                 # Tool identifier
    description: str          # Human-readable description
    input_schema: dict        # JSON Schema for inputs
    handler: Callable         # Async function to execute
```

**Defined Tools**:

| Tool | Description | Inputs |
|------|-------------|--------|
| `list_tasks` | List tasks in folder | `folder: str` |
| `read_task` | Read task content | `task_id: str` |
| `update_task` | Update task fields | `task_id: str, updates: dict` |
| `move_task` | Move task to folder | `task_id: str, destination: str` |
| `update_dashboard` | Refresh dashboard | None |
| `list_pending_approvals` | List pending approvals | None |
| `get_vault_state` | Get vault statistics | None |

---

### WatcherState

State tracking for each watcher instance.

```yaml
# Stored in /Logs/watcher-state/{watcher_name}.yaml
watcher_name: string          # file | gmail | whatsapp
status: enum                  # running | stopped | error
started_at: datetime | null
last_heartbeat: datetime | null
last_event_at: datetime | null
events_processed: int         # Count since start
errors_count: int             # Error count since start
last_error: string | null
checkpoint: dict              # Watcher-specific checkpoint data
```

**Checkpoint Data by Watcher**:

```yaml
# Gmail checkpoint
checkpoint:
  last_history_id: string     # Gmail history ID for incremental sync
  last_message_id: string     # Last processed message

# WhatsApp checkpoint
checkpoint:
  session_valid: boolean      # Whether session is valid
  last_message_timestamp: datetime

# File checkpoint
checkpoint:
  last_scan_at: datetime      # Last directory scan time
```

---

## State Transitions

### Task Status Flow

```
                    ┌──────────────────┐
                    │     pending      │
                    └────────┬─────────┘
                             │
              ┌──────────────┼──────────────┐
              │              │              │
              ▼              │              ▼
    ┌─────────────────┐      │     ┌─────────────────┐
    │ requires_approval│      │     │  No approval    │
    │     = true      │      │     │    needed       │
    └────────┬────────┘      │     └────────┬────────┘
             │               │              │
             ▼               │              ▼
    ┌─────────────────┐      │     ┌─────────────────┐
    │ /Pending_Approval│     │     │   in_progress   │
    └────────┬────────┘      │     └────────┬────────┘
             │               │              │
    ┌────────┼────────┐      │     ┌────────┼────────┐
    │        │        │      │     │        │        │
    ▼        │        ▼      │     ▼        │        ▼
┌───────┐    │   ┌────────┐  │ ┌───────┐    │   ┌───────┐
│approved│   │   │rejected│  │ │ done  │    │   │ error │
└───┬───┘    │   └────────┘  │ └───────┘    │   └───────┘
    │        │               │
    ▼        │               │
┌───────────────┐            │
│ /Needs_Action │            │
└───────┬───────┘            │
        │                    │
        └────────────────────┘
```

### Approval Status Flow

```
┌──────────────────┐
│     pending      │
└────────┬─────────┘
         │
    ┌────┼────┬────────────┐
    │    │    │            │
    ▼    │    ▼            ▼
┌────────┐ ┌────────┐ ┌─────────┐
│approved│ │rejected│ │ expired │
└────────┘ └────────┘ └─────────┘
```

---

## Folder Structure (Updated)

```
personal-ai-assistant-vault/
├── Inbox/                    # Drop files here for processing
│   └── media/                # NEW: WhatsApp media attachments
├── Needs_Action/             # Pending tasks ready for processing
├── Done/                     # Completed tasks
├── Pending_Approval/         # NEW: Tasks awaiting human approval
├── Plans/                    # NEW: Claude-generated execution plans
├── Skills/                   # Agent Skill definitions
│   ├── task-processor.md     # Existing
│   ├── email-processor.md    # NEW
│   ├── linkedin-poster.md    # NEW
│   └── task-planner.md       # NEW
├── Logs/
│   ├── watcher.log           # Existing
│   ├── audit/                # NEW: Audit trail (JSONL by date)
│   └── watcher-state/        # NEW: Watcher checkpoint files
├── Dashboard.md              # Existing (extended)
└── Company_Handbook.md       # Existing (extended with approval rules)
```

---

## Dashboard.md Extension

Additional sections for Silver Tier:

```markdown
## Approval Queue

| Task ID | Action | Created | Expires | Risk |
|---------|--------|---------|---------|------|
| approval-xxx | post_linkedin | 2026-02-18 | 2026-02-19 | medium |

**Pending Approvals**: 2
**Approved Today**: 5
**Rejected Today**: 1

## Watcher Status

| Watcher | Status | Last Event | Events Today |
|---------|--------|------------|--------------|
| file | running | 2 min ago | 15 |
| gmail | running | 5 min ago | 3 |
| whatsapp | stopped | - | 0 |

## External Actions (Last 24h)

| Action | Target | Status | Timestamp |
|--------|--------|--------|-----------|
| post_linkedin | LinkedIn | success | 2026-02-18 09:00 |
| send_email | client@... | success | 2026-02-18 10:30 |
```

---

## Company_Handbook.md Extension

Additional approval rules:

```markdown
## Approval Rules

### Always Require Approval
- LinkedIn posts (all)
- Emails to external addresses
- API calls that modify external data
- File deletions
- Scheduled job modifications

### Auto-Approve (No HITL)
- Dashboard updates
- Log file operations
- Task status changes (within vault)
- Reading external data (non-mutating)

### Approval Timeouts
- Default: 24 hours
- LinkedIn posts: 48 hours (allow drafting time)
- Urgent actions: 4 hours (marked in task)

### Escalation
- If approval expires, notify user
- Do not auto-reject (wait for explicit action)
```
