"""
MCP Server for Personal AI Assistant.

Provides vault operations as tools for Claude Code/Desktop integration
using the Model Context Protocol (MCP).
"""

import asyncio
import json
from pathlib import Path
from typing import Any, Optional

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import (
    CallToolResult,
    ListToolsResult,
    TextContent,
    Tool,
)

from ..utils.config import get_vault_path
from ..utils.logging_config import get_logger
from .tools import MCPError, TOOLS

logger = get_logger("mcp_server")


def create_mcp_server(vault_path: Optional[Path] = None) -> Server:
    """
    Create and configure the MCP server.

    Args:
        vault_path: Path to Obsidian vault.

    Returns:
        Configured MCP Server instance.
    """
    if vault_path is None:
        vault_path = get_vault_path()

    server = Server("personal-ai-assistant")

    @server.list_tools()
    async def list_tools() -> ListToolsResult:
        """List available tools."""
        tools = []
        for name, config in TOOLS.items():
            tools.append(
                Tool(
                    name=name,
                    description=config["description"],
                    inputSchema=config["input_schema"],
                )
            )
        return ListToolsResult(tools=tools)

    @server.call_tool()
    async def call_tool(name: str, arguments: dict[str, Any]) -> CallToolResult:
        """Handle tool calls."""
        logger.info(f"Tool call: {name} with args: {arguments}")

        if name not in TOOLS:
            return CallToolResult(
                content=[
                    TextContent(
                        type="text",
                        text=json.dumps({"error": f"Unknown tool: {name}"}),
                    )
                ],
                isError=True,
            )

        tool_config = TOOLS[name]
        tool_func = tool_config["function"]

        try:
            # Add vault_path to arguments
            arguments["vault_path"] = vault_path

            # Call the tool function
            result = tool_func(**arguments)

            logger.info(f"Tool {name} completed successfully")
            return CallToolResult(
                content=[
                    TextContent(
                        type="text",
                        text=json.dumps(result, default=str),
                    )
                ],
            )

        except MCPError as e:
            logger.warning(f"Tool {name} error: {e.code} - {e.message}")
            return CallToolResult(
                content=[
                    TextContent(
                        type="text",
                        text=json.dumps({"error": e.code, "message": e.message}),
                    )
                ],
                isError=True,
            )

        except Exception as e:
            logger.exception(f"Tool {name} unexpected error: {e}")
            return CallToolResult(
                content=[
                    TextContent(
                        type="text",
                        text=json.dumps({"error": "InternalError", "message": str(e)}),
                    )
                ],
                isError=True,
            )

    return server


async def run_stdio_server(vault_path: Optional[Path] = None) -> None:
    """
    Run MCP server with stdio transport.

    Args:
        vault_path: Path to Obsidian vault.
    """
    server = create_mcp_server(vault_path)
    logger.info("Starting MCP server with stdio transport")

    async with stdio_server() as (read_stream, write_stream):
        await server.run(read_stream, write_stream, server.create_initialization_options())


async def run_sse_server(
    vault_path: Optional[Path] = None,
    port: int = 3000,
) -> None:
    """
    Run MCP server with SSE transport.

    Args:
        vault_path: Path to Obsidian vault.
        port: Port to listen on.
    """
    try:
        from mcp.server.sse import SseServerTransport
        from starlette.applications import Starlette
        from starlette.routing import Route
        import uvicorn
    except ImportError:
        logger.error("SSE transport requires additional dependencies: pip install starlette uvicorn")
        raise RuntimeError("SSE transport not available. Install starlette and uvicorn.")

    server = create_mcp_server(vault_path)
    sse = SseServerTransport("/messages")

    async def handle_sse(request):
        async with sse.connect_sse(
            request.scope, request.receive, request._send
        ) as streams:
            await server.run(
                streams[0], streams[1], server.create_initialization_options()
            )

    async def handle_messages(request):
        await sse.handle_post_message(request.scope, request.receive, request._send)

    app = Starlette(
        routes=[
            Route("/sse", endpoint=handle_sse),
            Route("/messages", endpoint=handle_messages, methods=["POST"]),
        ]
    )

    logger.info(f"Starting MCP server with SSE transport on port {port}")
    config = uvicorn.Config(app, host="0.0.0.0", port=port)
    server_uvicorn = uvicorn.Server(config)
    await server_uvicorn.serve()


def run_mcp_server(
    vault_path: Optional[Path] = None,
    transport: str = "stdio",
    port: int = 3000,
) -> None:
    """
    Run MCP server with specified transport.

    Args:
        vault_path: Path to Obsidian vault.
        transport: Transport type ("stdio" or "sse").
        port: Port for SSE transport.
    """
    if vault_path is None:
        vault_path = get_vault_path()

    logger.info(f"MCP Server starting: vault={vault_path}, transport={transport}")

    if transport == "stdio":
        asyncio.run(run_stdio_server(vault_path))
    elif transport == "sse":
        asyncio.run(run_sse_server(vault_path, port))
    else:
        raise ValueError(f"Unknown transport: {transport}")
