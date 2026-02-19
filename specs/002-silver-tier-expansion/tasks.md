# Tasks: Personal AI Assistant - Silver Tier Expansion

**Input**: Design documents from `/specs/002-silver-tier-expansion/`
**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/

**Tests**: Tests are NOT explicitly requested in the spec. Test tasks are omitted.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3, US4, US5)
- Include exact file paths in descriptions

## Path Conventions

- **Single project**: `src/`, `tests/`, `personal-ai-assistant-vault/` at repository root
- Python 3.13+ with UV package manager
- Obsidian vault at `personal-ai-assistant-vault/`
- Node.js components in `whatsapp/` subdirectory

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Add Silver Tier dependencies and create new module structure

- [x] T001 Update pyproject.toml with Silver Tier dependencies (google-api-python-client, google-auth-oauthlib, keyring, mcp, apscheduler, linkedin-api)
- [x] T002 Create package.json in whatsapp/ directory with whatsapp-web.js and qrcode-terminal dependencies
- [x] T003 [P] Create src/mcp/__init__.py package initialization
- [x] T004 [P] Create src/workflows/__init__.py package initialization
- [x] T005 [P] Create src/integrations/__init__.py package initialization
- [x] T006 [P] Create src/scheduler/__init__.py package initialization
- [x] T007 [P] Create credentials/ directory with .gitkeep for OAuth files
- [x] T008 Update .gitignore with credentials/, .wwebjs_auth/, *.db patterns

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core infrastructure that MUST be complete before ANY user story can be implemented

**CRITICAL**: No user story work can begin until this phase is complete

- [x] T009 Extend src/utils/config.py with Silver Tier environment variables (GMAIL_*, WHATSAPP_*, MCP_*, LINKEDIN_*, APPROVAL_*, SCHEDULER_*)
- [x] T010 Implement src/integrations/credentials.py with keyring-based credential storage (store/retrieve/delete functions)
- [x] T011 Extend src/utils/vault.py with ensure_silver_tier_structure() for new folders (Pending_Approval, Plans, Logs/audit, Logs/watcher-state)
- [x] T012 [P] Extend src/utils/vault.py with approval-related functions (create_approval_request, get_pending_approvals, update_approval_status)
- [x] T013 [P] Extend src/utils/vault.py with audit logging functions (log_audit_event, read_audit_log)
- [x] T014 [P] Create personal-ai-assistant-vault/Pending_Approval/.gitkeep
- [x] T015 [P] Create personal-ai-assistant-vault/Plans/.gitkeep
- [x] T016 [P] Create personal-ai-assistant-vault/Logs/audit/.gitkeep
- [x] T017 [P] Create personal-ai-assistant-vault/Logs/watcher-state/.gitkeep
- [x] T018 Update personal-ai-assistant-vault/Dashboard.md template with Approval Queue and Watcher Status sections
- [x] T019 Update personal-ai-assistant-vault/Company_Handbook.md with approval rules section

**Checkpoint**: Foundation ready - user story implementation can now begin

---

## Phase 3: User Story 1 - Gmail Email to Task Conversion (Priority: P1)

**Goal**: Emails matching configured filters automatically become tasks in the vault

**Independent Test**: Configure Gmail watcher with a filter, send an email matching the filter, verify task file appears in `/Needs_Action/` with correct metadata.

### Implementation for User Story 1

- [x] T020 [US1] Implement Gmail OAuth2 flow in src/integrations/gmail_client.py with token persistence via keyring
- [x] T021 [US1] Add token refresh logic in src/integrations/gmail_client.py for automatic credential renewal
- [x] T022 [US1] Implement email fetching in src/integrations/gmail_client.py with filter support (by sender, subject, labels)
- [x] T023 [US1] Implement email labeling in src/integrations/gmail_client.py (add label, archive)
- [x] T024 [US1] Implement history ID tracking in src/integrations/gmail_client.py for duplicate prevention
- [x] T025 [US1] Create GmailWatcher class in src/watchers/gmail_watcher.py extending BaseWatcher
- [x] T026 [US1] Implement email polling loop in src/watchers/gmail_watcher.py with configurable interval
- [x] T027 [US1] Implement email-to-task conversion in src/watchers/gmail_watcher.py per contracts/email-task-format.md
- [x] T028 [US1] Add checkpoint persistence in src/watchers/gmail_watcher.py to Logs/watcher-state/gmail.yaml
- [x] T029 [US1] Implement graceful shutdown and reconnection in src/watchers/gmail_watcher.py
- [x] T030 [US1] Add Gmail watcher CLI commands in src/cli/main.py (gmail auth, gmail watch, gmail test)
- [x] T031 [US1] Create personal-ai-assistant-vault/Skills/email-processor.md Agent Skill per contracts/email-task-format.md
- [x] T032 [US1] Update src/watchers/__init__.py to export GmailWatcher

**Checkpoint**: Gmail watcher detects emails and creates tasks in /Needs_Action

---

## Phase 4: User Story 2 - MCP Server for Claude Integration (Priority: P2)

**Goal**: Claude Desktop/Code can directly interact with vault through MCP tools

**Independent Test**: Start MCP server, connect Claude Code to it, use MCP tools to list tasks and verify correct response.

### Implementation for User Story 2

- [x] T033 [US2] Implement MCP server core in src/mcp/server.py using mcp Python SDK
- [x] T034 [US2] Implement list_tasks tool in src/mcp/tools.py per contracts/mcp-tools.md
- [x] T035 [US2] Implement read_task tool in src/mcp/tools.py per contracts/mcp-tools.md
- [x] T036 [US2] Implement update_task tool in src/mcp/tools.py per contracts/mcp-tools.md
- [x] T037 [US2] Implement move_task tool in src/mcp/tools.py per contracts/mcp-tools.md
- [x] T038 [US2] Implement update_dashboard tool in src/mcp/tools.py per contracts/mcp-tools.md
- [x] T039 [US2] Implement list_pending_approvals tool in src/mcp/tools.py per contracts/mcp-tools.md
- [x] T040 [US2] Implement get_vault_state tool in src/mcp/tools.py per contracts/mcp-tools.md
- [x] T041 [US2] Add error handling and validation in src/mcp/tools.py per contracts/mcp-tools.md error codes
- [x] T042 [US2] Add MCP server CLI command in src/cli/main.py (mcp-server with --transport and --port options)
- [x] T043 [US2] Update src/mcp/__init__.py to export server and tools
- [x] T044 [US2] Document MCP configuration in README.md (Claude Code mcp.json setup)

**Checkpoint**: MCP server responds to Claude tool calls

---

## Phase 5: User Story 3 - Approval Workflow for Sensitive Actions (Priority: P3)

**Goal**: Tasks requiring human approval go to pending approval queue before execution

**Independent Test**: Create a task marked as requiring approval, verify it appears in `/Pending_Approval/`, approve it via CLI, verify it moves to `/Needs_Action/`.

### Implementation for User Story 3

- [x] T045 [US3] Implement approval file creation in src/workflows/approval.py per contracts/approval-format.md
- [x] T046 [US3] Implement approval routing logic in src/workflows/approval.py (check requires_approval flag)
- [x] T047 [US3] Implement approve_task function in src/workflows/approval.py (move to Needs_Action, update timestamps)
- [x] T048 [US3] Implement reject_task function in src/workflows/approval.py (move to Done, record reason)
- [x] T049 [US3] Implement expiration checking in src/workflows/approval.py (mark expired approvals)
- [x] T050 [US3] Implement audit logging in src/workflows/approval.py (log all approve/reject actions to Logs/audit/)
- [x] T051 [US3] Create orchestrator in src/workflows/orchestrator.py to watch /Pending_Approval and execute approved actions
- [x] T052 [US3] Add approval CLI commands in src/cli/main.py (approve, reject, approvals list, approvals show)
- [x] T053 [US3] Integrate approval routing into existing task creation flow in src/utils/vault.py
- [x] T054 [US3] Update Dashboard refresh to include pending approval count in src/utils/vault.py

**Checkpoint**: Approval workflow prevents unauthorized actions

---

## Phase 6: User Story 4 - WhatsApp Message to Task Conversion (Priority: P4)

**Goal**: Messages from specific WhatsApp chats become tasks in the vault

**Independent Test**: Configure WhatsApp watcher with monitored chat, send a message to that chat, verify task file appears in `/Needs_Action/`.

### Implementation for User Story 4

- [x] T055 [US4] Create whatsapp/index.js with whatsapp-web.js client initialization
- [x] T056 [US4] Implement QR code authentication in whatsapp/index.js with terminal display
- [x] T057 [US4] Implement session persistence in whatsapp/index.js using LocalAuth strategy
- [x] T058 [US4] Implement message listener in whatsapp/index.js for configured chats
- [x] T059 [US4] Implement media download in whatsapp/index.js saving to Inbox/media/
- [x] T060 [US4] Implement JSON message output in whatsapp/index.js for Python subprocess communication
- [x] T061 [US4] Create WhatsAppWatcher class in src/watchers/whatsapp_watcher.py extending BaseWatcher
- [x] T062 [US4] Implement Node.js subprocess management in src/watchers/whatsapp_watcher.py
- [x] T063 [US4] Implement message-to-task conversion in src/watchers/whatsapp_watcher.py per data-model.md WhatsAppTask
- [x] T064 [US4] Implement session status monitoring in src/watchers/whatsapp_watcher.py with re-auth prompts
- [x] T065 [US4] Add checkpoint persistence in src/watchers/whatsapp_watcher.py to Logs/watcher-state/whatsapp.yaml
- [x] T066 [US4] Add WhatsApp watcher CLI commands in src/cli/main.py (whatsapp auth, whatsapp watch, whatsapp status)
- [x] T067 [US4] Update src/watchers/__init__.py to export WhatsAppWatcher
- [x] T068 [US4] Create personal-ai-assistant-vault/Inbox/media/.gitkeep for attachment storage

**Checkpoint**: WhatsApp watcher creates tasks from monitored chats

---

## Phase 7: User Story 5 - LinkedIn Posting via Agent Skill (Priority: P5)

**Goal**: Create LinkedIn posts through an Agent Skill that requires approval before publishing

**Independent Test**: Create a draft LinkedIn post task, approve it, verify post content is published to LinkedIn.

### Implementation for User Story 5

- [x] T069 [US5] Implement LinkedIn authentication in src/integrations/linkedin_client.py with cookie-based auth
- [x] T070 [US5] Implement credential storage in src/integrations/linkedin_client.py via keyring
- [x] T071 [US5] Implement post creation in src/integrations/linkedin_client.py (text posts)
- [x] T072 [US5] Implement rate limiting in src/integrations/linkedin_client.py (1 post/hour max)
- [x] T073 [US5] Add human-like delays in src/integrations/linkedin_client.py (2-5 second random delays)
- [x] T074 [US5] Implement error handling with exponential backoff in src/integrations/linkedin_client.py
- [x] T075 [US5] Create personal-ai-assistant-vault/Skills/linkedin-poster.md Agent Skill per spec requirements
- [x] T076 [US5] Create personal-ai-assistant-vault/Skills/task-planner.md Agent Skill for creating execution plans
- [x] T077 [US5] Integrate LinkedIn posting with orchestrator in src/workflows/orchestrator.py
- [x] T078 [US5] Add LinkedIn CLI commands in src/cli/main.py (linkedin auth, linkedin test, linkedin draft)
- [x] T079 [US5] Add posting result logging in src/integrations/linkedin_client.py to Logs/audit/

**Checkpoint**: LinkedIn posts require approval and are published after approval

---

## Phase 8: Task Scheduler (Cross-cutting)

**Purpose**: Scheduled execution of vault operations

- [x] T080 Implement APScheduler integration in src/scheduler/tasks.py with SQLite job store
- [x] T081 Define default scheduled jobs in src/scheduler/tasks.py (dashboard refresh hourly, approval reminder daily)
- [x] T082 Implement job persistence in src/scheduler/tasks.py to .scheduler/jobs.db
- [x] T083 Add scheduler CLI commands in src/cli/main.py (scheduler start, scheduler list, scheduler add, scheduler remove)
- [x] T084 Integrate scheduler startup with main watch command in src/cli/main.py

---

## Phase 9: Multi-Watcher Orchestration

**Purpose**: Run multiple watchers simultaneously

- [x] T085 Implement multi-watcher management in src/watchers/manager.py using multiprocessing
- [x] T086 Implement health check monitoring in src/watchers/manager.py via heartbeat files
- [x] T087 Implement graceful multi-watcher shutdown in src/watchers/manager.py
- [x] T088 Update watch CLI command in src/cli/main.py to support --watchers flag (file,gmail,whatsapp)
- [x] T089 Implement watcher restart on crash in src/watchers/manager.py

---

## Phase 10: Polish & Documentation

**Purpose**: Final documentation and quality improvements

- [x] T090 [P] Update README.md with Silver Tier Setup section (Gmail OAuth, WhatsApp session, MCP config)
- [x] T091 [P] Update README.md with usage guide (starting watchers, approving actions, monitoring logs)
- [x] T092 [P] Update README.md with troubleshooting section (Gmail 403, WhatsApp session, MCP issues)
- [x] T093 Verify all Python files have module-level docstrings
- [x] T094 Verify all functions have type hints and docstrings
- [x] T095 Run PEP 8 compliance check across all src/ files
- [x] T096 Validate no hardcoded credentials in code (all from keyring or .env)
- [x] T097 Run end-to-end test: email arrives → Gmail watcher detects → task created → approval workflow → processed

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on T001 from Setup
- **User Story 1 (Phase 3)**: Depends on Phase 2 completion
- **User Story 2 (Phase 4)**: Depends on Phase 2 completion (can parallel with US1)
- **User Story 3 (Phase 5)**: Depends on Phase 2 completion (can parallel with US1, US2)
- **User Story 4 (Phase 6)**: Depends on Phase 2 and T002 (Node.js setup)
- **User Story 5 (Phase 7)**: Depends on US3 (approval workflow must exist)
- **Scheduler (Phase 8)**: Depends on Phase 2 (can parallel with user stories)
- **Multi-Watcher (Phase 9)**: Depends on US1, US4 (watchers must exist)
- **Polish (Phase 10)**: Depends on all user stories complete

### User Story Dependencies

```
                          ┌─────────────┐
                          │   Setup     │
                          │  (Phase 1)  │
                          └──────┬──────┘
                                 │
                          ┌──────▼──────┐
                          │ Foundational│
                          │  (Phase 2)  │
                          └──────┬──────┘
                                 │
         ┌───────────────┬───────┴───────┬───────────────┐
         │               │               │               │
    ┌────▼────┐    ┌────▼────┐    ┌────▼────┐    ┌────▼────┐
    │   US1   │    │   US2   │    │   US3   │    │   US4   │
    │  Gmail  │    │   MCP   │    │Approval │    │WhatsApp │
    │   P1    │    │   P2    │    │   P3    │    │   P4    │
    └────┬────┘    └────┬────┘    └────┬────┘    └────┬────┘
         │               │               │               │
         │               │          ┌────▼────┐         │
         │               │          │   US5   │         │
         │               │          │LinkedIn │         │
         │               │          │   P5    │         │
         │               │          └────┬────┘         │
         │               │               │               │
         └───────────────┴───────┬───────┴───────────────┘
                                 │
                          ┌──────▼──────┐
                          │ Multi-Watch │
                          │  (Phase 9)  │
                          └──────┬──────┘
                                 │
                          ┌──────▼──────┐
                          │   Polish    │
                          │ (Phase 10)  │
                          └─────────────┘
```

- **User Story 1 (P1)**: Can start after Foundational - Gmail watcher only
- **User Story 2 (P2)**: Can start after Foundational - MCP server only
- **User Story 3 (P3)**: Can start after Foundational - Approval workflow
- **User Story 4 (P4)**: Can start after Foundational + T002 - WhatsApp watcher
- **User Story 5 (P5)**: Depends on US3 - LinkedIn uses approval workflow

### Parallel Opportunities

Within Phase 1 (Setup):
- T003, T004, T005, T006, T007 can run in parallel

Within Phase 2 (Foundational):
- T012, T013 can run in parallel after T011
- T014, T015, T016, T017 can run in parallel

Within User Stories:
- US1, US2, US3 can run in parallel after Foundational
- US4 can run in parallel after T002 is complete
- US5 must wait for US3

---

## Parallel Execution Example

```bash
# Phase 1: Setup (sequential then parallel)
Task T001: "Update pyproject.toml with dependencies"
Task T002: "Create package.json for WhatsApp"
# Then in parallel:
Task T003: "Create src/mcp/__init__.py"
Task T004: "Create src/workflows/__init__.py"
Task T005: "Create src/integrations/__init__.py"
Task T006: "Create src/scheduler/__init__.py"

# Phase 2: Foundational (sequential then parallel)
Task T009: "Extend config.py"
Task T010: "Implement credentials.py"
Task T011: "Extend vault.py structure"
# Then in parallel:
Task T012: "Add approval functions to vault.py"
Task T013: "Add audit functions to vault.py"
Task T014-T017: "Create .gitkeep files"

# User Stories 1, 2, 3 in parallel (different team members)
# US1: Developer A works on Gmail watcher
# US2: Developer B works on MCP server
# US3: Developer C works on approval workflow
```

---

## Implementation Strategy

### MVP First (User Story 1 + US3)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL - blocks all stories)
3. Complete Phase 5: User Story 3 (Approval Workflow) - safety first
4. Complete Phase 3: User Story 1 (Gmail Watcher)
5. **STOP and VALIDATE**: Send test email, verify detection and approval routing
6. Deliverable: Gmail monitoring with approval safety

### Incremental Delivery

1. Setup + Foundational → Project scaffolding ready
2. Add US3 (Approval) → Safety infrastructure
3. Add US1 (Gmail) → Test email flow → **MVP Checkpoint**
4. Add US2 (MCP) → Test Claude integration → **Autonomous Processing Ready**
5. Add US4 (WhatsApp) → Test message flow → **Multi-Channel Ready**
6. Add US5 (LinkedIn) → Test posting flow → **Social Media Ready**
7. Multi-Watcher + Scheduler → Full orchestration → **Production Ready**
8. Polish → Final quality checks → **Submission Ready**

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps task to specific user story for traceability
- Each user story should be independently testable at its checkpoint
- Commit after each task or logical group
- Stop at any checkpoint to validate story independently
- US5 (LinkedIn) depends on US3 (Approval) - cannot parallelize
- WhatsApp requires Node.js - T002 must complete before US4
- Total: 97 tasks across 10 phases
