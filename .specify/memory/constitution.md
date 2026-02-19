<!--
Sync Impact Report
==================
Version change: 0.0.0 → 1.0.0 (MAJOR: Initial constitution ratification)
Modified principles: N/A (initial creation)
Added sections:
  - Core Principles (6 principles)
  - Bronze Tier Constraints
  - Code Quality Standards
  - Governance
Removed sections: N/A
Templates requiring updates:
  - .specify/templates/plan-template.md: ✅ Compatible (Constitution Check section exists)
  - .specify/templates/spec-template.md: ✅ Compatible (requirements structure aligns)
  - .specify/templates/tasks-template.md: ✅ Compatible (phase structure supports principles)
Follow-up TODOs: None
-->

# Personal AI Assistant Constitution

## Core Principles

### I. Local-First Architecture

All data MUST remain on the local machine. Privacy is non-negotiable.

- External API calls are prohibited in Bronze tier
- No cloud storage or remote data transmission
- All state persists in human-readable Markdown within the Obsidian vault
- File system is the single source of truth

**Rationale**: Privacy-focused design ensures user data sovereignty and eliminates dependency on external services.

### II. Agent Skills Pattern

All AI functionality MUST be implemented as reusable Agent Skills.

- Every AI capability is encapsulated in a SKILL.md file
- Skills follow a consistent pattern: trigger, input, processing, output
- Skills are composable and independently testable
- No ad-hoc AI integrations outside the skill framework

**Rationale**: Standardized skills enable reproducibility, debugging, and incremental capability expansion.

### III. Human-Readable State

System state MUST be transparent and stored in Markdown files within the Obsidian vault.

- Dashboard.md provides system overview
- Company_Handbook.md contains operational knowledge
- Folder structure (/Inbox, /Needs_Action, /Done) represents workflow state
- Any user can understand system state by reading vault files

**Rationale**: Transparency enables debugging, auditing, and manual intervention when needed.

### IV. Safety by Design

No action executes without proper validation and logging.

- All Watcher activities MUST be logged
- All Claude Code operations MUST be logged
- Graceful degradation on failures (system continues operating)
- Comprehensive try-catch blocks with specific error types
- No silent failures allowed

**Rationale**: Safety ensures predictable behavior and enables post-hoc analysis of system actions.

### V. Incremental Automation

Start with Bronze tier foundation; build towards autonomous operation progressively.

- Bronze tier establishes core infrastructure only
- Each tier adds capabilities on proven foundation
- No feature creep beyond current tier scope
- Validate each tier before advancing

**Rationale**: Incremental approach reduces risk and ensures each layer is solid before adding complexity.

### VI. Simplicity Over Complexity

Prefer the smallest viable implementation. YAGNI (You Aren't Gonna Need It) applies.

- No abstractions without immediate need
- Direct file operations over elaborate frameworks
- Single watcher before multiple watchers
- Foundation first, then enhancement

**Rationale**: Complexity is the enemy of reliability. Bronze tier succeeds by doing less, well.

## Bronze Tier Constraints

**Scope**: Foundation level only. The following are explicitly OUT OF SCOPE:

| Feature | Tier | Status |
|---------|------|--------|
| Multiple watchers | Silver | NOT ALLOWED |
| MCP servers for external actions | Silver | NOT ALLOWED |
| Human-in-the-loop approval workflows | Silver | NOT ALLOWED |
| Ralph Wiggum continuous loop | Gold | NOT ALLOWED |
| Cross-domain integration | Gold | NOT ALLOWED |
| Cloud deployment | Platinum | NOT ALLOWED |

**Tech Stack**:
- Python 3.13+ (required)
- Obsidian for Markdown vault (required)
- Claude Code for AI processing (required)
- UV for Python project management (required)
- File system watcher OR Gmail watcher (choose ONE)

**Architecture Layers**:
- **Perception Layer**: Lightweight Python Watcher detects events
- **Memory Layer**: Obsidian vault stores state in human-readable Markdown
- **Reasoning Layer**: Claude Code processes tasks using Agent Skills

## Code Quality Standards

Every Python file MUST include:

1. **Module-level docstring** explaining purpose
2. **Type hints** for all function parameters and returns
3. **Exception handling** with specific error types (no bare `except:`)
4. **Logging statements** for debugging and audit trail
5. **Configuration via environment variables** or config files (no hardcoded values)

**Mandatory Patterns**:
- Use `pathlib.Path` instead of string paths
- Implement graceful shutdown handlers (SIGTERM/SIGINT)
- Follow BaseWatcher pattern for consistency
- Follow PEP 8 style guidelines
- Use descriptive variable names
- Add docstrings to all public functions

**Testing Requirements**:
- Code MUST be independently testable
- Error paths MUST be explicit and handled
- Integration points MUST be logged

## Governance

### Amendment Process

1. Propose change with rationale
2. Document impact on existing code
3. Update constitution version per semantic versioning
4. Update dependent templates if affected

### Versioning Policy

- **MAJOR**: Backward-incompatible principle changes or removals
- **MINOR**: New principles or materially expanded guidance
- **PATCH**: Clarifications, wording fixes, non-semantic refinements

### Compliance

- All code reviews MUST verify constitution compliance
- Violations MUST be documented and justified in Complexity Tracking
- Constitution supersedes all other development practices

### Success Criteria (Bronze Tier)

- [ ] Obsidian vault exists with Dashboard.md and Company_Handbook.md
- [ ] Folder structure (/Inbox, /Needs_Action, /Done) properly created
- [ ] One functional Watcher script running continuously
- [ ] Claude Code can read from and write to vault folders
- [ ] At least one Agent Skill (SKILL.md) demonstrating AI functionality
- [ ] All code follows constitution code quality standards
- [ ] System can detect changes and trigger Claude Code processing
- [ ] Documentation clear enough for reproduction

**Version**: 1.0.0 | **Ratified**: 2026-02-16 | **Last Amended**: 2026-02-16
