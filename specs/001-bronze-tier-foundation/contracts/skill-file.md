# Contract: Agent Skill File Format

**Version**: 1.0.0
**Location**: `/personal-ai-assistant-vault/Skills/{skill-name}.md`

## Purpose

Defines the file format for Agent Skill definitions that Claude Code uses to process tasks.

## Schema

### YAML Frontmatter (Required)

```yaml
---
name: string     # Required: Unique skill identifier (matches filename)
version: string  # Required: Semantic version (e.g., 1.0.0)
---
```

### Markdown Body (Required Sections)

```markdown
# Skill: {Name}

## Purpose
{What this skill accomplishes - 1-2 sentences}

## Triggers
- When: {conditions that activate this skill}
- File types: {comma-separated list or "Any"}

## Input Format
{Description of expected input structure}

## Instructions
{Numbered step-by-step processing guidance}

## Output Format
{Description of expected output structure}

## Output Location
{Where output files should be written}

## Example
{Concrete input/output example}
```

## Example

```markdown
---
name: task-processor
version: 1.0.0
---

# Skill: Task Processor

## Purpose

Process generic tasks from /Needs_Action by analyzing the source file and creating a summary report.

## Triggers

- When: A task file exists in `/personal-ai-assistant-vault/Needs_Action/` with status `pending`
- File types: Any (default fallback skill)

## Input Format

Task file with YAML frontmatter containing:
- `id`: Task identifier
- `source`: Path to original file
- `status`: Must be `pending`

## Instructions

1. Read the task file from /Needs_Action
2. Examine the source file referenced in the task
3. Determine the file type and content summary
4. Create a processing report in the task file body
5. Update the task YAML frontmatter:
   - Set `status` to `done`
   - Set `processed_at` to current timestamp
   - Set `skill_used` to this skill's name
   - Set `result_summary` to brief outcome
6. Move the task file to /Done
7. Update Dashboard.md with new counts

## Output Format

Processing report appended to task file body:

```markdown
## Processing Result

- **Processed by**: {skill_name} v{version}
- **Processed at**: {ISO timestamp}
- **Duration**: {seconds}s

### Summary
{Brief description of findings}

### Actions Taken
1. {action description}
2. {action description}
```

## Output Location

- Task file moved to: `/personal-ai-assistant-vault/Done/{task_id}.md`
- Dashboard updated: `/personal-ai-assistant-vault/Dashboard.md`

## Example

See data-model.md for complete example.
```

## Validation Rules

1. File MUST start with `---` (YAML frontmatter delimiter)
2. `name` MUST match filename (without .md extension)
3. `name` MUST be lowercase alphanumeric with hyphens only
4. `version` MUST follow semver format: `MAJOR.MINOR.PATCH`
5. All required sections MUST be present:
   - Purpose
   - Triggers
   - Input Format
   - Instructions
   - Output Format
   - Output Location
   - Example

## Producer

- **Developer**: Creates/updates skill definitions manually

## Consumers

- **Claude Code**: Reads skills to determine how to process tasks
