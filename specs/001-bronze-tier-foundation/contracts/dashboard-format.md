# Contract: Dashboard.md Format

**Version**: 1.0.0
**Location**: `/personal-ai-assistant-vault/Dashboard.md`

## Purpose

Defines the file format for the system status dashboard that provides at-a-glance system state.

## Schema

```markdown
# Dashboard

> Last updated: {ISO datetime}

## System Status

| Metric | Value |
|--------|-------|
| Pending Tasks | {count} |
| Completed Tasks | {count} |
| Watcher Status | {Running|Stopped|Unknown} |
| Last Activity | {ISO datetime or "None"} |

## Recent Activity

| Time | Task | Status | Skill |
|------|------|--------|-------|
| {HH:MM} | {filename} | {Done|Error} | {skill_name} |
{... up to 10 rows ...}

## Pending Tasks

{Numbered list with Obsidian links to pending task files}

## Quick Links

- [[Company_Handbook|AI Behavior Rules]]
- [[Skills/task-processor|Task Processor Skill]]
- [[Logs/|System Logs]]
```

## Example

```markdown
# Dashboard

> Last updated: 2026-02-16T14:35:00

## System Status

| Metric | Value |
|--------|-------|
| Pending Tasks | 3 |
| Completed Tasks | 47 |
| Watcher Status | Running |
| Last Activity | 2026-02-16T14:31:15 |

## Recent Activity

| Time | Task | Status | Skill |
|------|------|--------|-------|
| 14:31 | quarterly-report.pdf | Done | task-processor |
| 14:25 | meeting-notes.md | Done | task-processor |
| 14:20 | invoice-001.pdf | Done | task-processor |

## Pending Tasks

1. [[Needs_Action/task-20260216-143500-c3d4|budget-2026.xlsx]] - Pending since 14:35
2. [[Needs_Action/task-20260216-143200-e5f6|presentation.pptx]] - Pending since 14:32

## Quick Links

- [[Company_Handbook|AI Behavior Rules]]
- [[Skills/task-processor|Task Processor Skill]]
- [[Logs/|System Logs]]
```

## Validation Rules

1. File MUST start with `# Dashboard` heading
2. "Last updated" timestamp MUST be valid ISO 8601
3. System Status table MUST contain all 4 metrics
4. Recent Activity limited to 10 most recent entries
5. Pending Tasks uses Obsidian wiki-link format

## Producers

- **Watcher**: Updates pending count when creating tasks
- **Claude Code**: Updates completed count, recent activity after processing

## Consumers

- **User**: Views in Obsidian for system monitoring
- **Watcher**: Reads to determine current state (optional)
