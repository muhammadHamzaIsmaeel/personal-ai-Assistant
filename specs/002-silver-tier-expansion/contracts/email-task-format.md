# Email Task Format Contract

**Feature**: 002-silver-tier-expansion
**Date**: 2026-02-18

## Overview

Email tasks are created by the Gmail Watcher when emails matching configured filters arrive. They follow the base Task format with email-specific extensions.

---

## File Naming

```
task-YYYYMMDD-HHMMSS-XXXX.md
```

Same as base Task format.

---

## YAML Frontmatter Schema

```yaml
---
# Base Task fields
id: string                    # task-YYYYMMDD-HHMMSS-XXXX
source: string                # Gmail message URL or ID reference
source_type: email            # Fixed value for email tasks
status: enum                  # pending | in_progress | done | error
created_at: datetime          # When task was created
processed_at: datetime | null
error_message: string | null
result_summary: string | null
skill_used: string | null
requires_approval: boolean    # Based on email content/sender rules

# Email-specific fields
email_id: string              # Gmail message ID
thread_id: string | null      # Gmail thread ID
sender: string                # Sender email address
sender_name: string | null    # Sender display name
subject: string               # Email subject
received_at: datetime         # When email was received by Gmail
labels: list[string]          # Gmail labels on the message
has_attachments: boolean      # Whether email has attachments
attachment_count: integer     # Number of attachments
attachment_names: list[string]# Names of attachment files
is_reply: boolean             # Whether this is a reply in a thread
---
```

---

## Markdown Body Structure

```markdown
# Task: Process Email from {sender_name}

A new email was detected matching your configured filters.

## Email Details

- **From**: {sender_name} <{sender}>
- **Subject**: {subject}
- **Received**: {received_at}
- **Thread ID**: {thread_id}
- **Labels**: {labels}

## Body Excerpt

{First 500 characters of email body}

[... truncated, see full email in Gmail]

## Attachments

{If has_attachments}
- {attachment_name_1} ({size})
- {attachment_name_2} ({size})

{If no attachments}
None

## Requested Action

Process this email according to applicable Agent Skills.

## Filter Match

Matched filter: {filter_description}
```

---

## Complete Example

```markdown
---
id: task-20260218-143052-a1b2
source: gmail://message/18d7a3b2c1e0f4a5
source_type: email
status: pending
created_at: 2026-02-18T14:30:52
processed_at: null
error_message: null
result_summary: null
skill_used: null
requires_approval: false
email_id: 18d7a3b2c1e0f4a5
thread_id: 18d7a3b2c1e0f4a5
sender: client@example.com
sender_name: John Client
subject: Project Timeline Inquiry
received_at: 2026-02-18T14:28:00
labels:
  - INBOX
  - IMPORTANT
has_attachments: true
attachment_count: 1
attachment_names:
  - project_requirements.pdf
is_reply: false
---

# Task: Process Email from John Client

A new email was detected matching your configured filters.

## Email Details

- **From**: John Client <client@example.com>
- **Subject**: Project Timeline Inquiry
- **Received**: 2026-02-18 14:28:00
- **Thread ID**: 18d7a3b2c1e0f4a5
- **Labels**: INBOX, IMPORTANT

## Body Excerpt

Hi,

I hope this email finds you well. I wanted to follow up on our recent discussion about the project timeline.

Could you please provide an update on:
1. Expected completion date for Phase 1
2. Resource requirements for Phase 2
3. Any potential blockers we should be aware of

I've attached our updated requirements document for reference.

Looking forward to your response.

Best regards,
John

[... truncated, see full email in Gmail]

## Attachments

- project_requirements.pdf (245 KB)

## Requested Action

Process this email according to applicable Agent Skills.

## Filter Match

Matched filter: from:client@example.com OR label:IMPORTANT
```

---

## Email Filter Configuration

Filters are configured in `.env` or `config.yaml`:

```yaml
# config.yaml
gmail:
  filters:
    - name: "Important Clients"
      from:
        - "client@example.com"
        - "*@bigcorp.com"
      labels:
        - "IMPORTANT"
      requires_approval: false

    - name: "Invoice Requests"
      subject_contains:
        - "invoice"
        - "payment"
        - "billing"
      requires_approval: true

    - name: "Urgent Emails"
      labels:
        - "URGENT"
      requires_approval: true
```

---

## Processing Flow

```
┌─────────────────────┐
│   Gmail Inbox       │
│   (new email)       │
└──────────┬──────────┘
           │
           ▼
┌─────────────────────┐
│  Gmail Watcher      │
│  checks filters     │
└──────────┬──────────┘
           │
     ┌─────┴─────┐
     │           │
     ▼           ▼
┌─────────┐  ┌─────────┐
│ Matches │  │No Match │
│ filter  │  │         │
└────┬────┘  └────┬────┘
     │            │
     ▼            ▼
┌─────────────┐   (ignored)
│Create Task  │
│in vault     │
└─────┬───────┘
      │
      ▼
┌─────────────────────┐
│ Label email         │
│ "AI-Processed"      │
└─────┬───────────────┘
      │
      ▼
┌─────────────────────┐     ┌─────────────────────┐
│ requires_approval?  │────▶│ /Pending_Approval   │
│      true           │     └─────────────────────┘
└─────────┬───────────┘
          │ false
          ▼
┌─────────────────────┐
│   /Needs_Action     │
└─────────────────────┘
```

---

## Gmail Labels

After processing, emails receive these labels:

| Label | When Applied |
|-------|--------------|
| `AI-Processed` | After task is created |
| `AI-Pending` | Task awaiting processing |
| `AI-Complete` | Task processed successfully |
| `AI-Error` | Task processing failed |

---

## Attachment Handling

1. **Small attachments** (< 5MB): Downloaded to `/Inbox/attachments/`
2. **Large attachments** (>= 5MB): Not downloaded, path set to Gmail URL
3. **Naming**: `{email_id}_{original_filename}`

```yaml
# Example attachment paths
attachment_paths:
  - /Inbox/attachments/18d7a3b2c1e0f4a5_project_requirements.pdf
  - gmail://attachment/18d7a3b2c1e0f4a5/large_file.zip  # Too large
```

---

## Validation Rules

1. **email_id**: Must be valid Gmail message ID (16+ hex characters)
2. **sender**: Must be valid email format
3. **body_excerpt**: Max 500 characters
4. **attachment_names**: Each name max 255 characters
5. **labels**: Only Gmail system labels or user-created labels

---

## Error Handling

If email task creation fails:

```yaml
---
id: task-20260218-143052-error
source: gmail://message/18d7a3b2c1e0f4a5
source_type: email
status: error
error_message: "Failed to fetch email body: API rate limit exceeded"
---

# Task: Error Processing Email

An error occurred while creating this task.

## Error Details

- **Error**: Failed to fetch email body
- **Cause**: API rate limit exceeded
- **Email ID**: 18d7a3b2c1e0f4a5
- **Timestamp**: 2026-02-18T14:30:52

## Recovery

This task will be retried automatically in 5 minutes.
Or manually retry: `pai gmail retry 18d7a3b2c1e0f4a5`
```
