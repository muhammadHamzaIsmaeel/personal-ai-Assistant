---
id: "0002"
title: "Silver Tier Implementation Plan"
stage: plan
date: 2026-02-18
surface: agent
model: claude-opus-4-5-20251101
feature: 002-silver-tier-expansion
branch: 002-silver-tier-expansion
user: hamza
command: /sp.plan
labels: ["silver-tier", "architecture", "mcp", "gmail", "whatsapp", "approval-workflow"]
links:
  spec: specs/002-silver-tier-expansion/spec.md
  ticket: null
  adr: null
  pr: null
files:
  - specs/002-silver-tier-expansion/plan.md
  - specs/002-silver-tier-expansion/research.md
  - specs/002-silver-tier-expansion/data-model.md
  - specs/002-silver-tier-expansion/quickstart.md
  - specs/002-silver-tier-expansion/contracts/mcp-tools.md
  - specs/002-silver-tier-expansion/contracts/approval-format.md
  - specs/002-silver-tier-expansion/contracts/email-task-format.md
tests:
  - N/A (planning phase)
---

## Prompt

/sp.plan Create: Multi-watcher architecture, Claude reasoning integration, MCP email server, HITL approval system, scheduler setup, Agent Skills library

Phase 1: Additional Watchers (Gmail, WhatsApp)
Phase 2: Claude Reasoning Loop
Phase 3: MCP Email Server
Phase 4: Human-in-the-Loop Workflow
Phase 5: LinkedIn Auto-Posting
Phase 6: Task Scheduler
Phase 7: Agent Skills Library
Phase 8: Integration & Testing
Phase 9: Documentation

## Response snapshot

Created comprehensive implementation plan with:

**Research Decisions (research.md)**:
- R-001: Gmail API via google-api-python-client (official, OAuth2)
- R-002: WhatsApp via whatsapp-web.js Node.js subprocess
- R-003: Custom Python MCP server using official SDK
- R-004: Keyring for secure credential storage
- R-005: linkedin-api for posting (cookie-based auth)
- R-006: APScheduler with SQLite persistence
- R-007: File-based approval workflow
- R-008: Process-based multi-watcher architecture

**Architecture Decisions (plan.md)**:
- AD-001 to AD-006 documenting key technical choices
- Constitution compliance verified (Silver tier features allowed)
- Project structure extended from Bronze Tier

**Data Model (data-model.md)**:
- Extended Task entity with source_type support
- EmailTask, WhatsAppTask specialized entities
- ApprovalRequest with status transitions
- OAuthCredential, AuditRecord, ScheduledJob, MCPTool, WatcherState

**Contracts**:
- MCP tools: list_tasks, read_task, update_task, move_task, update_dashboard
- Approval file format with YAML frontmatter
- Email task format with Gmail-specific fields

## Outcome

- Impact: Complete implementation plan for Silver Tier with 8 phases
- Tests: N/A (planning phase)
- Files: plan.md, research.md, data-model.md, quickstart.md, contracts/*
- Next prompts: /sp.tasks to generate implementation tasks
- Reflection: Comprehensive planning covering all user stories with clear contracts and data models

## Evaluation notes (flywheel)

- Failure modes observed: None
- Graders run and results (PASS/FAIL): Constitution check PASS, all decisions documented
- Prompt variant (if applicable): N/A
- Next experiment (smallest change to try): Proceed to task generation
