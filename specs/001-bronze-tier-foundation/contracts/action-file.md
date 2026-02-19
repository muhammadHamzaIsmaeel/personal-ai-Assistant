# Contract: Action File Format

**Version**: 1.0.0
**Location**: `/personal-ai-assistant-vault/Needs_Action/{task_id}.md`

## Purpose

Defines the file format for task files created by the Watcher when new files are detected in `/personal-ai-assistant-vault/Inbox/`.

## Schema

### YAML Frontmatter (Required)

```yaml
---
id: string          # Required: task-{YYYYMMDD}-{HHMMSS}-{hash4}
source: string      # Required: Absolute path to original file
status: string      # Required: pending | processing | done | error
created_at: string  # Required: ISO 8601 datetime
processed_at: string | null  # Optional: ISO 8601 datetime
error_message: string | null # Optional: Error details if status=error
result_summary: string | null # Optional: Processing outcome
skill_used: string | null    # Optional: Name of skill that processed
---
```

### Markdown Body (Required)

```markdown
# Task: {filename}

A new file was detected in the Inbox folder.

## File Details

- **Name**: {filename}
- **Size**: {size_formatted}
- **Type**: {mime_type}
- **Detected**: {created_at_formatted}

## Requested Action

Process this file according to applicable Agent Skills in `/personal-ai-assistant-vault/Skills/`.
```

## Example

```markdown
---
id: task-20260216-143052-a1b2
source: /mnt/f/hamza/project/personal-ai-assistant/personal-ai-assistant-vault/Inbox/quarterly-report.pdf
status: pending
created_at: 2026-02-16T14:30:52
processed_at: null
error_message: null
result_summary: null
skill_used: null
---

# Task: Process quarterly-report.pdf

A new file was detected in the Inbox folder.

## File Details

- **Name**: quarterly-report.pdf
- **Size**: 2.4 MB
- **Type**: application/pdf
- **Detected**: 2026-02-16 14:30:52

## Requested Action

Process this file according to applicable Agent Skills in `/personal-ai-assistant-vault/Skills/`.
```

## Validation Rules

1. File MUST start with `---` (YAML frontmatter delimiter)
2. `id` MUST match regex: `^task-\d{8}-\d{6}-[a-f0-9]{4}$`
3. `source` MUST be an absolute path
4. `status` MUST be one of: `pending`, `processing`, `done`, `error`
5. `created_at` MUST be valid ISO 8601 format
6. Markdown body MUST contain `# Task:` heading

## Producer

- **Watcher**: Creates file when new file detected in `/personal-ai-assistant-vault/Inbox/`

## Consumers

- **Claude Code**: Reads pending tasks for processing
- **Dashboard updater**: Counts pending tasks
