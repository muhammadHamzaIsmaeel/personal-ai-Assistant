# MCP Tools Contract

**Feature**: 002-silver-tier-expansion
**Date**: 2026-02-18
**Protocol**: Model Context Protocol (MCP)

## Overview

The MCP server exposes vault operations as tools for Claude Code/Desktop integration.

---

## Tool Definitions

### list_tasks

List all tasks in a specified vault folder.

**Input Schema**:
```json
{
  "type": "object",
  "properties": {
    "folder": {
      "type": "string",
      "enum": ["Inbox", "Needs_Action", "Done", "Pending_Approval"],
      "default": "Needs_Action",
      "description": "Folder to list tasks from"
    },
    "status_filter": {
      "type": "string",
      "enum": ["pending", "in_progress", "done", "error", "all"],
      "default": "all",
      "description": "Filter by task status"
    },
    "limit": {
      "type": "integer",
      "minimum": 1,
      "maximum": 100,
      "default": 50,
      "description": "Maximum number of tasks to return"
    }
  }
}
```

**Output Schema**:
```json
{
  "type": "object",
  "properties": {
    "tasks": {
      "type": "array",
      "items": {
        "type": "object",
        "properties": {
          "id": { "type": "string" },
          "source": { "type": "string" },
          "source_type": { "type": "string" },
          "status": { "type": "string" },
          "created_at": { "type": "string", "format": "date-time" },
          "requires_approval": { "type": "boolean" }
        }
      }
    },
    "total_count": { "type": "integer" },
    "folder": { "type": "string" }
  }
}
```

**Example**:
```json
// Request
{ "folder": "Needs_Action", "status_filter": "pending" }

// Response
{
  "tasks": [
    {
      "id": "task-20260218-143052-a1b2",
      "source": "/Inbox/meeting-notes.txt",
      "source_type": "file",
      "status": "pending",
      "created_at": "2026-02-18T14:30:52Z",
      "requires_approval": false
    }
  ],
  "total_count": 1,
  "folder": "Needs_Action"
}
```

---

### read_task

Read full task content including YAML frontmatter and body.

**Input Schema**:
```json
{
  "type": "object",
  "required": ["task_id"],
  "properties": {
    "task_id": {
      "type": "string",
      "pattern": "^task-\\d{8}-\\d{6}-[a-f0-9]{4}$",
      "description": "Task identifier"
    }
  }
}
```

**Output Schema**:
```json
{
  "type": "object",
  "properties": {
    "id": { "type": "string" },
    "metadata": {
      "type": "object",
      "description": "YAML frontmatter as object"
    },
    "body": {
      "type": "string",
      "description": "Markdown body content"
    },
    "file_path": {
      "type": "string",
      "description": "Absolute path to task file"
    },
    "folder": {
      "type": "string",
      "description": "Current folder location"
    }
  }
}
```

**Errors**:
- `TaskNotFound`: Task ID does not exist
- `InvalidTaskId`: Task ID format is invalid

---

### update_task

Update task fields (status, result_summary, etc).

**Input Schema**:
```json
{
  "type": "object",
  "required": ["task_id", "updates"],
  "properties": {
    "task_id": {
      "type": "string",
      "pattern": "^task-\\d{8}-\\d{6}-[a-f0-9]{4}$"
    },
    "updates": {
      "type": "object",
      "properties": {
        "status": {
          "type": "string",
          "enum": ["pending", "in_progress", "done", "error"]
        },
        "result_summary": { "type": "string" },
        "error_message": { "type": "string" },
        "skill_used": { "type": "string" },
        "processed_at": { "type": "string", "format": "date-time" }
      },
      "additionalProperties": false
    },
    "append_body": {
      "type": "string",
      "description": "Content to append to task body"
    }
  }
}
```

**Output Schema**:
```json
{
  "type": "object",
  "properties": {
    "success": { "type": "boolean" },
    "task_id": { "type": "string" },
    "updated_fields": {
      "type": "array",
      "items": { "type": "string" }
    }
  }
}
```

**Validation**:
- Cannot update `id`, `source`, `created_at`
- Status transitions must be valid (see data-model.md)

---

### move_task

Move task to a different folder.

**Input Schema**:
```json
{
  "type": "object",
  "required": ["task_id", "destination"],
  "properties": {
    "task_id": {
      "type": "string",
      "pattern": "^task-\\d{8}-\\d{6}-[a-f0-9]{4}$"
    },
    "destination": {
      "type": "string",
      "enum": ["Inbox", "Needs_Action", "Done", "Pending_Approval"]
    }
  }
}
```

**Output Schema**:
```json
{
  "type": "object",
  "properties": {
    "success": { "type": "boolean" },
    "task_id": { "type": "string" },
    "from_folder": { "type": "string" },
    "to_folder": { "type": "string" },
    "new_path": { "type": "string" }
  }
}
```

**Validation**:
- Cannot move to same folder
- File must exist at source location

---

### update_dashboard

Refresh Dashboard.md with current vault state.

**Input Schema**:
```json
{
  "type": "object",
  "properties": {}
}
```

**Output Schema**:
```json
{
  "type": "object",
  "properties": {
    "success": { "type": "boolean" },
    "stats": {
      "type": "object",
      "properties": {
        "inbox_count": { "type": "integer" },
        "needs_action_count": { "type": "integer" },
        "done_count": { "type": "integer" },
        "pending_approval_count": { "type": "integer" }
      }
    },
    "updated_at": { "type": "string", "format": "date-time" }
  }
}
```

---

### list_pending_approvals

List all pending approval requests.

**Input Schema**:
```json
{
  "type": "object",
  "properties": {
    "include_expired": {
      "type": "boolean",
      "default": false
    }
  }
}
```

**Output Schema**:
```json
{
  "type": "object",
  "properties": {
    "approvals": {
      "type": "array",
      "items": {
        "type": "object",
        "properties": {
          "id": { "type": "string" },
          "action": { "type": "string" },
          "task_id": { "type": "string" },
          "created_at": { "type": "string", "format": "date-time" },
          "expires_at": { "type": "string", "format": "date-time" },
          "risk_level": { "type": "string" }
        }
      }
    },
    "total_count": { "type": "integer" }
  }
}
```

---

### get_vault_state

Get overall vault statistics.

**Input Schema**:
```json
{
  "type": "object",
  "properties": {}
}
```

**Output Schema**:
```json
{
  "type": "object",
  "properties": {
    "folders": {
      "type": "object",
      "properties": {
        "Inbox": { "type": "integer" },
        "Needs_Action": { "type": "integer" },
        "Done": { "type": "integer" },
        "Pending_Approval": { "type": "integer" },
        "Plans": { "type": "integer" }
      }
    },
    "watchers": {
      "type": "object",
      "additionalProperties": {
        "type": "object",
        "properties": {
          "status": { "type": "string" },
          "last_event": { "type": "string", "format": "date-time" }
        }
      }
    },
    "recent_activity": {
      "type": "array",
      "items": {
        "type": "object",
        "properties": {
          "task_id": { "type": "string" },
          "action": { "type": "string" },
          "timestamp": { "type": "string", "format": "date-time" }
        }
      }
    }
  }
}
```

---

## Error Codes

| Code | Description | HTTP Equivalent |
|------|-------------|-----------------|
| `TaskNotFound` | Task ID does not exist | 404 |
| `InvalidTaskId` | Task ID format invalid | 400 |
| `InvalidFolder` | Folder name not recognized | 400 |
| `InvalidStatus` | Status value not valid | 400 |
| `MoveToSameFolder` | Cannot move to same folder | 400 |
| `VaultAccessError` | Cannot read/write vault | 500 |
| `ApprovalNotFound` | Approval ID does not exist | 404 |

---

## Server Configuration

**Claude Code MCP Config** (`~/.claude-code/mcp.json`):

```json
{
  "mcpServers": {
    "personal-ai-assistant": {
      "command": "uv",
      "args": ["run", "pai", "mcp-server"],
      "cwd": "/path/to/personal-ai-assistant"
    }
  }
}
```

**Server Startup**:
```bash
# Start MCP server (stdio transport)
uv run pai mcp-server

# Start with SSE transport (for remote access)
uv run pai mcp-server --transport sse --port 3000
```
