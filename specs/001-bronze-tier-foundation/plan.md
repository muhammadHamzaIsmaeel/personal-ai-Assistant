# Implementation Plan: Personal AI Assistant - Bronze Tier Foundation

**Branch**: `001-bronze-tier-foundation` | **Date**: 2026-02-16 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/001-bronze-tier-foundation/spec.md`

## Summary

Build a minimal viable local AI assistant that uses a File System Watcher (perception layer) to detect events, stores state in an Obsidian vault (memory layer), and processes tasks via Claude Code using Agent Skills (reasoning layer). Bronze tier focuses on foundation only: one watcher, one vault, basic skills pattern.

## Technical Context

**Language/Version**: Python 3.13+
**Primary Dependencies**: watchdog (file system events), python-dotenv (env config)
**Storage**: Local file system (Obsidian vault as Markdown files)
**Testing**: pytest for unit/integration tests
**Target Platform**: Windows (WSL), macOS, Linux - local execution only
**Project Type**: Single project with vault as sibling directory
**Performance Goals**: File detection within 5 seconds, 24+ hour continuous operation
**Constraints**: <100MB memory, local-only, no external APIs
**Scale/Scope**: Single user, single watcher, ~100 tasks/day capacity

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Status | Evidence |
|-----------|--------|----------|
| I. Local-First Architecture | ✅ PASS | All data in local Obsidian vault, no external APIs |
| II. Agent Skills Pattern | ✅ PASS | SKILL.md files in /Skills folder, no ad-hoc integrations |
| III. Human-Readable State | ✅ PASS | Dashboard.md, Company_Handbook.md, folder-based workflow |
| IV. Safety by Design | ✅ PASS | All operations logged to /Logs, graceful shutdown handlers |
| V. Incremental Automation | ✅ PASS | Bronze tier only, no Silver/Gold features |
| VI. Simplicity Over Complexity | ✅ PASS | Single watcher, direct file ops, minimal dependencies |

**Code Quality Gates**:
- [ ] Module-level docstrings in all Python files
- [ ] Type hints for all function parameters and returns
- [ ] Exception handling with specific error types
- [ ] Logging statements for debugging
- [ ] Configuration via .env (no hardcoded values)
- [ ] pathlib.Path usage (no string paths)
- [ ] Graceful shutdown handlers (SIGTERM/SIGINT)
- [ ] PEP 8 compliance

## Project Structure

### Documentation (this feature)

```text
specs/001-bronze-tier-foundation/
├── plan.md              # This file
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/           # Phase 1 output (file format contracts)
└── tasks.md             # Phase 2 output (/sp.tasks command)
```

### Source Code (repository root)

```text
personal-ai-assistant/
├── src/
│   ├── __init__.py
│   ├── watchers/
│   │   ├── __init__.py
│   │   ├── base_watcher.py      # Abstract base class
│   │   └── file_watcher.py      # File system watcher implementation
│   ├── utils/
│   │   ├── __init__.py
│   │   ├── config.py            # Environment configuration
│   │   ├── logging_config.py    # Logging setup
│   │   └── vault.py             # Vault operations helper
│   └── cli/
│       ├── __init__.py
│       └── main.py              # Entry points
├── personal-ai-assistant-vault/  # Obsidian vault (memory layer)
│   ├── Inbox/                    # Drop files here for processing
│   ├── Needs_Action/             # Watcher writes action files here
│   ├── Done/                     # Completed tasks moved here
│   ├── Skills/                   # Agent Skill definitions
│   │   └── task-processor.md     # Example skill
│   ├── Logs/                     # Watcher and system logs
│   ├── Dashboard.md              # System overview
│   └── Company_Handbook.md       # AI behavior rules
├── tests/
│   ├── __init__.py
│   ├── unit/
│   │   ├── test_base_watcher.py
│   │   ├── test_file_watcher.py
│   │   └── test_vault.py
│   └── integration/
│       └── test_full_pipeline.py
├── .env.example                 # Template for secrets
├── .gitignore
├── pyproject.toml               # UV project config
└── README.md                    # Setup instructions
```

**Structure Decision**: Single project structure chosen per Principle VI (Simplicity). Vault (`personal-ai-assistant-vault/`) is a sibling directory to src/ to keep code and data separate while maintaining single-repo simplicity.

## Complexity Tracking

> No violations. Design adheres to all constitution principles.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| N/A | N/A | N/A |

---

## Phase 0: Research

### Decision 1: File System Watcher Library

**Decision**: Use `watchdog` library for file system monitoring

**Rationale**:
- Cross-platform support (Windows, macOS, Linux)
- Mature library with active maintenance
- Simple API that matches BaseWatcher pattern requirement
- Efficient OS-level event notification (inotify on Linux, FSEvents on macOS, ReadDirectoryChangesW on Windows)

**Alternatives considered**:
- `watchfiles` (Rust-based): Faster but less mature ecosystem
- `pyinotify` (Linux-only): Not cross-platform
- Polling-based: Resource inefficient for 24+ hour operation

### Decision 2: Configuration Management

**Decision**: Use `python-dotenv` for environment configuration

**Rationale**:
- Simple .env file format widely understood
- Easy to template with .env.example
- Integrates with os.environ seamlessly
- No external dependencies beyond single package

**Alternatives considered**:
- `pydantic-settings`: More powerful but adds complexity
- `configparser`: INI format less intuitive for secrets
- Pure os.environ: No default values or file loading

### Decision 3: Logging Strategy

**Decision**: Python standard `logging` module with RotatingFileHandler

**Rationale**:
- No external dependencies
- Built-in rotation prevents unbounded log growth
- Configurable levels (DEBUG/INFO/WARN/ERROR)
- Outputs to both console and /personal-ai-assistant-vault/Logs/

**Alternatives considered**:
- `structlog`: More features but overkill for Bronze tier
- `loguru`: Nice API but adds dependency
- Print statements: Not auditable or configurable

### Decision 4: Action File Format

**Decision**: Markdown with YAML frontmatter

**Rationale**:
- Human-readable in Obsidian (Principle III)
- Structured metadata for processing
- Standard format understood by Claude Code
- Git-friendly for version control

**Format**:
```markdown
---
id: task-20260216-143052-a1b2
source: /vault/Inbox/document.pdf
status: pending
created: 2026-02-16T14:30:52
---

# Task: Process document.pdf

A new file was detected in the Inbox folder.

## File Details
- **Name**: document.pdf
- **Size**: 2.4 MB
- **Type**: application/pdf

## Requested Action
Process this file according to applicable Agent Skills.
```

### Decision 5: Trigger Mechanism

**Decision**: Manual Claude Code invocation (Bronze tier)

**Rationale**:
- Per Principle V (Incremental Automation), Bronze tier is foundation only
- Automated orchestration is Silver tier feature
- Manual invocation allows learning and debugging
- Clear separation between perception (Watcher) and reasoning (Claude)

**Usage**:
```bash
# User manually invokes when ready to process
claude --cwd=/path/to/vault "Process all pending tasks in /Needs_Action"
```

**Alternatives considered**:
- Cron-based trigger: Adds complexity, Silver tier
- Watcher subprocess spawn: Coupling violates separation
- File system polling by Claude: Inefficient

---

## Phase 1: Design

### Data Model

See [data-model.md](./data-model.md) for detailed entity definitions.

**Core Entities**:

1. **Task** - Work item detected by watcher
   - id: Unique identifier (timestamp + hash)
   - source: Original file path
   - status: pending | processing | done | error
   - created_at: ISO timestamp
   - processed_at: ISO timestamp (nullable)
   - result: Processing outcome summary

2. **AgentSkill** - Reusable AI capability
   - name: Skill identifier
   - trigger: Conditions that activate skill
   - input_format: Expected input structure
   - instructions: Processing guidance for Claude
   - output_format: Expected output structure

3. **VaultState** - System overview (Dashboard.md)
   - pending_count: Tasks in /Needs_Action
   - done_count: Tasks in /Done
   - last_activity: Most recent operation timestamp
   - watcher_status: running | stopped | error

4. **LogEntry** - Audit record
   - timestamp: ISO format
   - level: INFO | WARN | ERROR
   - component: watcher | claude | skill | vault
   - message: Description
   - context: Additional data (JSON)

### Contracts

See [contracts/](./contracts/) for file format specifications.

**File Contracts**:
- `action-file.md` - Task file format in /Needs_Action
- `skill-file.md` - Agent Skill definition format
- `dashboard-format.md` - Dashboard.md structure
- `log-format.md` - Log entry format

### Quickstart

See [quickstart.md](./quickstart.md) for setup and usage guide.

---

## Architecture Decisions

### ADR-001: File System Watcher Over Gmail

**Context**: Bronze tier allows ONE watcher type.

**Decision**: Implement File System Watcher.

**Rationale**:
- No OAuth setup required (simpler)
- Immediate testability (drop file → see result)
- No API rate limits or external dependencies
- Aligns with Principle I (Local-First)
- Gmail can be added in Silver tier

**Consequences**:
- Less "real-world" than email processing
- Requires manual file drops for testing
- Foundation is simpler and more reliable

### ADR-002: Manual Claude Code Trigger

**Context**: Need mechanism to process pending tasks.

**Decision**: User manually invokes Claude Code.

**Rationale**:
- Simplest possible integration
- User maintains control (Principle IV - Safety)
- Supports learning and debugging
- Automated orchestration deferred to Silver tier

**Consequences**:
- Not autonomous (expected for Bronze)
- User must remember to invoke
- Clear audit trail of when processing occurs

### ADR-003: Vault as Sibling Directory

**Context**: Where to place Obsidian vault relative to code.

**Decision**: `/personal-ai-assistant-vault` as sibling to `/src` in repo root.

**Rationale**:
- Single repository simplicity
- Clear separation of code and data
- Vault can be opened directly in Obsidian
- Easy to configure .gitignore for sensitive vault content

**Consequences**:
- Vault committed to repo (except /Logs, sensitive files)
- Must manage .gitignore carefully
- Paths are relative to repo root
