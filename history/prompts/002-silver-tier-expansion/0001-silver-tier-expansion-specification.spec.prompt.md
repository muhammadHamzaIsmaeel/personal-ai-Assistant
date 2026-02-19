---
id: "0001"
title: "Silver Tier Expansion Specification"
stage: spec
date: 2026-02-18
surface: agent
model: claude-opus-4-5-20251101
feature: 002-silver-tier-expansion
branch: 002-silver-tier-expansion
user: hamza
command: /sp.specify
labels: ["silver-tier", "gmail", "whatsapp", "mcp", "approval-workflow", "linkedin"]
links:
  spec: specs/002-silver-tier-expansion/spec.md
  ticket: null
  adr: null
  pr: null
files:
  - specs/002-silver-tier-expansion/spec.md
  - specs/002-silver-tier-expansion/checklists/requirements.md
tests:
  - N/A (specification phase)
---

## Prompt

/sp.specify Silver Tier Expansion - Personal AI Assistant

## Features to Add

### 1. Gmail Watcher (Event Source)
- OAuth2 authentication with Gmail API
- Monitor inbox for new emails matching filters
- Create task files from emails (sender, subject, body excerpt)
- Configurable polling interval
- Label/archive processed emails

### 2. WhatsApp Watcher (Event Source)
- WhatsApp Web API integration (whatsapp-web.js or similar)
- Monitor specific chats/groups for messages
- Create task files from messages
- Support for media attachments (save to Inbox)
- QR code authentication flow

### 3. MCP Server (Claude Integration)
- Expose vault operations as MCP tools
- Tools: read_task, update_task, move_task, list_tasks, update_dashboard
- Run as local server alongside watchers
- Enable Claude Desktop/Code direct integration

### 4. Approval Workflow
- New folder: /Pending_Approval
- Tasks requiring human approval go to Pending_Approval first
- CLI command to approve/reject tasks
- Approval rules in Company_Handbook.md
- Audit trail for approvals

### 5. LinkedIn Posting Skill
- Agent Skill for posting to LinkedIn
- Draft post in /Needs_Action
- Human approval required before posting
- LinkedIn API integration
- Post scheduling support

## Success Criteria
- Gmail creates tasks from filtered emails
- WhatsApp creates tasks from monitored chats
- Claude can use MCP tools to process tasks
- Approval workflow prevents unauthorized actions
- LinkedIn posts require explicit approval

## Response snapshot

Created comprehensive Silver Tier specification with:
- 5 user stories prioritized P1-P5 (Gmail, MCP Server, Approval Workflow, WhatsApp, LinkedIn)
- 34 functional requirements across 5 feature areas
- 10 measurable success criteria
- Key entities defined (EmailTask, WhatsAppTask, ApprovalRecord, OAuthCredential, MCPTool)
- Edge cases documented (OAuth expiry, session invalidation, network interruptions)
- Clear assumptions and out-of-scope boundaries

## Outcome

- Impact: Created feature specification for Silver Tier expansion building on Bronze Tier foundation
- Tests: N/A (specification phase)
- Files: spec.md, checklists/requirements.md
- Next prompts: /sp.plan to create implementation plan, /sp.clarify if questions arise
- Reflection: Comprehensive spec covering all requested features with clear priorities and testable acceptance criteria

## Evaluation notes (flywheel)

- Failure modes observed: None
- Graders run and results (PASS/FAIL): Requirements checklist PASS (all items checked)
- Prompt variant (if applicable): N/A
- Next experiment (smallest change to try): Proceed to planning phase
