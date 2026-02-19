"""
Personal AI Assistant - Bronze Tier Foundation.

A local-first AI assistant that uses a File System Watcher to detect events,
stores state in an Obsidian vault, and processes tasks via Claude Code
using Agent Skills.

Architecture:
- Perception Layer: File System Watcher monitors /Inbox for new files
- Memory Layer: Obsidian vault stores state in human-readable Markdown
- Reasoning Layer: Claude Code processes tasks using Agent Skills
"""

__version__ = "0.1.0"
__author__ = "Hamza"
