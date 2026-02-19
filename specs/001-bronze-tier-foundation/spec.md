# Feature Specification: Personal AI Assistant - Bronze Tier Foundation

**Feature Branch**: `001-bronze-tier-foundation`
**Created**: 2026-02-16
**Status**: Draft
**Input**: User description: "Personal AI Assistant - Bronze Tier Foundation"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Vault Setup and Structure (Priority: P1)

As a developer, I want to initialize an Obsidian vault with the required folder structure so that I have a foundation for storing AI assistant state and tasks.

**Why this priority**: Without the vault structure, no other functionality can operate. This is the foundational memory layer that all other components depend on.

**Independent Test**: Can be fully tested by opening the vault in Obsidian and verifying all folders and core files exist. Delivers immediate value as a working knowledge base.

**Acceptance Scenarios**:

1. **Given** a fresh project setup, **When** I run the initialization script, **Then** a vault directory is created with /Inbox, /Needs_Action, /Done, /Skills, and /Logs folders
2. **Given** the vault is initialized, **When** I open it in Obsidian, **Then** Dashboard.md displays a summary view with sections for pending and completed tasks
3. **Given** the vault is initialized, **When** I read Company_Handbook.md, **Then** it contains at least 3 behavior rules that govern AI assistant actions

---

### User Story 2 - File System Watcher Detection (Priority: P2)

As a developer, I want a Python watcher script that monitors a folder for new files so that the system can detect events requiring AI processing.

**Why this priority**: The watcher is the perception layer that triggers all automation. Without it, the system cannot respond to events.

**Independent Test**: Can be fully tested by dropping a file into the monitored folder and verifying an action file appears in /Needs_Action. Delivers value as an automated event detection system.

**Acceptance Scenarios**:

1. **Given** the watcher is running, **When** a new file is dropped in the /Inbox folder, **Then** the watcher creates a corresponding .md file in /Needs_Action within 5 seconds
2. **Given** the watcher is running, **When** a file is dropped that matches ignore patterns (e.g., .DS_Store, .gitkeep), **Then** no action file is created
3. **Given** the watcher is running and encounters a transient error, **When** the error resolves, **Then** the watcher resumes operation without manual restart
4. **Given** the watcher has been running for 1 hour, **When** I check the process, **Then** it is still running without crashes or memory leaks

---

### User Story 3 - Claude Code Integration (Priority: P3)

As a developer, I want Claude Code to read tasks from /Needs_Action and write results to the vault so that AI processing can occur on detected events.

**Why this priority**: This connects the perception layer to the reasoning layer. Without this, detected events cannot be processed.

**Independent Test**: Can be fully tested by placing a task file in /Needs_Action, triggering Claude Code, and verifying output appears in the vault. Delivers value as AI-powered task processing.

**Acceptance Scenarios**:

1. **Given** a task file exists in /Needs_Action, **When** Claude Code is triggered, **Then** it can read the task file contents
2. **Given** Claude Code has processed a task, **When** it generates a response, **Then** it writes the result to an appropriate location in the vault
3. **Given** a task is successfully processed, **When** the workflow completes, **Then** the task file is moved from /Needs_Action to /Done
4. **Given** Claude Code is processing, **When** it encounters an error, **Then** the error is logged to /Logs with timestamp and context

---

### User Story 4 - Agent Skill Definition (Priority: P4)

As a developer, I want to create reusable Agent Skills as SKILL.md files so that AI functionality is modular and composable.

**Why this priority**: Skills enable reusability and standardization of AI behavior. This pattern supports future expansion.

**Independent Test**: Can be fully tested by creating a SKILL.md file and verifying Claude Code can use it to process a task. Delivers value as a reusable AI capability template.

**Acceptance Scenarios**:

1. **Given** the /Skills folder exists, **When** I create a new SKILL.md file following the pattern, **Then** it contains trigger conditions, input format, processing steps, and output format
2. **Given** a SKILL.md file exists, **When** Claude Code processes a matching task, **Then** it follows the skill's defined behavior
3. **Given** multiple skills exist, **When** a task matches a skill's trigger, **Then** the correct skill is applied based on the trigger conditions

---

### User Story 5 - Dashboard Updates (Priority: P5)

As a developer, I want Dashboard.md to reflect the current state of the system so that I can monitor assistant activity at a glance.

**Why this priority**: Observability is essential for debugging and trust. The dashboard provides human-readable system state.

**Independent Test**: Can be fully tested by processing tasks and verifying Dashboard.md counts update correctly. Delivers value as a monitoring interface.

**Acceptance Scenarios**:

1. **Given** the vault is operational, **When** a new task is added to /Needs_Action, **Then** Dashboard.md shows an updated pending count
2. **Given** a task is moved to /Done, **When** I view Dashboard.md, **Then** the completed count increases and pending count decreases
3. **Given** tasks have been processed today, **When** I view Dashboard.md, **Then** it shows recent activity with timestamps

---

### Edge Cases

- What happens when the Watcher is started but the vault folders don't exist? System MUST create missing folders or fail with clear error message.
- What happens when a very large file (>100MB) is dropped in /Inbox? System MUST skip the file and log a warning rather than crash.
- What happens when /Needs_Action contains malformed .md files? Claude Code MUST log the error and skip the file without stopping processing of other files.
- What happens when the disk is full? Watcher MUST detect write failures and log the condition without crashing.
- What happens when the watcher receives SIGTERM? System MUST perform graceful shutdown, completing any in-progress operations.

## Requirements *(mandatory)*

### Functional Requirements

**Vault Structure**

- **FR-001**: System MUST create an Obsidian vault with folders: /Inbox, /Needs_Action, /Done, /Skills, /Logs
- **FR-002**: System MUST create Dashboard.md with sections for pending tasks, completed tasks, and recent activity
- **FR-003**: System MUST create Company_Handbook.md with at least 3 behavior rules for the AI assistant
- **FR-004**: All vault files MUST be plain Markdown compatible with Obsidian and git

**Watcher Functionality**

- **FR-005**: System MUST provide a File System Watcher that monitors the /Inbox folder for new files
- **FR-006**: Watcher MUST create an action .md file in /Needs_Action when a new file is detected
- **FR-007**: Watcher MUST ignore system files (.DS_Store, .gitkeep, Thumbs.db, desktop.ini)
- **FR-008**: Watcher MUST run continuously without manual intervention for 24+ hours
- **FR-009**: Watcher MUST retry on transient failures (network, file system) up to 3 times with exponential backoff
- **FR-010**: Watcher MUST implement graceful shutdown on SIGTERM/SIGINT signals

**Claude Code Integration**

- **FR-011**: System MUST enable Claude Code to read files from vault directories
- **FR-012**: System MUST enable Claude Code to write files to vault directories
- **FR-013**: System MUST provide a trigger mechanism to invoke Claude Code for pending tasks
- **FR-014**: Processed tasks MUST be moved from /Needs_Action to /Done upon completion

**Agent Skills**

- **FR-015**: System MUST support Agent Skills defined as SKILL.md files in /Skills folder
- **FR-016**: Each SKILL.md MUST define: trigger conditions, input format, processing instructions, output format
- **FR-017**: System MUST include at least one example Agent Skill demonstrating the pattern

**Logging and Configuration**

- **FR-018**: All watcher activities MUST be logged to /Logs with timestamps
- **FR-019**: All configuration MUST be via environment variables or config files (no hardcoded values)
- **FR-020**: Sensitive data (API keys, tokens) MUST be stored in .env file excluded from version control
- **FR-021**: System MUST provide README.md with complete setup instructions

### Key Entities

- **Task**: Represents work to be processed. Attributes: unique ID, source (file path or trigger), status (pending/processing/done), created timestamp, processed timestamp, result summary
- **Agent Skill**: Reusable AI capability definition. Attributes: name, trigger conditions, input schema, processing instructions, output format, example usage
- **Vault State**: Overall system state. Attributes: pending task count, completed task count, last activity timestamp, watcher status
- **Log Entry**: Audit record. Attributes: timestamp, level (INFO/WARN/ERROR), component (watcher/claude/skill), message, context data

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Vault folder structure is fully created with all 5 required folders and 2 core files within first run
- **SC-002**: Watcher runs continuously for 24+ hours without crashes or manual intervention
- **SC-003**: Watcher detects and creates action files for new files within 5 seconds of file drop
- **SC-004**: Claude Code can successfully read from and write to all vault folders
- **SC-005**: At least one Agent Skill (SKILL.md) exists and follows the defined pattern
- **SC-006**: Dashboard.md accurately reflects pending and completed task counts
- **SC-007**: Company_Handbook.md contains at least 3 behavior rules
- **SC-008**: No secrets or hardcoded configuration values exist in committed code
- **SC-009**: All code has type hints, docstrings, and proper error handling
- **SC-010**: README.md provides complete setup instructions that enable reproduction from scratch
- **SC-011**: System logs all significant events with timestamps and context

## Assumptions

- User has Python 3.13+ installed and available in PATH
- User has UV package manager installed for Python project management
- User has Obsidian application installed (for viewing vault, not required for system operation)
- User has Claude Code CLI installed and authenticated
- Local file system has sufficient permissions for file operations
- System runs on Windows (WSL), macOS, or Linux
- Watcher monitors local file system only (no network shares)

## Constraints

- **Scope**: Bronze Tier only - no Silver/Gold/Platinum features
- **Single Watcher**: Only ONE watcher type (File System) - no Gmail or multiple watchers
- **No MCP Servers**: External action execution via MCP is out of scope
- **No Approval Workflows**: Human-in-the-loop approval is out of scope
- **No Autonomous Loops**: Ralph Wiggum continuous processing loop is out of scope
- **Local Only**: No cloud deployment or remote execution

## Out of Scope

- Multiple simultaneous watchers (Silver tier)
- Gmail/email integration (Silver tier alternative)
- MCP servers for external actions (Silver tier)
- Human-in-the-loop approval workflows (Silver tier)
- Ralph Wiggum autonomous processing loop (Gold tier)
- WhatsApp/social media integration (Gold tier)
- Odoo accounting integration (Gold tier)
- Cloud deployment (Platinum tier)
