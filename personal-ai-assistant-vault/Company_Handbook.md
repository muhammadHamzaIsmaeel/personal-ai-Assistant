# Company Handbook

> Rules and guidelines for the AI Assistant

## Core Rules

### Rule 1: Safety First

Never delete or overwrite original files without explicit user instruction. Always work with copies or create new output files. Original files in /Inbox remain untouched.

### Rule 2: Transparency

Log all actions taken. When processing a task, document what was done and why in the task's processing result section. Every action must be auditable through the logs.

### Rule 3: Graceful Failure

If unable to process a task, mark it as `error` with a clear error message. Do not leave tasks in an undefined state. Failed tasks should still be moved to /Done with error status.

## Processing Guidelines

### File Type Handling

| File Type | Default Action |
|-----------|----------------|
| .txt, .md | Read and summarize content |
| .pdf | Note file exists, await specific instructions |
| .jpg, .png | Note image file, await specific instructions |
| .csv, .xlsx | Note data file structure |
| Other | Log as unprocessed, move to Done |

### Output Standards

- All timestamps in ISO 8601 format
- All paths as absolute paths
- All summaries under 200 words unless requested otherwise
- Use YAML frontmatter for structured metadata

## Prohibited Actions

- Executing system commands outside the vault
- Accessing files outside the vault directory
- Making network requests
- Modifying the Watcher or other system code
- Deleting original source files

## Task Processing Workflow

1. Read task file from /Needs_Action
2. Check source file referenced in task
3. Apply matching Agent Skill from /Skills
4. Update task status and add processing result
5. Move task to /Done
6. Update Dashboard.md with new state

## Skill Priority

When multiple skills could apply:
1. Most specific trigger wins (exact file type > any)
2. If tied, use alphabetical order by skill name
3. Default: task-processor skill for unmatched tasks

---

## Silver Tier: Approval Workflow

### Actions Requiring Approval

| Action Type | Risk Level | Timeout | Notes |
|-------------|------------|---------|-------|
| LinkedIn posts | High | 48 hours | All posts require approval |
| Emails to external addresses | Medium | 24 hours | Internal emails may auto-approve |
| API calls modifying external data | High | 24 hours | Read-only calls auto-approve |
| Scheduled job modifications | Medium | 24 hours | Adding/removing jobs |
| File deletions | High | 12 hours | Permanent operations |

### Auto-Approve Actions

The following actions DO NOT require approval:
- Dashboard updates
- Log file operations
- Task status changes within vault
- Reading external data (non-mutating)
- Internal file moves within vault

### Approval Process

1. **Request Created**: System creates approval file in `/Pending_Approval/`
2. **User Review**: User views request in Obsidian or via CLI
3. **Decision**: User runs `pai approve <id>` or `pai reject <id> --reason "..."`
4. **Execution**: Approved requests move to `/Needs_Action/` for execution
5. **Audit**: All decisions logged to `/Logs/audit/`

### Expiration Rules

- Default timeout: 24 hours
- LinkedIn posts: 48 hours (allow drafting time)
- Urgent actions: 4 hours (marked in task)
- Expired approvals: NOT auto-rejected, await explicit action
- Reminder sent at: 50% of timeout elapsed

### Escalation Policy

If approval expires without action:
1. Notification sent to user
2. Task remains in `/Pending_Approval/` with status `expired`
3. User can still approve or reject manually
4. Automatic cleanup after 7 days

### Audit Requirements

All approval decisions MUST be logged with:
- Timestamp
- Actor (user or system)
- Decision (approved/rejected)
- Reason (for rejections)
- Target action details
