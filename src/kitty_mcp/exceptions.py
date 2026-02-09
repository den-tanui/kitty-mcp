"""Custom exceptions for kitty-mcp."""

from __future__ import annotations


class KittyMcpError(Exception):
    """Base exception for kitty-mcp."""

    pass


class InstanceNotFoundError(KittyMcpError):
    """Instance with given app_id not found."""

    pass


class InstanceLimitError(KittyMcpError):
    """Maximum number of instances reached."""

    pass


class SocketError(KittyMcpError):
    """Socket creation or communication error."""

    pass


class KittyCommandError(KittyMcpError):
    """kitten @ command failed."""

    def __init__(
        self,
        message: str,
        returncode: int = -1,
        stderr: str = "",
    ) -> None:
        super().__init__(message)
        self.returncode = returncode
        self.stderr = stderr


class ConfigurationError(KittyMcpError):
    """Configuration loading or validation error."""

    pass


class TimeoutError(KittyMcpError):
    """Operation timed out."""

    pass
