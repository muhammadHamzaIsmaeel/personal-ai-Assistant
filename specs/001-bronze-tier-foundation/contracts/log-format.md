# Contract: Log File Format

**Version**: 1.0.0
**Location**: `/personal-ai-assistant-vault/Logs/{component}-{YYYY-MM-DD}.log`

## Purpose

Defines the format for system log files that provide audit trail and debugging information.

## Schema

### Log Line Format

```
{ISO timestamp} | {LEVEL} | {component} | {message} | {context_json}
```

### Fields

| Field | Format | Description |
|-------|--------|-------------|
| timestamp | ISO 8601 | When event occurred (YYYY-MM-DDTHH:MM:SS) |
| level | Enum | DEBUG, INFO, WARN, ERROR |
| component | String | watcher, claude, skill, vault |
| message | String | Human-readable description |
| context_json | JSON | Additional structured data (optional) |

## Examples

### Watcher Logs (`watcher-2026-02-16.log`)

```
2026-02-16T14:30:50 | INFO | watcher | Watcher started | {"watch_path": "/personal-ai-assistant-vault/Inbox", "pid": 12345}
2026-02-16T14:30:52 | INFO | watcher | New file detected | {"file": "quarterly-report.pdf", "size": 2457600}
2026-02-16T14:30:52 | INFO | watcher | Task created | {"task_id": "task-20260216-143052-a1b2", "source": "/personal-ai-assistant-vault/Inbox/quarterly-report.pdf"}
2026-02-16T14:30:53 | DEBUG | watcher | Ignored system file | {"file": ".DS_Store"}
2026-02-16T15:00:00 | WARN | watcher | High file count in Inbox | {"count": 50, "threshold": 25}
2026-02-16T16:30:00 | ERROR | watcher | Failed to create task file | {"error": "Permission denied", "path": "/personal-ai-assistant-vault/Needs_Action/task-xxx.md"}
2026-02-16T18:00:00 | INFO | watcher | Watcher stopped | {"reason": "SIGTERM", "uptime_hours": 3.5}
```

### Claude Logs (`claude-2026-02-16.log`)

```
2026-02-16T14:31:00 | INFO | claude | Processing started | {"task_count": 3}
2026-02-16T14:31:00 | INFO | claude | Processing task | {"task_id": "task-20260216-143052-a1b2", "skill": "task-processor"}
2026-02-16T14:31:15 | INFO | claude | Task completed | {"task_id": "task-20260216-143052-a1b2", "duration_seconds": 15, "status": "done"}
2026-02-16T14:31:16 | INFO | claude | Dashboard updated | {"pending": 2, "done": 48}
2026-02-16T14:31:20 | ERROR | claude | Task processing failed | {"task_id": "task-xxx", "error": "Source file not found"}
2026-02-16T14:31:30 | INFO | claude | Processing completed | {"processed": 2, "errors": 1, "duration_seconds": 30}
```

## Log Levels

| Level | Usage |
|-------|-------|
| DEBUG | Detailed information for debugging (ignored files, internal state) |
| INFO | Normal operation events (started, stopped, task created/completed) |
| WARN | Non-critical issues that may need attention (high queue, slow processing) |
| ERROR | Failures that require investigation (permissions, missing files, crashes) |

## Validation Rules

1. Each line MUST match the format: `{timestamp} | {level} | {component} | {message}`
2. Timestamp MUST be valid ISO 8601 (no timezone, local time assumed)
3. Level MUST be one of: DEBUG, INFO, WARN, ERROR
4. Component MUST be one of: watcher, claude, skill, vault
5. Context JSON, if present, MUST be valid JSON
6. Lines MUST NOT contain newlines (escape if needed)

## File Rotation

- New file created each day: `{component}-{YYYY-MM-DD}.log`
- Maximum file size: 10 MB (rotate within day if exceeded)
- Retention: 7 days (delete older files)

## Producers

- **Watcher**: Writes to `watcher-{date}.log`
- **Claude Code**: Writes to `claude-{date}.log`

## Consumers

- **Developer**: Reads for debugging and monitoring
- **User**: Views in Obsidian or text editor
