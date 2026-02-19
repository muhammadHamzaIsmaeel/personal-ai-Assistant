---
name: task-processor
version: 1.0.0
---

# Skill: Task Processor

## Purpose

Process generic tasks from /Needs_Action by analyzing the source file and creating a summary report. This is the default fallback skill for any file type.

## Triggers

- When: A task file exists in `/Needs_Action/` with status `pending`
- File types: Any (default fallback skill when no specific skill matches)

## Input Format

Task file with YAML frontmatter containing:

```yaml
id: task-YYYYMMDD-HHMMSS-XXXX
source: /path/to/original/file
status: pending
created_at: ISO timestamp
```

## Instructions

1. **Read the task file** from /Needs_Action
   - Parse YAML frontmatter for metadata
   - Note the source file path

2. **Examine the source file** referenced in the task
   - Check if file exists and is readable
   - Determine file type from extension
   - For text files: read content and count words
   - For binary files: note file size and type

3. **Create a processing report**
   - Summarize what was found in the source file
   - List any notable characteristics
   - Keep summary under 200 words

4. **Update the task YAML frontmatter**
   - Set `status` to `done`
   - Set `processed_at` to current ISO timestamp
   - Set `skill_used` to `task-processor`
   - Set `result_summary` to brief outcome description

5. **Add processing result to task body**
   - Append the Processing Result section (see Output Format)

6. **Move the task file** from /Needs_Action to /Done
   - Use file system move operation
   - Preserve the original filename

7. **Update Dashboard.md**
   - Increment completed task count
   - Decrement pending task count
   - Add to recent activity table

## Output Format

Append this section to the task file body:

```markdown
## Processing Result

- **Processed by**: task-processor v1.0.0
- **Processed at**: {ISO timestamp}
- **Duration**: {processing time}

### Summary

{Brief description of what was found in the source file}

### Actions Taken

1. Read source file from {source_path}
2. Analyzed {file_type} content
3. Generated summary report
4. Updated task status to done
5. Moved task to /Done folder
```

## Output Location

- Task file moved to: `/Done/{task_id}.md`
- Dashboard updated: `/Dashboard.md`

## Example

### Input (task file in /Needs_Action):

```markdown
---
id: task-20260216-143052-a1b2
source: /personal-ai-assistant-vault/Inbox/meeting-notes.txt
status: pending
created_at: 2026-02-16T14:30:52
processed_at: null
error_message: null
result_summary: null
skill_used: null
---

# Task: Process meeting-notes.txt

A new file was detected in the Inbox folder.

## File Details

- **Name**: meeting-notes.txt
- **Size**: 1.2 KB
- **Type**: text/plain
- **Detected**: 2026-02-16 14:30:52

## Requested Action

Process this file according to applicable Agent Skills.
```

### Output (task file in /Done):

```markdown
---
id: task-20260216-143052-a1b2
source: /personal-ai-assistant-vault/Inbox/meeting-notes.txt
status: done
created_at: 2026-02-16T14:30:52
processed_at: 2026-02-16T14:31:15
error_message: null
result_summary: Processed text file with 150 words, 3 action items identified
skill_used: task-processor
---

# Task: Process meeting-notes.txt

A new file was detected in the Inbox folder.

## File Details

- **Name**: meeting-notes.txt
- **Size**: 1.2 KB
- **Type**: text/plain
- **Detected**: 2026-02-16 14:30:52

## Requested Action

Process this file according to applicable Agent Skills.

## Processing Result

- **Processed by**: task-processor v1.0.0
- **Processed at**: 2026-02-16T14:31:15
- **Duration**: 23s

### Summary

Text file containing meeting notes from team standup. 150 words total.
Key topics: project timeline, resource allocation, next steps.
3 action items identified for follow-up.

### Actions Taken

1. Read source file from /personal-ai-assistant-vault/Inbox/meeting-notes.txt
2. Analyzed text/plain content
3. Generated summary report
4. Updated task status to done
5. Moved task to /Done folder
```

## Error Handling

If processing fails:

1. Set `status` to `error`
2. Set `error_message` to description of failure
3. Still move task to /Done (with error status)
4. Log error to /Logs/claude-*.log

Common errors:
- Source file not found → "Source file does not exist"
- Permission denied → "Cannot read source file: permission denied"
- File too large → "File exceeds size limit"
