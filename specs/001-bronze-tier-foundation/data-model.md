# Data Model: Personal AI Assistant - Bronze Tier Foundation

**Branch**: `001-bronze-tier-foundation` | **Date**: 2026-02-16

## Overview

This document defines the data entities used in the Bronze Tier Foundation. All entities are stored as Markdown files in the Obsidian vault, making them human-readable per Constitution Principle III.

---

## Entity: Task

Represents a unit of work detected by the Watcher and queued for processing.

### Storage Location
- Pending: `/personal-ai-assistant-vault/Needs_Action/{task_id}.md`
- Completed: `/personal-ai-assistant-vault/Done/{task_id}.md`

### Attributes

| Attribute | Type | Required | Description |
|-----------|------|----------|-------------|
| id | string | Yes | Unique identifier: `task-{YYYYMMDD}-{HHMMSS}-{hash4}` |
| source | string | Yes | Absolute path to original file that triggered task |
| status | enum | Yes | `pending` \| `processing` \| `done` \| `error` |
| created_at | ISO datetime | Yes | When task was created |
| processed_at | ISO datetime | No | When task processing completed |
| error_message | string | No | Error details if status is `error` |
| result_summary | string | No | Brief description of processing outcome |
| skill_used | string | No | Name of Agent Skill that processed this task |

### File Format

```markdown
---
id: task-20260216-143052-a1b2
source: /personal-ai-assistant-vault/Inbox/quarterly-report.pdf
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

### State Transitions

```
[File dropped in /Inbox]
         │
         ▼
    ┌─────────┐
    │ pending │  ← Created by Watcher
    └────┬────┘
         │ Claude Code starts processing
         ▼
   ┌───────────┐
   │ processing│  ← Status updated by Claude
   └─────┬─────┘
         │
    ┌────┴────┐
    │         │
    ▼         ▼
┌──────┐  ┌───────┐
│ done │  │ error │  ← Final states
└──────┘  └───────┘
```

---

## Entity: AgentSkill

Defines a reusable AI capability that Claude Code can invoke.

### Storage Location
- `/personal-ai-assistant-vault/Skills/{skill-name}.md`

### Attributes

| Attribute | Type | Required | Description |
|-----------|------|----------|-------------|
| name | string | Yes | Unique skill identifier (filename without .md) |
| version | string | Yes | Semantic version of skill definition |
| purpose | string | Yes | What this skill accomplishes |
| triggers | list | Yes | Conditions that activate this skill |
| input_format | string | Yes | Expected input structure |
| instructions | string | Yes | Step-by-step processing guidance |
| output_format | string | Yes | Expected output structure |
| output_location | string | Yes | Where output should be written |

### File Format

```markdown
---
name: task-processor
version: 1.0.0
---

# Skill: Task Processor

## Purpose

Process generic tasks from /Needs_Action by analyzing the source file and creating a summary report.

## Triggers

- When: A task file exists in `/personal-ai-assistant-vault/Needs_Action/` with status `pending`
- File types: Any (default fallback skill)

## Input Format

Task file with YAML frontmatter containing:
- `id`: Task identifier
- `source`: Path to original file
- `status`: Must be `pending`

## Instructions

1. Read the task file from /Needs_Action
2. Examine the source file referenced in the task
3. Determine the file type and content summary
4. Create a processing report
5. Update the task status to `done`
6. Move the task file to /Done
7. Update Dashboard.md with new counts

## Output Format

Processing report written to task file body:

```markdown
## Processing Result

- **Processed by**: task-processor v1.0.0
- **Processed at**: {timestamp}
- **Duration**: {seconds}s

### Summary

{Brief description of what was found/done}

### Actions Taken

1. {action 1}
2. {action 2}
```

## Output Location

- Task file moved to: `/personal-ai-assistant-vault/Done/{task_id}.md`
- Dashboard updated: `/personal-ai-assistant-vault/Dashboard.md`

## Example

**Input** (task file):
```markdown
---
id: task-20260216-143052-a1b2
source: /personal-ai-assistant-vault/Inbox/notes.txt
status: pending
created_at: 2026-02-16T14:30:52
---
```

**Output** (after processing):
```markdown
---
id: task-20260216-143052-a1b2
source: /personal-ai-assistant-vault/Inbox/notes.txt
status: done
created_at: 2026-02-16T14:30:52
processed_at: 2026-02-16T14:31:15
skill_used: task-processor
result_summary: Processed text file with 150 words
---

## Processing Result

- **Processed by**: task-processor v1.0.0
- **Processed at**: 2026-02-16T14:31:15
- **Duration**: 23s

### Summary

Text file containing meeting notes. 150 words, 3 action items identified.

### Actions Taken

1. Read source file content
2. Analyzed text structure
3. Generated summary report
4. Updated task status and moved to /Done
```
```

---

## Entity: VaultState

Represents the overall system state, rendered in Dashboard.md.

### Storage Location
- `/personal-ai-assistant-vault/Dashboard.md`

### Attributes

| Attribute | Type | Description |
|-----------|------|-------------|
| pending_count | integer | Number of files in /Needs_Action |
| done_count | integer | Number of files in /Done |
| last_activity | ISO datetime | Most recent task processing |
| watcher_status | enum | `running` \| `stopped` \| `unknown` |
| recent_tasks | list | Last 5 processed tasks |

### File Format

```markdown
# Dashboard

> Last updated: 2026-02-16 14:35:00

## System Status

| Metric | Value |
|--------|-------|
| Pending Tasks | 3 |
| Completed Tasks | 47 |
| Watcher Status | Running |
| Last Activity | 2026-02-16 14:31:15 |

## Recent Activity

| Time | Task | Status | Skill |
|------|------|--------|-------|
| 14:31 | quarterly-report.pdf | Done | task-processor |
| 14:25 | meeting-notes.md | Done | task-processor |
| 14:20 | invoice-001.pdf | Done | task-processor |
| 14:15 | screenshot.png | Done | task-processor |
| 14:10 | data-export.csv | Done | task-processor |

## Pending Tasks

1. [[Needs_Action/task-20260216-143500-c3d4|budget-2026.xlsx]] - Pending since 14:35
2. [[Needs_Action/task-20260216-143200-e5f6|presentation.pptx]] - Pending since 14:32
3. [[Needs_Action/task-20260216-143052-a1b2|quarterly-report.pdf]] - Pending since 14:30

## Quick Links

- [[Company_Handbook|AI Behavior Rules]]
- [[Skills/task-processor|Task Processor Skill]]
- [[Logs/|System Logs]]
```

---

## Entity: LogEntry

Audit record for system operations.

### Storage Location
- `/personal-ai-assistant-vault/Logs/watcher-{YYYY-MM-DD}.log`
- `/personal-ai-assistant-vault/Logs/claude-{YYYY-MM-DD}.log`

### Attributes

| Attribute | Type | Description |
|-----------|------|-------------|
| timestamp | ISO datetime | When event occurred |
| level | enum | `DEBUG` \| `INFO` \| `WARN` \| `ERROR` |
| component | string | `watcher` \| `claude` \| `skill` \| `vault` |
| message | string | Human-readable description |
| context | JSON | Additional structured data |

### File Format (Log Line)

```
2026-02-16T14:30:52 | INFO | watcher | New file detected: /personal-ai-assistant-vault/Inbox/quarterly-report.pdf | {"size": 2457600, "type": "application/pdf"}
2026-02-16T14:30:52 | INFO | watcher | Created task: task-20260216-143052-a1b2 | {"task_file": "/personal-ai-assistant-vault/Needs_Action/task-20260216-143052-a1b2.md"}
2026-02-16T14:31:00 | INFO | claude | Processing task: task-20260216-143052-a1b2 | {"skill": "task-processor"}
2026-02-16T14:31:15 | INFO | claude | Task completed: task-20260216-143052-a1b2 | {"duration_seconds": 15, "status": "done"}
```

---

## Entity: CompanyHandbook

AI behavior rules that govern how Claude Code processes tasks.

### Storage Location
- `/personal-ai-assistant-vault/Company_Handbook.md`

### File Format

```markdown
# Company Handbook

> Rules and guidelines for the AI Assistant

## Core Rules

### Rule 1: Safety First

Never delete or overwrite original files without explicit user instruction. Always work with copies or create new output files.

### Rule 2: Transparency

Log all actions taken. When processing a task, document what was done and why in the task's processing result section.

### Rule 3: Graceful Failure

If unable to process a task, mark it as `error` with a clear error message. Do not leave tasks in an undefined state.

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

## Prohibited Actions

- Executing system commands
- Accessing files outside the vault directory
- Making network requests
- Modifying the Watcher or other system code
```

---

## Relationships

```
┌─────────────────┐
│  CompanyHandbook│ ─────────────────────────────────────┐
└─────────────────┘                                       │
        │                                                 │
        │ governs                                         │
        ▼                                                 │
┌─────────────────┐         ┌─────────────────┐          │
│   AgentSkill    │◄────────│      Task       │          │
└─────────────────┘ used by └─────────────────┘          │
        │                          │                      │
        │                          │ affects              │
        │ defines                  ▼                      │
        │                  ┌─────────────────┐           │
        └─────────────────►│   VaultState    │◄──────────┘
                           └─────────────────┘
                                   │
                                   │ recorded in
                                   ▼
                           ┌─────────────────┐
                           │    LogEntry     │
                           └─────────────────┘
```

---

## Validation Rules

### Task Validation
- `id` must match pattern: `task-\d{8}-\d{6}-[a-z0-9]{4}`
- `source` must be an existing file path
- `status` must be one of: `pending`, `processing`, `done`, `error`
- `created_at` must be valid ISO 8601 datetime

### AgentSkill Validation
- `name` must be alphanumeric with hyphens only
- `version` must follow semantic versioning
- All required sections must be present

### VaultState Validation
- Counts must be non-negative integers
- `last_activity` must not be in the future
- `recent_tasks` limited to 10 entries
