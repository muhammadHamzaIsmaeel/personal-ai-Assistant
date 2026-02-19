# Implementation Plan: Silver Tier Expansion

**Branch**: `002-silver-tier-expansion` | **Date**: 2026-02-18 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/002-silver-tier-expansion/spec.md`

## Summary

Expand the Personal AI Assistant with multi-watcher architecture (Gmail, WhatsApp), MCP server for Claude integration, human-in-the-loop approval workflow, LinkedIn posting skill, and task scheduler. Builds on Bronze Tier foundation while maintaining constitution compliance for Silver tier features.

## Technical Context

**Language/Version**: Python 3.13+ (consistent with Bronze Tier)
**Primary Dependencies**:
- google-api-python-client, google-auth-oauthlib (Gmail OAuth2)
- whatsapp-web.js via Node.js subprocess OR playwright for WhatsApp Web
- mcp (Model Context Protocol SDK)
- linkedin-api OR playwright for LinkedIn posting
- APScheduler for task scheduling
- Existing: watchdog, python-dotenv, pyyaml

**Storage**: Local file system (Obsidian vault) - Markdown files with YAML frontmatter
**Testing**: pytest with integration tests for each watcher
**Target Platform**: Windows (primary), Linux/macOS (secondary)
**Project Type**: Single project (extends Bronze Tier `src/` structure)
**Performance Goals**:
- Gmail polling: <60s detection latency
- WhatsApp: <30s message detection
- MCP server: <1s tool response time
- Approval workflow: Real-time file monitoring

**Constraints**:
- OAuth credentials must be encrypted at rest
- No cloud storage (local-first per constitution)
- All external API calls logged
- Approval required for external actions (posts, emails)

**Scale/Scope**: Single user, single account per service

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Silver Tier Status | Compliance |
|-----------|-------------------|------------|
| I. Local-First | External APIs allowed in Silver | COMPLIANT - API calls for Gmail/LinkedIn/WhatsApp are Silver tier features |
| II. Agent Skills | New skills: email-processor, linkedin-poster, task-planner | COMPLIANT - All AI via skills |
| III. Human-Readable | New folders: /Pending_Approval, /Approved, /Rejected | COMPLIANT - State in vault |
| IV. Safety by Design | Approval workflow, comprehensive logging | COMPLIANT - HITL prevents accidents |
| V. Incremental | Building on proven Bronze foundation | COMPLIANT - Bronze complete first |
| VI. Simplicity | Multiple watchers, MCP server add complexity | JUSTIFIED - Silver tier scope |

**Bronze Tier Constraints Table (Constitution lines 94-101)**:
- Multiple watchers: Silver tier - NOW ALLOWED
- MCP servers for external actions: Silver tier - NOW ALLOWED
- Human-in-the-loop approval workflows: Silver tier - NOW ALLOWED

**Gate Status**: PASS - All Silver tier features are within constitution scope.

## Project Structure

### Documentation (this feature)

```text
specs/002-silver-tier-expansion/
├── plan.md              # This file
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/           # Phase 1 output
│   ├── mcp-tools.md     # MCP tool definitions
│   ├── approval-format.md # Approval file format
│   └── email-task-format.md # Email task format
└── tasks.md             # Phase 2 output (/sp.tasks command)
```

### Source Code (repository root)

```text
src/
├── __init__.py
├── watchers/
│   ├── __init__.py
│   ├── base_watcher.py      # Existing
│   ├── file_watcher.py      # Existing
│   ├── gmail_watcher.py     # NEW: Gmail API watcher
│   └── whatsapp_watcher.py  # NEW: WhatsApp Web watcher
├── mcp/
│   ├── __init__.py          # NEW
│   ├── server.py            # NEW: MCP server implementation
│   └── tools.py             # NEW: MCP tool handlers
├── workflows/
│   ├── __init__.py          # NEW
│   ├── approval.py          # NEW: Approval workflow logic
│   └── orchestrator.py      # NEW: Watches approved actions
├── integrations/
│   ├── __init__.py          # NEW
│   ├── gmail_client.py      # NEW: Gmail API client
│   ├── linkedin_client.py   # NEW: LinkedIn posting client
│   └── credentials.py       # NEW: Secure credential storage
├── scheduler/
│   ├── __init__.py          # NEW
│   └── tasks.py             # NEW: Scheduled task definitions
├── utils/
│   ├── __init__.py
│   ├── config.py            # Existing - extend for new env vars
│   ├── logging_config.py    # Existing
│   └── vault.py             # Existing - extend for approval folders
└── cli/
    ├── __init__.py
    └── main.py              # Existing - add approve/reject/scheduler commands

personal-ai-assistant-vault/
├── Inbox/                   # Existing
├── Needs_Action/            # Existing
├── Done/                    # Existing
├── Skills/                  # Existing
│   ├── task-processor.md    # Existing
│   ├── email-processor.md   # NEW
│   ├── linkedin-poster.md   # NEW
│   └── task-planner.md      # NEW
├── Pending_Approval/        # NEW
├── Approved/                # NEW (optional - for orchestrator)
├── Rejected/                # NEW (optional - for audit)
├── Plans/                   # NEW - Claude-generated plans
├── Logs/                    # Existing
├── Dashboard.md             # Existing - extend for approval counts
└── Company_Handbook.md      # Existing - add approval rules

tests/
├── __init__.py
├── unit/
│   ├── test_gmail_watcher.py
│   ├── test_whatsapp_watcher.py
│   ├── test_mcp_tools.py
│   └── test_approval.py
├── integration/
│   ├── test_email_flow.py
│   ├── test_approval_flow.py
│   └── test_mcp_server.py
└── conftest.py
```

**Structure Decision**: Extends Bronze Tier single-project structure with new modules for watchers, MCP, workflows, integrations, and scheduler. Maintains separation of concerns.

## Complexity Tracking

| Addition | Why Needed | Simpler Alternative Rejected |
|----------|------------|------------------------------|
| Multiple watchers | Silver tier requirement per constitution | Single watcher insufficient for multi-channel monitoring |
| MCP server | Enables direct Claude integration | Manual file-based triggers too slow |
| Approval workflow | Safety requirement for external actions | Auto-execute risks unintended actions |
| Orchestrator | Executes approved actions automatically | Manual execution defeats automation purpose |

## Architecture Decisions

### AD-001: Gmail Integration Approach

**Decision**: Use official Google API Python client with OAuth2

**Rationale**:
- Official support and documentation
- Proper OAuth2 token refresh handling
- Rate limiting built-in
- Stable API with versioning

**Alternatives Rejected**:
- IMAP: Less feature-rich, no labeling support
- Third-party libraries: Maintenance risk

### AD-002: WhatsApp Integration Approach

**Decision**: Use whatsapp-web.js via Node.js subprocess with Python orchestration

**Rationale**:
- Most stable WhatsApp Web automation
- Large community support
- Session persistence
- Media handling

**Alternatives Rejected**:
- Playwright direct: More flaky, session management harder
- WhatsApp Business API: Requires business account, more complex setup
- Baileys: Less maintained

### AD-003: MCP Server Implementation

**Decision**: Build custom Python MCP server using official SDK

**Rationale**:
- Direct access to vault.py functions
- No Node.js dependency for core features
- Full control over tool definitions
- Consistent with Python codebase

**Alternatives Rejected**:
- @modelcontextprotocol/server-gmail: Node.js only, limited to Gmail
- Generic MCP proxy: Additional complexity

### AD-004: Credential Storage

**Decision**: Use keyring library for OS-level secure storage with encrypted fallback file

**Rationale**:
- OS keychain integration (Windows Credential Manager, macOS Keychain)
- No plaintext credentials on disk
- Standard Python library

**Alternatives Rejected**:
- Plain .env file: Insecure for OAuth tokens
- Custom encryption: Maintenance burden

### AD-005: Approval Workflow Design

**Decision**: File-based with folder watching (/Pending_Approval → /Done or /Needs_Action)

**Rationale**:
- Consistent with vault-based architecture
- Human-readable approval state
- Works offline
- Simple CLI for approve/reject

**Alternatives Rejected**:
- Database-based: Violates human-readable principle
- REST API: Over-engineering for single-user

### AD-006: Task Scheduler

**Decision**: APScheduler with persistent job store (SQLite)

**Rationale**:
- Python-native, no external dependencies
- Supports cron-like scheduling
- Persistent across restarts
- Easy integration with existing code

**Alternatives Rejected**:
- Windows Task Scheduler: Platform-specific
- Celery: Overkill for single-user
- Cron: Not cross-platform

## Risk Mitigation

| Risk | Impact | Mitigation |
|------|--------|------------|
| Gmail API quota exceeded | Tasks delayed | Rate limiting (1 req/5s), local caching |
| WhatsApp session expires | Watcher stops | Alert user, re-auth script, session backup |
| LinkedIn blocks automation | Posts fail | HITL approval, human-like delays, exponential backoff |
| MCP server crashes | Claude can't process | Watchdog restart, pending action queue |
| OAuth token theft | Security breach | Keyring storage, token refresh, audit logging |

## Implementation Phases

### Phase 1: Foundation Updates (Infrastructure)
- Extend vault.py for new folders (Pending_Approval, Approved, Rejected, Plans)
- Add approval-related fields to task format
- Update Dashboard.md template for approval counts
- Extend config.py for new environment variables
- Add keyring dependency for credential storage

### Phase 2: Gmail Watcher
- Implement OAuth2 flow with token persistence
- Create GmailWatcher class extending BaseWatcher
- Implement email-to-task conversion
- Add email labeling after processing
- Create email-processor.md skill

### Phase 3: MCP Server
- Implement MCP server using Python SDK
- Create tool handlers for vault operations
- Add server startup to CLI
- Test Claude Code integration

### Phase 4: Approval Workflow
- Implement approval file format
- Create approve/reject CLI commands
- Implement orchestrator for executing approved actions
- Add audit logging

### Phase 5: WhatsApp Watcher
- Set up whatsapp-web.js subprocess
- Implement WhatsAppWatcher class
- Handle QR code authentication
- Process messages and media

### Phase 6: LinkedIn Integration
- Implement LinkedIn OAuth2
- Create linkedin_client.py for posting
- Create linkedin-poster.md skill
- Integrate with approval workflow

### Phase 7: Task Scheduler
- Add APScheduler integration
- Create scheduled task definitions
- Add scheduler CLI commands
- Configure default schedules

### Phase 8: Testing & Documentation
- Integration tests for all workflows
- Update README.md with setup guides
- Create troubleshooting documentation
