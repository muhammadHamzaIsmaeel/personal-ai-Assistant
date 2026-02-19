# Feature Specification: Silver Tier Expansion - Personal AI Assistant

**Feature Branch**: `002-silver-tier-expansion`
**Created**: 2026-02-18
**Status**: Draft
**Input**: User description: "Silver Tier Expansion with Gmail Watcher, WhatsApp Watcher, MCP Server, Approval Workflow, and LinkedIn Posting Skill"

## Overview

The Silver Tier expands the Personal AI Assistant with additional event sources (Gmail, WhatsApp), native Claude integration via MCP server, an approval workflow for sensitive actions, and a LinkedIn posting skill. This builds on the Bronze Tier foundation.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Gmail Email to Task Conversion (Priority: P1)

As a user, I want emails matching specific filters to automatically become tasks in my vault so that I can process important emails through my AI assistant workflow.

**Why this priority**: Email is the most common communication channel; automating email-to-task conversion provides the highest immediate value and broadest applicability.

**Independent Test**: Configure Gmail watcher with a filter, send an email matching the filter, verify task file appears in `/Needs_Action/` with correct metadata.

**Acceptance Scenarios**:

1. **Given** Gmail watcher is running and configured with filter "from:boss@company.com", **When** an email from boss@company.com arrives, **Then** a task file is created in `/Needs_Action/` with sender, subject, and body excerpt.
2. **Given** Gmail watcher processes an email, **When** task creation succeeds, **Then** the email is labeled "processed" and optionally archived.
3. **Given** Gmail watcher is running, **When** an email does NOT match any configured filter, **Then** no task is created and email remains untouched.
4. **Given** Gmail watcher loses connection, **When** connection is restored, **Then** watcher resumes from last processed email without duplicates.

---

### User Story 2 - MCP Server for Claude Integration (Priority: P2)

As a user, I want Claude Desktop/Code to directly interact with my vault through MCP tools so that Claude can read, update, and manage tasks without manual file operations.

**Why this priority**: MCP server enables seamless Claude integration, making the entire system more powerful and reducing manual intervention. Critical for the assistant to be truly autonomous.

**Independent Test**: Start MCP server, connect Claude Code to it, use MCP tools to list tasks and verify correct response.

**Acceptance Scenarios**:

1. **Given** MCP server is running, **When** Claude invokes `list_tasks` tool, **Then** it receives a list of all pending tasks from `/Needs_Action/`.
2. **Given** MCP server is running and a task exists, **When** Claude invokes `read_task(task_id)`, **Then** it receives the full task content including YAML frontmatter.
3. **Given** MCP server is running and a task exists, **When** Claude invokes `update_task(task_id, status="done")`, **Then** the task file is updated with new status.
4. **Given** MCP server is running and a completed task exists, **When** Claude invokes `move_task(task_id, destination="Done")`, **Then** the task is moved to `/Done/` folder.
5. **Given** MCP server is running, **When** Claude invokes `update_dashboard()`, **Then** Dashboard.md is refreshed with current counts.

---

### User Story 3 - Approval Workflow for Sensitive Actions (Priority: P3)

As a user, I want tasks requiring human approval to go to a pending approval queue so that I can review and authorize sensitive actions before they execute.

**Why this priority**: Safety and control are essential before allowing automated actions that affect external systems. This prevents unintended posts, emails, or other external actions.

**Independent Test**: Create a task marked as requiring approval, verify it appears in `/Pending_Approval/`, approve it via CLI, verify it moves to `/Needs_Action/` for processing.

**Acceptance Scenarios**:

1. **Given** a task is created with `requires_approval: true`, **When** the watcher processes it, **Then** the task is placed in `/Pending_Approval/` instead of `/Needs_Action/`.
2. **Given** a task exists in `/Pending_Approval/`, **When** user runs `pai approve <task_id>`, **Then** task moves to `/Needs_Action/` with `approved_at` timestamp.
3. **Given** a task exists in `/Pending_Approval/`, **When** user runs `pai reject <task_id> --reason "Not appropriate"`, **Then** task moves to `/Done/` with status "rejected" and reason recorded.
4. **Given** Company_Handbook.md defines approval rules, **When** a task matches an approval rule, **Then** it is automatically routed to `/Pending_Approval/`.

---

### User Story 4 - WhatsApp Message to Task Conversion (Priority: P4)

As a user, I want messages from specific WhatsApp chats to become tasks so that I can process important WhatsApp communications through my AI assistant.

**Why this priority**: WhatsApp is a secondary communication channel. Valuable but less universal than email. Also more complex due to authentication requirements.

**Independent Test**: Configure WhatsApp watcher with monitored chat, send a message to that chat, verify task file appears in `/Needs_Action/`.

**Acceptance Scenarios**:

1. **Given** WhatsApp watcher is authenticated and monitoring "Family" chat, **When** a message arrives in "Family" chat, **Then** a task file is created with sender name, message text, and timestamp.
2. **Given** WhatsApp watcher receives a message with image attachment, **When** task is created, **Then** the image is saved to `/Inbox/` and task references the file path.
3. **Given** WhatsApp watcher is not authenticated, **When** user starts the watcher, **Then** a QR code is displayed for authentication.
4. **Given** WhatsApp session expires, **When** watcher detects session loss, **Then** it notifies user and waits for re-authentication.

---

### User Story 5 - LinkedIn Posting via Agent Skill (Priority: P5)

As a user, I want to create LinkedIn posts through an Agent Skill that requires my approval before publishing so that I can leverage AI for content creation while maintaining control.

**Why this priority**: LinkedIn posting is a specialized use case that demonstrates the approval workflow in action. Lower priority as it's a single-platform integration.

**Independent Test**: Create a draft LinkedIn post task, approve it, verify post content is published to LinkedIn.

**Acceptance Scenarios**:

1. **Given** a task in `/Needs_Action/` with skill type "linkedin-post", **When** Claude processes it, **Then** a draft post is created and moved to `/Pending_Approval/`.
2. **Given** an approved LinkedIn post task, **When** the linkedin-poster skill processes it, **Then** the post is published to LinkedIn via API.
3. **Given** a LinkedIn post task with scheduled time, **When** approved, **Then** the post is queued for the specified time.
4. **Given** LinkedIn API returns an error, **When** posting fails, **Then** task is marked as error with API error message and notification is sent.

---

### Edge Cases

- **Gmail OAuth token expires**: System should detect expiry, notify user, and provide re-authentication flow.
- **WhatsApp session invalidated**: Watcher stops gracefully and prompts for QR code re-scan.
- **MCP server crashes**: Tasks in progress should be recoverable; no data loss.
- **Approval timeout**: Tasks in `/Pending_Approval/` for more than configurable duration should trigger reminder notification.
- **Duplicate email/message detection**: System should prevent creating duplicate tasks for the same source item.
- **Large attachments**: System should handle or reject attachments exceeding size limits gracefully.
- **Network interruption during posting**: LinkedIn posts should be retried with exponential backoff.

## Requirements *(mandatory)*

### Functional Requirements

#### Gmail Watcher

- **FR-001**: System MUST authenticate with Gmail using OAuth2 flow
- **FR-002**: System MUST allow users to configure email filters (by sender, subject, labels)
- **FR-003**: System MUST create task files from emails with sender, subject, date, and body excerpt (first 500 characters)
- **FR-004**: System MUST support configurable polling interval (default: 60 seconds)
- **FR-005**: System MUST label processed emails with configurable label (default: "AI-Processed")
- **FR-006**: System MUST optionally archive processed emails based on configuration
- **FR-007**: System MUST track last processed email to prevent duplicates on restart
- **FR-008**: System MUST store OAuth credentials securely (not in plain text)

#### WhatsApp Watcher

- **FR-009**: System MUST authenticate via QR code scan flow
- **FR-010**: System MUST allow users to configure monitored chats by name or ID
- **FR-011**: System MUST create task files from messages with sender, text, and timestamp
- **FR-012**: System MUST save media attachments (images, documents) to `/Inbox/` folder
- **FR-013**: System MUST maintain session persistence to avoid frequent re-authentication
- **FR-014**: System MUST detect session invalidation and prompt for re-authentication

#### MCP Server

- **FR-015**: System MUST expose `list_tasks` tool returning all tasks in `/Needs_Action/`
- **FR-016**: System MUST expose `read_task(task_id)` tool returning full task content
- **FR-017**: System MUST expose `update_task(task_id, updates)` tool for modifying task fields
- **FR-018**: System MUST expose `move_task(task_id, destination)` tool for moving tasks between folders
- **FR-019**: System MUST expose `update_dashboard()` tool for refreshing Dashboard.md
- **FR-020**: System MUST run as a local server on configurable port (default: 3000)
- **FR-021**: System MUST follow MCP protocol specification for tool definitions

#### Approval Workflow

- **FR-022**: System MUST create `/Pending_Approval/` folder in vault structure
- **FR-023**: System MUST route tasks with `requires_approval: true` to `/Pending_Approval/`
- **FR-024**: System MUST provide CLI command `pai approve <task_id>` to approve tasks
- **FR-025**: System MUST provide CLI command `pai reject <task_id> --reason <text>` to reject tasks
- **FR-026**: System MUST record approval/rejection metadata (timestamp, reason) in task frontmatter
- **FR-027**: System MUST support approval rules in Company_Handbook.md for automatic routing
- **FR-028**: System MUST maintain audit trail of all approval decisions in `/Logs/`

#### LinkedIn Posting Skill

- **FR-029**: System MUST include `linkedin-poster.md` skill in `/Skills/` folder
- **FR-030**: System MUST authenticate with LinkedIn API using OAuth2
- **FR-031**: System MUST require approval for all LinkedIn posts (always routes to `/Pending_Approval/`)
- **FR-032**: System MUST support text posts up to LinkedIn's character limit
- **FR-033**: System MUST support scheduled posting with future timestamp
- **FR-034**: System MUST log all posting attempts and results

### Key Entities

- **EmailTask**: Task created from Gmail email (source_type: email, sender, subject, received_at, body_excerpt, labels)
- **WhatsAppTask**: Task created from WhatsApp message (source_type: whatsapp, chat_name, sender, message_text, attachments[])
- **ApprovalRecord**: Audit entry (task_id, action: approved|rejected, timestamp, user, reason)
- **OAuthCredential**: Stored credential (service: gmail|linkedin, access_token, refresh_token, expires_at) - encrypted at rest
- **MCPTool**: Tool definition (name, description, input_schema, handler)

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Gmail watcher creates task within 2 minutes of email arrival (accounting for polling interval)
- **SC-002**: WhatsApp watcher creates task within 30 seconds of message receipt
- **SC-003**: MCP server responds to tool calls within 1 second under normal load
- **SC-004**: 100% of tasks marked `requires_approval` route to `/Pending_Approval/` (never bypass)
- **SC-005**: LinkedIn posts are published within 5 minutes of approval (or at scheduled time)
- **SC-006**: Zero duplicate tasks created for the same source email/message
- **SC-007**: All OAuth sessions remain valid for at least 7 days before requiring refresh
- **SC-008**: Approval workflow maintains complete audit trail with zero missing records
- **SC-009**: System recovers from network interruptions without data loss
- **SC-010**: User can complete Gmail OAuth setup in under 5 minutes following documentation

## Assumptions

- User has a Gmail account with API access enabled (Google Cloud project with Gmail API)
- User has WhatsApp account and can scan QR codes
- User has LinkedIn account and can create a LinkedIn Developer application
- Bronze Tier foundation (vault structure, file watcher, CLI) is already implemented
- MCP protocol specification is stable and Claude Code/Desktop support MCP connections
- User's machine can run a local server on configurable port

## Out of Scope

- Multi-account support (single Gmail, single WhatsApp, single LinkedIn per instance)
- WhatsApp Business API integration (using web-based approach only)
- Other social media platforms (Twitter, Facebook, Instagram)
- Email sending capability (read-only Gmail integration)
- Group chat administration features for WhatsApp
- LinkedIn analytics or engagement tracking
- Mobile app or web UI (CLI only)
