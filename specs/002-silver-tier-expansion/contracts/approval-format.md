# Approval File Format Contract

**Feature**: 002-silver-tier-expansion
**Date**: 2026-02-18

## Overview

Approval files are Markdown documents with YAML frontmatter that represent actions requiring human authorization before execution.

---

## File Naming

```
approval-YYYYMMDD-HHMMSS-XXXX.md
```

- `YYYYMMDD`: Date (e.g., 20260218)
- `HHMMSS`: Time (e.g., 143052)
- `XXXX`: Random hex suffix (4 characters)

**Example**: `approval-20260218-143052-a1b2.md`

---

## YAML Frontmatter Schema

```yaml
---
# Required fields
id: string                    # Unique identifier (matches filename)
type: approval_request        # Fixed value
action: enum                  # Action type (see below)
created_at: datetime          # ISO 8601 format
expires_at: datetime          # When approval expires
status: enum                  # pending | approved | rejected | expired

# Optional fields
task_id: string | null        # Reference to originating task
risk_level: enum              # low | medium | high (default: medium)
approved_at: datetime | null  # Set when approved
approved_by: string | null    # Who approved (default: "user")
rejected_at: datetime | null  # Set when rejected
rejection_reason: string | null # Required if rejected
---
```

---

## Action Types

| Action | Description | Risk Level |
|--------|-------------|------------|
| `send_email` | Send email via Gmail | medium |
| `post_linkedin` | Publish LinkedIn post | high |
| `execute_task` | Execute automated task | medium |
| `external_api` | Call external API | high |
| `modify_config` | Change system configuration | high |
| `schedule_job` | Create/modify scheduled job | medium |

---

## Status Transitions

```
┌───────────────────┐
│     pending       │ (initial)
└─────────┬─────────┘
          │
    ┌─────┼─────┬─────────────┐
    │     │     │             │
    ▼     │     ▼             ▼
┌────────┐│ ┌────────┐  ┌──────────┐
│approved││ │rejected│  │ expired  │
└────────┘│ └────────┘  └──────────┘
    │     │      │            │
    │     │      │            │
    └─────┴──────┴────────────┘
                │
                ▼
          (Terminal states)
```

---

## Markdown Body Structure

```markdown
## Action Details

[Clear description of what action will be taken]

## Payload

[Specific content to be acted upon]

### For send_email:
- **To**: recipient@example.com
- **Subject**: Email subject line
- **Body**:
[Email content here]

### For post_linkedin:
[LinkedIn post content here]

### For execute_task:
- **Task**: task-xxx
- **Operation**: [description]

## Risk Assessment

[Why this action requires approval]
[Potential impact if something goes wrong]

## Rollback Plan

[How to undo this action if needed]
[Or "N/A - Action cannot be undone"]
```

---

## Complete Example

### Email Approval

```markdown
---
id: approval-20260218-143052-a1b2
type: approval_request
action: send_email
task_id: task-20260218-140000-xyz1
created_at: 2026-02-18T14:30:52
expires_at: 2026-02-19T14:30:52
status: pending
risk_level: medium
approved_at: null
approved_by: null
rejected_at: null
rejection_reason: null
---

## Action Details

Send reply email to client inquiry about project timeline.

## Payload

- **To**: client@example.com
- **Subject**: Re: Project Timeline Inquiry
- **Body**:

Dear Client,

Thank you for your inquiry about the project timeline.

Based on our current progress, we expect to deliver the first milestone by March 15, 2026.

Please let me know if you have any questions.

Best regards,
AI Assistant

## Risk Assessment

- Sending to external email address
- Contains project timeline commitment
- Professional communication representing the user

## Rollback Plan

N/A - Email cannot be unsent. If incorrect, a follow-up correction email would be needed.
```

### LinkedIn Post Approval

```markdown
---
id: approval-20260218-150000-b3c4
type: approval_request
action: post_linkedin
task_id: null
created_at: 2026-02-18T15:00:00
expires_at: 2026-02-20T15:00:00
status: pending
risk_level: high
approved_at: null
approved_by: null
rejected_at: null
rejection_reason: null
---

## Action Details

Publish LinkedIn post about recent project completion.

## Payload

Excited to announce the completion of our latest AI integration project!

Key achievements:
- 40% improvement in processing efficiency
- Fully automated workflow implementation
- Zero-downtime deployment

Grateful for the amazing team that made this possible.

#AI #Automation #ProjectManagement #TechInnovation

## Risk Assessment

- Public post visible to all LinkedIn connections
- Represents professional brand
- Cannot be fully deleted (may be cached/shared)

## Rollback Plan

Post can be deleted within 24 hours, but may have already been seen/shared. Consider the visibility before approving.
```

---

## CLI Commands

### Approve

```bash
# Approve with default user
pai approve approval-20260218-143052-a1b2

# Output:
# Approved: approval-20260218-143052-a1b2
# Action: send_email
# Moved to: /Needs_Action (for execution)
```

### Reject

```bash
# Reject with reason
pai reject approval-20260218-143052-a1b2 --reason "Email tone needs revision"

# Output:
# Rejected: approval-20260218-143052-a1b2
# Reason: Email tone needs revision
# Moved to: /Done
```

### List Pending

```bash
# List all pending approvals
pai approvals list

# Output:
# Pending Approvals (2):
# ID                              | Action        | Expires      | Risk
# approval-20260218-143052-a1b2   | send_email    | in 23 hours  | medium
# approval-20260218-150000-b3c4   | post_linkedin | in 47 hours  | high
```

---

## Expiration Handling

When `expires_at` passes:
1. Status changes to `expired`
2. File remains in `/Pending_Approval/` (not auto-deleted)
3. User notified via Dashboard.md
4. Expired approvals can be re-created if needed

---

## File Locations

| Status | Folder |
|--------|--------|
| pending | `/Pending_Approval/` |
| approved | `/Needs_Action/` (for execution) |
| rejected | `/Done/` |
| expired | `/Pending_Approval/` (marked expired) |

---

## Validation Rules

1. **ID Format**: Must match `approval-\d{8}-\d{6}-[a-f0-9]{4}`
2. **Expiration**: `expires_at` must be after `created_at`
3. **Rejection Reason**: Required when status is `rejected`
4. **Immutable Fields**: `id`, `type`, `created_at` cannot change
5. **Status Transitions**: Only valid transitions allowed (see diagram)
