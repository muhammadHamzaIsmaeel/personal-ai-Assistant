"""MCP Server module for Personal AI Assistant.

Provides Model Context Protocol server for Claude integration,
exposing vault operations as MCP tools.

Exports:
- create_mcp_server: Create MCP server instance
- run_mcp_server: Run MCP server with specified transport
- TOOLS: Tool registry with schemas
- MCPError: MCP-specific error class
"""

from .server import create_mcp_server, run_mcp_server
from .tools import MCPError, TOOLS

__all__ = [
    "create_mcp_server",
    "run_mcp_server",
    "MCPError",
    "TOOLS",
]
