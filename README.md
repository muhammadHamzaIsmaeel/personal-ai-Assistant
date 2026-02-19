# Personal AI Assistant - Silver Tier

A local-first AI assistant that uses watchers to detect events from multiple sources (file system, Gmail, WhatsApp), stores state in an Obsidian vault, and processes tasks via Claude Code using Agent Skills with an approval workflow for sensitive actions.

## Architecture

```
┌──────────────────────────────────────────────────────────────────────────────┐
│                        Personal AI Assistant                                   │
├──────────────────────────────────────────────────────────────────────────────┤
│  Perception Layer       │  Memory Layer        │  Reasoning Layer             │
│  ───────────────────    │  ─────────────       │  ────────────────            │
│  File Watcher           │  Obsidian Vault      │  Claude Code                 │
│  Gmail Watcher          │  stores state in     │  processes tasks             │
│  WhatsApp Watcher       │  Markdown files      │  using Agent Skills          │
│  MCP Server             │  Audit Logs          │  Approval Workflow           │
└──────────────────────────────────────────────────────────────────────────────┘
```

## Prerequisites

- Python 3.13+
- UV package manager (`pip install uv`)
- Node.js 18+ (for WhatsApp watcher)
- Obsidian (for viewing vault)
- Claude Code CLI (authenticated)

## Quick Start

### 1. Clone and Setup

```bash
cd personal-ai-assistant

# Create virtual environment
uv venv
source .venv/bin/activate  # Linux/macOS
# .venv\Scripts\activate   # Windows

# Install dependencies
uv pip install -e .

# Install WhatsApp dependencies (optional)
cd whatsapp && npm install && cd ..
```

### 2. Configure Environment

```bash
cp .env.example .env
# Edit .env to configure Gmail, WhatsApp, LinkedIn settings
```

### 3. Initialize Vault

```bash
# Bronze Tier (basic)
pai init-vault

# Silver Tier (full features)
pai init-silver
```

### 4. Start Watchers

```bash
# File watcher only
pai watch

# Multiple watchers
pai watch --watchers file,gmail,whatsapp

# With scheduler
pai watch --watchers file,gmail --scheduler
```

### 5. Process Tasks with Claude Code

```bash
# Via MCP Server (recommended)
pai mcp-server

# Or invoke Claude Code directly
claude --cwd=personal-ai-assistant-vault "Process pending tasks"
```

## Silver Tier Features

### Gmail Watcher

Automatically converts matching emails into tasks.

```bash
# Authenticate with Gmail
pai gmail auth

# Test connection
pai gmail test --fetch

# Start watcher
pai gmail watch

# Check status
pai gmail status
```

Configure filters in `.env`:
```env
GMAIL_FILTERS={"from_addresses": ["boss@company.com"], "subject_contains": ["urgent", "action"]}
```

### WhatsApp Watcher

Converts messages from specific chats into tasks.

```bash
# Authenticate (scan QR code)
pai whatsapp auth

# Start watcher
pai whatsapp watch

# Check status
pai whatsapp status
```

Configure monitored chats in `.env`:
```env
WHATSAPP_MONITORED_CHATS=["Family Group", "Work Team"]
```

### Approval Workflow

Sensitive actions require human approval before execution.

```bash
# List pending approvals
pai approvals list

# Show details
pai approvals show <approval_id>

# Approve
pai approve <approval_id>

# Reject
pai reject <approval_id> --reason "Not needed"
```

Actions requiring approval:
- `send_email` - Sending emails
- `post_linkedin` - LinkedIn posts
- `external_api` - External API calls
- `modify_config` - Configuration changes

### LinkedIn Posting

Create LinkedIn posts with approval workflow.

```bash
# Authenticate
pai linkedin auth

# Test connection
pai linkedin test

# Create draft post (requires approval)
pai linkedin draft "Your post content here"

# Revoke credentials
pai linkedin revoke
```

### MCP Server

Claude Desktop/Code integration via Model Context Protocol.

```bash
# Start MCP server (stdio)
pai mcp-server

# Start with SSE transport
pai mcp-server --transport sse --port 3000
```

Configure Claude Code `mcp.json`:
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

Available MCP tools:
- `list_tasks` - List tasks in a folder
- `read_task` - Read task details
- `update_task` - Update task metadata
- `move_task` - Move task between folders
- `update_dashboard` - Refresh dashboard
- `list_pending_approvals` - Show approval queue
- `get_vault_state` - Get vault statistics

### Task Scheduler

Automated scheduled jobs.

```bash
# Start scheduler
pai scheduler start

# List jobs
pai scheduler list

# Run job immediately
pai scheduler run dashboard_refresh

# Check status
pai scheduler status
```

Default scheduled jobs:
- Dashboard refresh (hourly)
- Expired approval check (every 15 min)
- Approval reminder (daily at 9 AM)
- Watcher health check (every 30 min)

## Vault Structure

```
personal-ai-assistant-vault/
├── Inbox/                  # Drop files here for processing
│   └── media/              # WhatsApp media attachments
├── Needs_Action/           # Pending tasks
├── Pending_Approval/       # Actions awaiting approval
├── Done/                   # Completed tasks
├── Plans/                  # Execution plans
├── Skills/                 # Agent Skill definitions
│   ├── task-processor.md
│   ├── email-processor.md
│   ├── linkedin-poster.md
│   └── task-planner.md
├── Logs/
│   ├── audit/              # Audit trail
│   └── watcher-state/      # Watcher checkpoints
├── Dashboard.md            # System status overview
└── Company_Handbook.md     # AI behavior rules
```

## CLI Commands

```bash
# Vault management
pai init-vault              # Initialize Bronze Tier
pai init-silver             # Initialize Silver Tier
pai dashboard               # Refresh dashboard

# Watchers
pai watch                   # Start file watcher
pai watch -w file,gmail     # Multiple watchers
pai watch -s                # Include scheduler

# Gmail
pai gmail auth              # Authenticate
pai gmail test              # Test connection
pai gmail watch             # Start watcher
pai gmail status            # Show status

# WhatsApp
pai whatsapp auth           # Authenticate (QR)
pai whatsapp watch          # Start watcher
pai whatsapp status         # Show status

# Approvals
pai approvals list          # List pending
pai approvals show <id>     # Show details
pai approve <id>            # Approve
pai reject <id> -r "reason" # Reject

# LinkedIn
pai linkedin auth           # Authenticate
pai linkedin test           # Test connection
pai linkedin draft "text"   # Create draft
pai linkedin status         # Show status
pai linkedin revoke         # Remove credentials

# Scheduler
pai scheduler start         # Start scheduler
pai scheduler list          # List jobs
pai scheduler run <job_id>  # Run job now
pai scheduler status        # Show status

# MCP Server
pai mcp-server              # Start (stdio)
pai mcp-server -t sse -p 3000  # SSE on port 3000
```

## Configuration

Environment variables (`.env`):

### Core Settings
| Variable | Default | Description |
|----------|---------|-------------|
| VAULT_PATH | ./personal-ai-assistant-vault | Path to vault |
| LOG_LEVEL | INFO | DEBUG, INFO, WARNING, ERROR |
| WATCH_INTERVAL | 1.0 | Polling interval (seconds) |
| MAX_FILE_SIZE | 104857600 | Max file size (100MB) |

### Gmail Settings
| Variable | Default | Description |
|----------|---------|-------------|
| GMAIL_CLIENT_ID | - | OAuth2 client ID |
| GMAIL_CLIENT_SECRET | - | OAuth2 client secret |
| GMAIL_POLL_INTERVAL | 60 | Poll interval (seconds) |
| GMAIL_FILTERS | {} | JSON filter config |

### WhatsApp Settings
| Variable | Default | Description |
|----------|---------|-------------|
| WHATSAPP_MONITORED_CHATS | [] | List of chat names |

### LinkedIn Settings
| Variable | Default | Description |
|----------|---------|-------------|
| LINKEDIN_RATE_LIMIT | 3600 | Seconds between posts |

### Approval Settings
| Variable | Default | Description |
|----------|---------|-------------|
| APPROVAL_DEFAULT_TIMEOUT | 24 | Hours until expiration |

## Troubleshooting

### Gmail 403 Error

```bash
# Re-authenticate
pai gmail auth --force

# Check OAuth consent screen includes required scopes
# gmail.readonly, gmail.modify, gmail.labels
```

### WhatsApp Session Lost

```bash
# Re-authenticate (scan new QR code)
pai whatsapp auth

# Check Node.js version
node --version  # Should be 18+

# Clear session and retry
rm -rf whatsapp/.wwebjs_auth
pai whatsapp auth
```

### MCP Connection Issues

```bash
# Test MCP server
pai mcp-server

# Check Claude Code logs
# Verify mcp.json path is correct

# Try SSE transport
pai mcp-server --transport sse --port 3000
```

### Approval Not Working

```bash
# Check pending approvals
pai approvals list

# Verify action is registered
# Check Logs/audit/ for errors
```

### Watcher Not Creating Tasks

```bash
# Check watcher status
pai gmail status
pai whatsapp status

# Check checkpoint files
cat personal-ai-assistant-vault/Logs/watcher-state/*.yaml

# Review watcher logs
cat personal-ai-assistant-vault/Logs/watcher.log
```

## Development

```bash
# Install dev dependencies
uv pip install -e ".[dev]"

# Run tests
pytest

# Run specific tests
pytest tests/unit/test_approval.py -v

# Lint code
ruff check src/

# Format code
ruff format src/
```

## License

MIT
