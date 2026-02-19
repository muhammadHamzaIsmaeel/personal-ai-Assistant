# Quickstart: Silver Tier Expansion

**Feature**: 002-silver-tier-expansion
**Date**: 2026-02-18

## Prerequisites

- Bronze Tier fully implemented and tested
- Python 3.13+
- UV package manager
- Node.js 18+ (for WhatsApp watcher only)
- Google Cloud account (for Gmail API)
- LinkedIn account (for LinkedIn posting)

---

## Installation

### 1. Install Python Dependencies

```bash
cd personal-ai-assistant
uv sync
```

New dependencies added to `pyproject.toml`:
- google-api-python-client
- google-auth-oauthlib
- keyring
- mcp
- apscheduler
- linkedin-api

### 2. Install Node.js Dependencies (WhatsApp only)

```bash
cd personal-ai-assistant
npm install
```

This installs:
- whatsapp-web.js
- qrcode-terminal

---

## Gmail Setup

### 1. Create Google Cloud Project

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project: "Personal AI Assistant"
3. Enable the Gmail API:
   - Navigate to "APIs & Services" → "Library"
   - Search for "Gmail API"
   - Click "Enable"

### 2. Create OAuth Credentials

1. Go to "APIs & Services" → "Credentials"
2. Click "Create Credentials" → "OAuth client ID"
3. Configure consent screen if prompted:
   - User Type: External
   - App name: "Personal AI Assistant"
   - Scopes: `gmail.readonly`, `gmail.modify`
4. Application type: "Desktop app"
5. Download JSON and save as `credentials/gmail_credentials.json`

### 3. Authenticate

```bash
uv run pai gmail auth
```

This will:
1. Open browser for Google login
2. Request permissions for Gmail access
3. Store tokens securely in keyring

---

## WhatsApp Setup

### 1. Initialize WhatsApp Session

```bash
uv run pai whatsapp auth
```

This will:
1. Display QR code in terminal
2. Open WhatsApp on your phone
3. Go to Settings → Linked Devices → Link a Device
4. Scan the QR code

### 2. Configure Monitored Chats

Edit `.env`:
```env
WHATSAPP_MONITORED_CHATS=Family,Work Group,Important Client
```

Or create `config/whatsapp.yaml`:
```yaml
monitored_chats:
  - name: "Family"
    keywords: ["urgent", "help"]
  - name: "Work Group"
    keywords: ["invoice", "payment", "deadline"]
```

---

## MCP Server Setup

### 1. Configure Claude Code

Add to `~/.claude-code/mcp.json`:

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

### 2. Test Connection

```bash
# Start MCP server manually
uv run pai mcp-server

# In another terminal, test with Claude Code
claude "Use the personal-ai-assistant MCP to list tasks"
```

---

## LinkedIn Setup

### 1. Authenticate

```bash
uv run pai linkedin auth
```

Enter your LinkedIn credentials when prompted. Credentials are stored securely in keyring.

### 2. Test Connection

```bash
uv run pai linkedin test
```

---

## Initialize Silver Tier Vault

```bash
uv run pai init-vault --tier silver
```

This creates new folders:
- `/Pending_Approval/`
- `/Plans/`
- `/Logs/audit/`
- `/Logs/watcher-state/`

And new skills:
- `/Skills/email-processor.md`
- `/Skills/linkedin-poster.md`
- `/Skills/task-planner.md`

---

## Running Watchers

### Single Watcher

```bash
# File watcher only
uv run pai watch --watcher file

# Gmail watcher only
uv run pai watch --watcher gmail

# WhatsApp watcher only
uv run pai watch --watcher whatsapp
```

### Multiple Watchers

```bash
# All watchers
uv run pai watch --watchers file,gmail,whatsapp

# File and Gmail only
uv run pai watch --watchers file,gmail
```

### With MCP Server

```bash
# Start watchers and MCP server together
uv run pai start --with-mcp

# Or run MCP server separately
uv run pai mcp-server &
uv run pai watch --watchers file,gmail
```

---

## Approval Workflow

### View Pending Approvals

```bash
uv run pai approvals list
```

### Approve an Action

```bash
uv run pai approve approval-20260218-143052-a1b2
```

### Reject an Action

```bash
uv run pai reject approval-20260218-143052-a1b2 --reason "Needs revision"
```

---

## Scheduler Setup

### Start Scheduler

```bash
uv run pai scheduler start
```

### View Scheduled Jobs

```bash
uv run pai scheduler list
```

### Add Custom Job

```bash
# Daily dashboard refresh at 8 AM
uv run pai scheduler add --name "morning-dashboard" --cron "0 8 * * *" --task "update_dashboard"
```

---

## Configuration

### Environment Variables (.env)

```env
# Existing (Bronze Tier)
VAULT_PATH=./personal-ai-assistant-vault
LOG_LEVEL=INFO

# Silver Tier additions
GMAIL_CREDENTIALS_PATH=./credentials/gmail_credentials.json
GMAIL_POLL_INTERVAL=60
GMAIL_PROCESSED_LABEL=AI-Processed

WHATSAPP_SESSION_PATH=./.wwebjs_auth
WHATSAPP_MONITORED_CHATS=Family,Work

MCP_SERVER_PORT=3000
MCP_TRANSPORT=stdio

LINKEDIN_RATE_LIMIT=3600

APPROVAL_TIMEOUT_HOURS=24
APPROVAL_REMINDER_HOURS=12

SCHEDULER_DB_PATH=./.scheduler/jobs.db
```

---

## Testing the Setup

### 1. Test Gmail Flow

```bash
# Send yourself an email matching your filter
# Wait for poll interval (60 seconds)
# Check for new task
uv run pai tasks list --folder Needs_Action
```

### 2. Test Approval Workflow

```bash
# Create a test LinkedIn post task
uv run pai linkedin draft "Test post content"

# Check pending approvals
uv run pai approvals list

# Approve or reject
uv run pai approve <approval_id>
```

### 3. Test MCP Integration

```bash
# In Claude Code
claude "Use the personal-ai-assistant MCP to:
1. List all pending tasks
2. Read the most recent task
3. Update the dashboard"
```

---

## Troubleshooting

### Gmail API 403 Error

```bash
# Re-authenticate
uv run pai gmail auth --force
```

### WhatsApp Session Expired

```bash
# Clear and re-authenticate
uv run pai whatsapp auth --clear
```

### MCP Server Not Responding

```bash
# Check server status
uv run pai mcp-server --health

# Restart server
uv run pai mcp-server --restart
```

### Approval Stuck in Pending

```bash
# Check expiration
uv run pai approvals show <approval_id>

# Force expire if needed
uv run pai approvals expire <approval_id>
```

---

## Next Steps

1. Configure email filters for your use case
2. Set up approval rules in Company_Handbook.md
3. Create custom Agent Skills
4. Configure scheduled jobs
5. Test end-to-end workflows

See full documentation in README.md (Silver Tier section).
