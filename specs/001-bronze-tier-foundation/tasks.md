# Tasks: Personal AI Assistant - Bronze Tier Foundation

**Input**: Design documents from `/specs/001-bronze-tier-foundation/`
**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/

**Tests**: Tests are NOT explicitly requested in the spec. Test tasks are omitted.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- **Single project**: `src/`, `tests/`, `personal-ai-assistant-vault/` at repository root
- Python 3.13+ with UV package manager
- Obsidian vault at `personal-ai-assistant-vault/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization and basic structure

- [x] T001 Create project structure with src/, tests/, personal-ai-assistant-vault/ directories
- [x] T002 Initialize UV Python project with pyproject.toml
- [x] T003 [P] Create .gitignore with Python, .env, personal-ai-assistant-vault/Logs/, and IDE patterns
- [x] T004 [P] Create .env.example with VAULT_PATH and LOG_LEVEL placeholders
- [x] T005 [P] Create src/__init__.py with package metadata

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core infrastructure that MUST be complete before ANY user story can be implemented

**CRITICAL**: No user story work can begin until this phase is complete

- [x] T006 Implement config module in src/utils/config.py with environment loading via python-dotenv
- [x] T007 [P] Implement logging configuration in src/utils/logging_config.py with RotatingFileHandler
- [x] T008 [P] Create src/utils/__init__.py exporting config and logging modules
- [x] T009 [P] Create src/watchers/__init__.py package initialization
- [x] T010 [P] Create src/cli/__init__.py package initialization

**Checkpoint**: Foundation ready - user story implementation can now begin

---

## Phase 3: User Story 1 - Vault Setup and Structure (Priority: P1)

**Goal**: Initialize Obsidian vault with required folder structure and core files

**Independent Test**: Open vault in Obsidian and verify all folders and core files exist

### Implementation for User Story 1

- [x] T011 [US1] Create vault helper module in src/utils/vault.py with folder creation functions
- [x] T012 [US1] Implement ensure_vault_structure() in src/utils/vault.py to create Inbox/, Needs_Action/, Done/, Skills/, Logs/
- [x] T013 [US1] Create Dashboard.md template in personal-ai-assistant-vault/Dashboard.md per contracts/dashboard-format.md
- [x] T014 [US1] Create Company_Handbook.md in personal-ai-assistant-vault/Company_Handbook.md with 3+ behavior rules per data-model.md
- [x] T015 [US1] Create .gitkeep files in personal-ai-assistant-vault/Inbox/, personal-ai-assistant-vault/Needs_Action/, personal-ai-assistant-vault/Done/, personal-ai-assistant-vault/Skills/, personal-ai-assistant-vault/Logs/
- [x] T016 [US1] Add vault initialization CLI command in src/cli/main.py with init-vault subcommand

**Checkpoint**: Vault structure complete - can be opened in Obsidian

---

## Phase 4: User Story 2 - File System Watcher Detection (Priority: P2)

**Goal**: Python watcher script that monitors /Inbox folder for new files and creates action files

**Independent Test**: Drop file in /Inbox and verify action file appears in /Needs_Action within 5 seconds

### Implementation for User Story 2

- [x] T017 [US2] Create abstract BaseWatcher class in src/watchers/base_watcher.py with start/stop/on_event methods
- [x] T018 [US2] Implement graceful shutdown handler in src/watchers/base_watcher.py for SIGTERM/SIGINT
- [x] T019 [US2] Create FileWatcher class in src/watchers/file_watcher.py extending BaseWatcher
- [x] T020 [US2] Implement watchdog Observer integration in src/watchers/file_watcher.py
- [x] T021 [US2] Add ignore patterns for .DS_Store, .gitkeep, Thumbs.db, desktop.ini in src/watchers/file_watcher.py
- [x] T022 [US2] Implement task file generation in src/watchers/file_watcher.py per contracts/action-file.md
- [x] T023 [US2] Add exponential backoff retry logic in src/watchers/base_watcher.py for transient failures
- [x] T024 [US2] Implement logging for all watcher events in src/watchers/file_watcher.py
- [x] T025 [US2] Add watch CLI command in src/cli/main.py to start the FileWatcher

**Checkpoint**: Watcher detects files and creates tasks in /Needs_Action

---

## Phase 5: User Story 3 - Claude Code Integration (Priority: P3)

**Goal**: Enable Claude Code to read tasks from /Needs_Action and write results to vault

**Independent Test**: Place task file in /Needs_Action, trigger Claude Code, verify output in vault

### Implementation for User Story 3

- [x] T026 [US3] Add task file parsing functions in src/utils/vault.py for reading YAML frontmatter
- [x] T027 [US3] Add task file update functions in src/utils/vault.py for modifying status and adding results
- [x] T028 [US3] Add task move function in src/utils/vault.py for moving files from Needs_Action to Done
- [x] T029 [US3] Document Claude Code invocation pattern in README.md with --cwd flag example
- [x] T030 [US3] Add error logging helper in src/utils/vault.py for writing to personal-ai-assistant-vault/Logs/claude-*.log

**Checkpoint**: Claude Code can read, process, and write task files

---

## Phase 6: User Story 4 - Agent Skill Definition (Priority: P4)

**Goal**: Create reusable Agent Skills as SKILL.md files following the defined pattern

**Independent Test**: Create SKILL.md file and verify Claude Code follows its behavior when processing tasks

### Implementation for User Story 4

- [x] T031 [US4] Create task-processor.md skill in personal-ai-assistant-vault/Skills/task-processor.md per contracts/skill-file.md
- [x] T032 [US4] Document skill sections in personal-ai-assistant-vault/Skills/task-processor.md: Purpose, Triggers, Input, Instructions, Output, Example
- [x] T033 [US4] Add skill loading guidance in README.md for Claude Code skill discovery

**Checkpoint**: At least one Agent Skill exists and is documented

---

## Phase 7: User Story 5 - Dashboard Updates (Priority: P5)

**Goal**: Dashboard.md reflects current system state with pending/done counts and recent activity

**Independent Test**: Process tasks and verify Dashboard.md counts update correctly

### Implementation for User Story 5

- [x] T034 [US5] Implement get_vault_state() in src/utils/vault.py to count files in Needs_Action and Done
- [x] T035 [US5] Implement update_dashboard() in src/utils/vault.py to rewrite Dashboard.md with current state
- [x] T036 [US5] Add recent activity tracking in src/utils/vault.py reading Done folder timestamps
- [x] T037 [US5] Integrate dashboard update into watcher on_created event in src/watchers/file_watcher.py
- [x] T038 [US5] Add dashboard CLI command in src/cli/main.py with --refresh flag

**Checkpoint**: Dashboard accurately reflects system state

---

## Phase 8: Polish & Documentation

**Purpose**: Final documentation and quality improvements

- [x] T039 [P] Write comprehensive README.md with prerequisites, setup steps, and usage examples
- [x] T040 [P] Add troubleshooting section to README.md covering common issues
- [x] T041 Verify all Python files have module-level docstrings
- [x] T042 Verify all functions have type hints and docstrings
- [x] T043 Run PEP 8 compliance check across all src/ files
- [x] T044 Validate no hardcoded values in code (all from .env)
- [x] T045 Run end-to-end test: drop file → watcher detects → task created → Claude processes → Dashboard updated

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on T001, T002 from Setup
- **User Story 1 (Phase 3)**: Depends on Phase 2 completion
- **User Story 2 (Phase 4)**: Depends on Phase 2 and US1 (vault structure must exist)
- **User Story 3 (Phase 5)**: Depends on US1 (vault) and US2 (task files exist)
- **User Story 4 (Phase 6)**: Depends on US1 (Skills folder must exist)
- **User Story 5 (Phase 7)**: Depends on US1 (Dashboard.md), US2 (watcher creates tasks)
- **Polish (Phase 8)**: Depends on all user stories complete

### User Story Dependencies

```
US1 (Vault) ─────┬──────► US2 (Watcher) ───► US3 (Claude Integration)
                 │                                      │
                 ├──────► US4 (Skills)                  │
                 │                                      │
                 └──────► US5 (Dashboard) ◄─────────────┘
```

- **User Story 1 (P1)**: No dependencies on other stories - MUST complete first
- **User Story 2 (P2)**: Depends on US1 (needs vault folders)
- **User Story 3 (P3)**: Depends on US2 (needs task files to process)
- **User Story 4 (P4)**: Depends on US1 (needs Skills folder) - can parallel with US2/US3
- **User Story 5 (P5)**: Depends on US1 and US2 (needs Dashboard.md and task flow)

### Parallel Opportunities

Within Phase 1 (Setup):
- T003, T004, T005 can run in parallel

Within Phase 2 (Foundational):
- T007, T008, T009, T010 can run in parallel after T006

Within each User Story:
- Tasks without [P] marker depend on previous tasks
- Multiple user stories cannot run in parallel due to dependencies

---

## Parallel Execution Example

```bash
# Phase 1: Setup (sequential then parallel)
Task T001: "Create project structure"
Task T002: "Initialize UV Python project"
# Then in parallel:
Task T003: "Create .gitignore"
Task T004: "Create .env.example"
Task T005: "Create src/__init__.py"

# Phase 2: Foundational
Task T006: "Implement config module"
# Then in parallel:
Task T007: "Implement logging configuration"
Task T008: "Create src/utils/__init__.py"
Task T009: "Create src/watchers/__init__.py"
Task T010: "Create src/cli/__init__.py"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational
3. Complete Phase 3: User Story 1 (Vault Structure)
4. **STOP and VALIDATE**: Open vault in Obsidian, verify structure
5. Deliverable: Working Obsidian vault with folder structure

### Incremental Delivery

1. Setup + Foundational → Project scaffolding ready
2. Add US1 (Vault) → Test in Obsidian → **MVP Checkpoint**
3. Add US2 (Watcher) → Test file detection → **Perception Layer Ready**
4. Add US3 (Claude) → Test task processing → **Full Pipeline Ready**
5. Add US4 (Skills) → Test skill pattern → **Reusable AI Ready**
6. Add US5 (Dashboard) → Test state display → **Observability Ready**
7. Polish → Final quality checks → **Submission Ready**

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps task to specific user story for traceability
- Each user story should be independently testable at its checkpoint
- Commit after each task or logical group
- Stop at any checkpoint to validate story independently
- Total: 45 tasks across 8 phases
