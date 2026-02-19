# Research: Silver Tier Expansion

**Feature**: 002-silver-tier-expansion
**Date**: 2026-02-18

## Research Summary

This document captures technical decisions and research findings for Silver Tier implementation.

---

## R-001: Gmail API Integration

### Decision
Use `google-api-python-client` with `google-auth-oauthlib` for Gmail integration.

### Rationale
- Official Google library with comprehensive documentation
- Built-in OAuth2 token refresh mechanism
- Supports all Gmail features: read, label, archive
- Rate limiting guidance provided
- Active maintenance and security updates

### Alternatives Considered

| Option | Pros | Cons | Rejected Because |
|--------|------|------|------------------|
| IMAP (imaplib) | Built-in Python, no OAuth needed | No labels, limited features, basic auth deprecated | Gmail disables basic auth |
| Gmail MCP Server (Node.js) | Pre-built | Node.js dependency, less control | Inconsistent with Python codebase |
| Third-party (yagmail) | Simpler API | Limited features, maintenance risk | No labeling, less reliable |

### Implementation Notes
- OAuth2 scopes needed: `gmail.readonly`, `gmail.modify` (for labels)
- Token storage: Use keyring for refresh_token, memory for access_token
- Polling interval: 60 seconds default (configurable)
- Rate limit: Gmail API allows 250 quota units/user/second

### References
- [Gmail API Python Quickstart](https://developers.google.com/gmail/api/quickstart/python)
- [OAuth2 Scopes](https://developers.google.com/gmail/api/auth/scopes)

---

## R-002: WhatsApp Web Integration

### Decision
Use `whatsapp-web.js` (Node.js) via Python subprocess for WhatsApp monitoring.

### Rationale
- Most mature and stable WhatsApp Web automation library
- Handles session persistence (LocalAuth strategy)
- Supports message events, media downloads
- Large community (40k+ GitHub stars)
- Regular updates for WhatsApp Web changes

### Alternatives Considered

| Option | Pros | Cons | Rejected Because |
|--------|------|------|------------------|
| Playwright (direct) | Pure Python | Flaky, session management complex | Breaks on WhatsApp Web updates |
| Baileys | TypeScript, lightweight | Less maintained, complex setup | Stability concerns |
| WhatsApp Business API | Official, reliable | Requires business account, approval | Overkill for personal use |
| Selenium | Well-known | Slow, detection risk | WhatsApp blocks automation |

### Implementation Notes
- Node.js subprocess managed by Python (subprocess.Popen)
- Communication via stdio JSON messages
- Session stored in `./wwebjs_auth/` directory
- QR code displayed in terminal for authentication
- Monitored chats configured via YAML

### References
- [whatsapp-web.js Documentation](https://wwebjs.dev/)
- [LocalAuth Strategy](https://wwebjs.dev/guide/authentication.html)

---

## R-003: MCP Server Implementation

### Decision
Build custom Python MCP server using official `mcp` SDK.

### Rationale
- Direct integration with existing vault.py functions
- Full control over tool definitions and behavior
- Consistent Python codebase (no Node.js for core)
- MCP SDK is officially supported by Anthropic

### Alternatives Considered

| Option | Pros | Cons | Rejected Because |
|--------|------|------|------------------|
| @modelcontextprotocol/server-gmail | Pre-built | Node.js only, Gmail-specific | Limited scope, language mismatch |
| FastMCP (Python) | Simplified API | Less flexibility | Need custom tool handlers |
| Custom JSON-RPC | Full control | No MCP compliance | Reinventing wheel |

### Implementation Notes
- MCP SDK: `pip install mcp`
- Server runs on stdio (default) or SSE transport
- Tools expose vault operations: list_tasks, read_task, update_task, move_task, update_dashboard
- Configuration via Claude Code MCP settings

### Tool Definitions

```python
@server.tool()
async def list_tasks(folder: str = "Needs_Action") -> list[dict]:
    """List all tasks in specified folder."""

@server.tool()
async def read_task(task_id: str) -> dict:
    """Read full task content including YAML frontmatter."""

@server.tool()
async def update_task(task_id: str, updates: dict) -> bool:
    """Update task fields (status, result_summary, etc)."""

@server.tool()
async def move_task(task_id: str, destination: str) -> bool:
    """Move task to specified folder (Done, Pending_Approval)."""

@server.tool()
async def update_dashboard() -> bool:
    """Refresh Dashboard.md with current vault state."""
```

### References
- [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk)
- [Claude Code MCP Configuration](https://docs.anthropic.com/claude-code/mcp)

---

## R-004: Secure Credential Storage

### Decision
Use `keyring` library for OS-level secure storage.

### Rationale
- Cross-platform (Windows Credential Manager, macOS Keychain, Linux SecretService)
- No plaintext credentials on disk
- Standard Python library with good maintenance
- Easy API: keyring.set_password(), keyring.get_password()

### Alternatives Considered

| Option | Pros | Cons | Rejected Because |
|--------|------|------|------------------|
| Plain .env file | Simple | Plaintext, git leak risk | Security violation |
| cryptography + file | Full control | Key management burden | Complexity |
| python-dotenv encrypted | Familiar API | Not truly encrypted | Still vulnerable |
| HashiCorp Vault | Enterprise-grade | Overkill, requires server | Over-engineering |

### Implementation Notes
- Service name: `personal-ai-assistant`
- Store: access_token, refresh_token per service (gmail, linkedin)
- Fallback: encrypted file with machine-specific key if keyring unavailable
- Token refresh: automatic on 401 response

### References
- [keyring Documentation](https://keyring.readthedocs.io/)

---

## R-005: LinkedIn Posting Integration

### Decision
Use `linkedin-api` (unofficial) with browser session authentication.

### Rationale
- LinkedIn official API requires company approval for posting
- linkedin-api uses cookie-based auth (like browser)
- Supports posting text, images, articles
- Lower barrier to entry for personal accounts

### Alternatives Considered

| Option | Pros | Cons | Rejected Because |
|--------|------|------|------------------|
| Official LinkedIn API | Reliable, supported | Requires app approval, limited posting | Too restrictive |
| Playwright automation | Full control | Flaky, detection risk | LinkedIn blocks bots |
| Manual clipboard | Simple | Not automated | Defeats purpose |

### Implementation Notes
- Authentication: Username/password or session cookies
- Store credentials in keyring
- All posts require HITL approval
- Rate limit: Max 1 post per hour recommended
- Human-like delays: 2-5 second random delays

### References
- [linkedin-api GitHub](https://github.com/tomquirk/linkedin-api)

---

## R-006: Task Scheduler

### Decision
Use `APScheduler` with SQLite job store.

### Rationale
- Pure Python, no external services
- Persistent job store survives restarts
- Supports cron-like expressions
- Easy integration with asyncio

### Alternatives Considered

| Option | Pros | Cons | Rejected Because |
|--------|------|------|------------------|
| Windows Task Scheduler | Native, reliable | Windows only | Not cross-platform |
| Celery | Distributed, robust | Requires broker (Redis/RabbitMQ) | Overkill |
| schedule (Python) | Simple | No persistence | Jobs lost on restart |
| cron | Standard | Unix only | Not cross-platform |

### Implementation Notes
- Job store: SQLite file in vault/.scheduler/
- Scheduler runs in background thread
- Default jobs: Dashboard refresh (hourly), Pending approval reminder (daily)
- CLI: `pai scheduler start`, `pai scheduler add`, `pai scheduler list`

### References
- [APScheduler Documentation](https://apscheduler.readthedocs.io/)

---

## R-007: Approval Workflow Design

### Decision
File-based approval with folder watching.

### Rationale
- Consistent with vault-based architecture
- Human-readable state (Markdown files)
- Simple approval: move file to /Approved or /Done
- Works offline, no server required

### Workflow

```
1. Action requires approval
   └── Create approval file in /Pending_Approval/

2. User reviews in Obsidian
   └── Sees YAML metadata + action details

3. User approves/rejects via CLI
   ├── pai approve <task_id> → Move to /Needs_Action (for execution)
   └── pai reject <task_id> --reason "..." → Move to /Done with status=rejected

4. Orchestrator watches /Approved (optional)
   └── Executes approved external actions
   └── Logs result, moves to /Done
```

### Approval File Format

```yaml
---
id: approval-20260218-143052-a1b2
type: approval_request
action: send_email | post_linkedin | execute_task
created_at: 2026-02-18T14:30:52
expires_at: 2026-02-19T14:30:52
status: pending | approved | rejected | expired
approved_at: null
rejected_at: null
rejection_reason: null
---

## Action Details
[Description of what will be executed]

## Payload
[Email draft, LinkedIn post content, etc.]

## Risk Assessment
[Why approval is needed]
```

---

## R-008: Multi-Watcher Architecture

### Decision
Process-based isolation with shared queue.

### Rationale
- Each watcher runs in separate process (multiprocessing)
- Crash isolation: one watcher crash doesn't affect others
- Shared vault access via file system
- Central orchestrator coordinates

### Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    Main Process                          │
│  ┌───────────────────────────────────────────────────┐  │
│  │              Orchestrator (asyncio)               │  │
│  │  - Watches /Approved, /Needs_Action              │  │
│  │  - Coordinates watcher lifecycle                  │  │
│  │  - Manages MCP server                            │  │
│  └───────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────┘
         │              │              │              │
    ┌────▼────┐   ┌────▼────┐   ┌────▼────┐   ┌────▼────┐
    │  File   │   │  Gmail  │   │WhatsApp │   │ MCP     │
    │ Watcher │   │ Watcher │   │ Watcher │   │ Server  │
    │(process)│   │(process)│   │(process)│   │(process)│
    └────┬────┘   └────┬────┘   └────┬────┘   └────┬────┘
         │              │              │              │
         └──────────────┴──────────────┴──────────────┘
                              │
                    ┌─────────▼─────────┐
                    │   Obsidian Vault  │
                    │  (shared storage) │
                    └───────────────────┘
```

### Implementation Notes
- Use `multiprocessing.Process` for watchers
- Health checks via heartbeat files in /Logs/
- Graceful shutdown via signals
- CLI: `pai watch --watchers file,gmail,whatsapp`

---

## Dependencies Summary

### Python Packages (pyproject.toml additions)

```toml
[project.dependencies]
# Existing
watchdog = ">=3.0.0"
python-dotenv = ">=1.0.0"
pyyaml = ">=6.0"

# Silver Tier additions
google-api-python-client = ">=2.100.0"
google-auth-oauthlib = ">=1.1.0"
keyring = ">=24.0.0"
mcp = ">=0.1.0"
apscheduler = ">=3.10.0"
linkedin-api = ">=2.0.0"
```

### Node.js (for WhatsApp only)

```json
{
  "dependencies": {
    "whatsapp-web.js": "^1.23.0",
    "qrcode-terminal": "^0.12.0"
  }
}
```

---

## Open Questions (Resolved)

| Question | Resolution |
|----------|------------|
| Gmail API vs IMAP? | Gmail API - better features, OAuth2 |
| WhatsApp approach? | whatsapp-web.js via subprocess |
| MCP server language? | Python - consistent codebase |
| Credential storage? | keyring - OS-level security |
| LinkedIn posting? | linkedin-api with cookie auth |
| Scheduler? | APScheduler with SQLite |
| Multi-watcher isolation? | Process-based with shared vault |

All technical decisions have been resolved. Ready for data-model.md and contracts.
