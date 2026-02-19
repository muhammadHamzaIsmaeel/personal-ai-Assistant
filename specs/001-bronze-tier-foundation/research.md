# Research: Personal AI Assistant - Bronze Tier Foundation

**Branch**: `001-bronze-tier-foundation` | **Date**: 2026-02-16

## Overview

This document consolidates research findings for technical decisions in the Bronze Tier Foundation implementation.

---

## Research Area 1: File System Monitoring Library

### Question
Which Python library best suits continuous file system monitoring with cross-platform support?

### Findings

| Library | Cross-Platform | Event-Based | Maturity | Memory Efficiency |
|---------|----------------|-------------|----------|-------------------|
| watchdog | Yes (Win/Mac/Linux) | Yes | High (10+ years) | Good |
| watchfiles | Yes | Yes | Medium (Rust-based) | Excellent |
| pyinotify | Linux only | Yes | High | Good |
| polling | Yes | No (CPU-bound) | N/A | Poor |

### Decision
**watchdog** - Best balance of maturity, cross-platform support, and Python ecosystem integration.

### Implementation Notes
```python
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

class InboxHandler(FileSystemEventHandler):
    def on_created(self, event):
        if not event.is_directory:
            # Process new file
            pass
```

---

## Research Area 2: Configuration Management

### Question
How should the system manage environment-specific configuration and secrets?

### Findings

| Approach | Complexity | Security | Flexibility |
|----------|------------|----------|-------------|
| python-dotenv | Low | Good (.gitignore) | Medium |
| pydantic-settings | Medium | Good | High |
| configparser | Low | Good | Low |
| os.environ only | Lowest | Good | Lowest |

### Decision
**python-dotenv** - Simple, widely understood, sufficient for Bronze tier.

### Implementation Notes
```python
from dotenv import load_dotenv
from pathlib import Path
import os

load_dotenv()

VAULT_PATH = Path(os.getenv("VAULT_PATH", "./vault"))
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
```

---

## Research Area 3: Logging Strategy

### Question
How should the system implement logging for 24+ hour operation with audit trail requirements?

### Findings

| Approach | Dependencies | Rotation | Structured | Audit Trail |
|----------|--------------|----------|------------|-------------|
| logging + RotatingFileHandler | None | Yes | Partial | Yes |
| loguru | 1 package | Yes | Yes | Yes |
| structlog | 1+ packages | Manual | Yes | Yes |

### Decision
**Python logging with RotatingFileHandler** - Zero dependencies, built-in rotation, sufficient structure.

### Implementation Notes
```python
import logging
from logging.handlers import RotatingFileHandler

def setup_logging(log_dir: Path, level: str = "INFO"):
    handler = RotatingFileHandler(
        log_dir / "watcher.log",
        maxBytes=10_000_000,  # 10MB
        backupCount=7         # 7 days retention
    )
    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
    )
    handler.setFormatter(formatter)

    logger = logging.getLogger("personal_ai_assistant")
    logger.addHandler(handler)
    logger.setLevel(getattr(logging, level))
    return logger
```

---

## Research Area 4: Markdown File Format

### Question
What file format best supports human-readable task files that can also be parsed programmatically?

### Findings

| Format | Human Readable | Obsidian Compatible | Parseable | Git Friendly |
|--------|----------------|---------------------|-----------|--------------|
| YAML frontmatter + Markdown | Excellent | Yes | Yes | Yes |
| Pure YAML | Good | Limited | Yes | Yes |
| JSON | Poor | No | Yes | Moderate |
| Pure Markdown | Excellent | Yes | Limited | Yes |

### Decision
**YAML frontmatter + Markdown body** - Best of both worlds for Obsidian and programmatic access.

### Implementation Notes
```python
import yaml
from pathlib import Path

def parse_task_file(path: Path) -> dict:
    content = path.read_text()
    if content.startswith("---"):
        parts = content.split("---", 2)
        frontmatter = yaml.safe_load(parts[1])
        body = parts[2].strip()
        return {"metadata": frontmatter, "body": body}
    return {"metadata": {}, "body": content}

def write_task_file(path: Path, metadata: dict, body: str):
    frontmatter = yaml.dump(metadata, default_flow_style=False)
    content = f"---\n{frontmatter}---\n\n{body}"
    path.write_text(content)
```

---

## Research Area 5: Agent Skill Pattern

### Question
How should Agent Skills be structured for reusability and Claude Code compatibility?

### Findings

Based on review of Claude Code documentation and best practices:

1. Skills should be self-contained Markdown files
2. Clear trigger conditions enable skill matching
3. Input/output specifications improve reliability
4. Example usage aids Claude's understanding

### Decision
**SKILL.md pattern** with sections: Purpose, Trigger, Input, Instructions, Output, Example.

### Implementation Notes

See `contracts/skill-file.md` for full specification.

```markdown
# Skill: [Name]

## Purpose
[What this skill does]

## Trigger
- When: [conditions that activate this skill]
- File types: [applicable file types, if any]

## Input
[Expected input format]

## Instructions
[Step-by-step processing guidance]

## Output
[Expected output format and location]

## Example
[Concrete usage example]
```

---

## Research Area 6: Graceful Shutdown

### Question
How should the watcher handle SIGTERM/SIGINT signals for clean shutdown?

### Findings

Python's `signal` module provides cross-platform signal handling. Key considerations:
- Must stop observer thread cleanly
- Should complete any in-progress file operations
- Log shutdown event for audit trail

### Decision
**signal.signal() with threading.Event** for cooperative shutdown.

### Implementation Notes
```python
import signal
import threading

shutdown_event = threading.Event()

def signal_handler(signum, frame):
    logger.info(f"Received signal {signum}, initiating shutdown...")
    shutdown_event.set()

signal.signal(signal.SIGTERM, signal_handler)
signal.signal(signal.SIGINT, signal_handler)

# In main loop
while not shutdown_event.is_set():
    observer.join(timeout=1)
```

---

## Summary of Technology Choices

| Component | Choice | Rationale |
|-----------|--------|-----------|
| File monitoring | watchdog | Cross-platform, mature, efficient |
| Configuration | python-dotenv | Simple, sufficient for Bronze |
| Logging | logging + RotatingFileHandler | Zero deps, built-in rotation |
| File format | YAML frontmatter + Markdown | Human + machine readable |
| Skill pattern | Structured Markdown | Claude Code compatible |
| Shutdown | signal + threading.Event | Clean cooperative shutdown |

---

## Unresolved Items

None. All research questions resolved for Bronze tier implementation.
