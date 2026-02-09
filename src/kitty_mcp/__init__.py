"""Kitty MCP Server - MCP server for kitty terminal control."""

from kitty_mcp.config import Config
from kitty_mcp.exceptions import (
    ConfigurationError,
    InstanceLimitError,
    InstanceNotFoundError,
    KittyCommandError,
    KittyMcpError,
    SocketError,
    TimeoutError,
)

__version__ = "0.1.0"
__all__ = [
    "Config",
    "ConfigurationError",
    "InstanceLimitError",
    "InstanceNotFoundError",
    "KittyCommandError",
    "KittyMcpError",
    "SocketError",
    "TimeoutError",
]
