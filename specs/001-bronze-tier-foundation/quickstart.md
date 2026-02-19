# Quickstart: Personal AI Assistant - Bronze Tier Foundation

**Branch**: `001-bronze-tier-foundation` | **Date**: 2026-02-16

## Prerequisites

Before you begin, ensure you have:

- [ ] Python 3.13+ installed (`python --version`)
- [ ] UV package manager installed (`uv --version`)
- [ ] Obsidian application installed (for viewing vault)
- [ ] Claude Code CLI installed and authenticated (`claude --version`)
- [ ] Git for version control

## Quick Setup (5 minutes)

### 1. Clone and Enter Project

```bash
cd /path/to/personal-ai-assistant
```

### 2. Initialize Python Environment

```bash
# Create virtual environment with UV
uv venv

# Activate environment
# On Linux/macOS:
source .venv/bin/activate
# On Windows:
.venv\Scripts\activate

# Install dependencies
uv pip install -e .
```

### 3. Configure Environment

```bash
# Copy example environment file
cp .env.example .env

# Edit .env with your settings
# VAULT_PATH=./personal-ai-assistant-vault
# LOG_LEVEL=INFO
```

### 4. Initialize Vault

```bash
# The vault directory should already exist with structure:
# personal-ai-assistant-vault/
# ├── Inbox/
# ├── Needs_Action/
# ├── Done/
# ├── Skills/
# ├── Logs/
# ├── Dashboard.md
# └── Company_Handbook.md
```

### 5. Open Vault in Obsidian

1. Open Obsidian
2. Click "Open folder as vault"
3. Navigate to `/path/to/personal-ai-assistant/personal-ai-assistant-vault`
4. Click "Open"

---

## Running the System

### Start the Watcher

```bash
# From project root
python -m src.cli.main watch

# Or with verbose logging
python -m src.cli.main watch --verbose

# The watcher will output:
# 2026-02-16 14:30:00 | INFO | Watcher started, monitoring /personal-ai-assistant-vault/Inbox
```

### Test File Detection

```bash
# In another terminal, create a test file
echo "Test content" > personal-ai-assistant-vault/Inbox/test-file.txt

# Watcher should log:
# 2026-02-16 14:30:05 | INFO | New file detected: test-file.txt
# 2026-02-16 14:30:05 | INFO | Task created: task-20260216-143005-xxxx
```

### Process Tasks with Claude Code

```bash
# Invoke Claude Code to process pending tasks
claude --cwd=vault "Read the task files in /Needs_Action and process them according to the Skills defined in /Skills. Update Dashboard.md when done."
```

### Verify Results

1. Check `/personal-ai-assistant-vault/Done/` for processed task files
2. View `Dashboard.md` in Obsidian for updated counts
3. Check `/personal-ai-assistant-vault/Logs/` for operation logs

---

## Common Operations

### Check Watcher Status

```bash
# View watcher logs
tail -f personal-ai-assistant-vault/Logs/watcher-$(date +%Y-%m-%d).log
```

### Stop the Watcher

```bash
# Send SIGTERM (graceful shutdown)
# Ctrl+C in the terminal running the watcher

# Or find and kill the process
pkill -f "python -m src.cli.main watch"
```

### Clear Pending Tasks

```bash
# Move all pending tasks to Done (manual cleanup)
mv personal-ai-assistant-vault/Needs_Action/*.md personal-ai-assistant-vault/Done/
```

### Reset Dashboard

```bash
# Regenerate dashboard from current state
python -m src.cli.main dashboard --refresh
```

---

## Troubleshooting

### Watcher Won't Start

**Symptom**: Error on startup about missing directories

**Solution**:
```bash
# Ensure vault structure exists
mkdir -p personal-ai-assistant-vault/{Inbox,Needs_Action,Done,Skills,Logs}
```

### Claude Code Can't Read Files

**Symptom**: Claude reports "file not found" errors

**Solution**:
```bash
# Use absolute path for --cwd
claude --cwd=/full/path/to/personal-ai-assistant/personal-ai-assistant-vault "..."
```

### Tasks Not Being Created

**Symptom**: Files dropped in Inbox but no task files appear

**Check**:
1. Is the watcher running? (`ps aux | grep watcher`)
2. Is the file being ignored? (Check `.DS_Store`, `.gitkeep` patterns)
3. Check watcher logs for errors

### Permission Errors

**Symptom**: "Permission denied" in logs

**Solution**:
```bash
# Ensure write permissions on vault directories
chmod -R u+rw personal-ai-assistant-vault/
```

---

## Directory Reference

```
personal-ai-assistant/
├── src/                    # Python source code
│   ├── watchers/          # Watcher implementations
│   ├── utils/             # Configuration, logging, vault helpers
│   └── cli/               # Command-line entry points
├── personal-ai-assistant-vault/                  # Obsidian vault (memory layer)
│   ├── Inbox/             # DROP FILES HERE for processing
│   ├── Needs_Action/      # Pending tasks (created by watcher)
│   ├── Done/              # Completed tasks
│   ├── Skills/            # Agent Skill definitions
│   ├── Logs/              # System logs
│   ├── Dashboard.md       # System status overview
│   └── Company_Handbook.md # AI behavior rules
├── tests/                  # Test suite
├── .env                    # Local configuration (git-ignored)
├── .env.example           # Configuration template
└── pyproject.toml         # Project dependencies
```

---

## Next Steps

After completing basic setup:

1. **Customize Agent Skills**: Edit `/personal-ai-assistant-vault/Skills/task-processor.md` or create new skills
2. **Add Behavior Rules**: Update `/personal-ai-assistant-vault/Company_Handbook.md` with your preferences
3. **Run Stability Test**: Leave watcher running for 24+ hours
4. **Review Logs**: Check `/personal-ai-assistant-vault/Logs/` for any issues

---

## Getting Help

- **Logs**: Check `/personal-ai-assistant-vault/Logs/watcher-*.log` for detailed operation logs
- **Constitution**: See `.specify/memory/constitution.md` for design principles
- **Spec**: See `specs/001-bronze-tier-foundation/spec.md` for requirements
