"""MCP server implementation for kitty control."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Any

from mcp.server.fastmcp import FastMCP

from kitty_mcp import exceptions
from kitty_mcp.config import Config
from kitty_mcp.kitty import (
    close_window,
    get_scrollback as kitty_get_scrollback,
    kitty_launch,
    launch_window as kitty_launch_window,
    list_windows,
    send_key as kitty_send_key,
    send_text as kitty_send_text,
)
from kitty_mcp.logging import get_logger
from kitty_mcp.state import KittyInstance, StateManager

logger = get_logger(__name__)

# Global instances (initialized in main)
config: Config = None  # type: ignore[assignment]
state_manager: StateManager = None  # type: ignore[assignment]

# Create MCP server
mcp = FastMCP("kitty-mcp")


@mcp.tool()
async def launch(
    app_id: str,
    working_directory: str | None = None,
    window_class: str | None = None,
) -> dict[str, Any]:
    """Launch a new kitty instance with remote control enabled.

    Args:
        app_id: Unique identifier for this instance
        working_directory: Working directory for the instance (default: current directory)
        window_class: Window class name (optional, uses app_id if not provided)

    Returns:
        Dictionary with success, app_id, socket_path, pid
    """
    logger.info("launching_kitty", app_id=app_id, cwd=working_directory)

    # Check instance limit
    if await state_manager.is_at_limit():
        raise exceptions.InstanceLimitError(
            f"Maximum instances ({config.max_instances}) reached. "
            "Close an existing instance before creating a new one."
        )

    # Check if instance already exists
    if await state_manager.instance_exists(app_id):
        raise exceptions.InstanceLimitError(f"Instance with app_id '{app_id}' already exists")

    # Get socket path
    socket_path = config.get_socket_path(app_id)

    # Use app_id as window class if not provided
    effective_class = window_class or app_id

    try:
        # Launch kitty
        result = await kitty_launch(
            socket_path=socket_path,
            working_dir=working_directory or str(Path.cwd()),
            app_id=effective_class,
            timeout=config.kitty.launch_timeout,
            socket_permissions=config.socket_permissions,
        )

        # Create instance record
        instance = KittyInstance(
            app_id=app_id,
            socket_path=socket_path,
            pid=result.get("pid"),
        )

        await state_manager.add_instance(instance)

        logger.info("kitty_launched", app_id=app_id, socket_path=socket_path, pid=result.get("pid"))

        return {
            "success": True,
            "app_id": app_id,
            "socket_path": socket_path,
            "pid": result.get("pid"),
        }
    except Exception as e:
        logger.error("launch_failed", app_id=app_id, error=str(e))
        raise


@mcp.tool()
async def send_text(
    app_id: str,
    text: str,
    match: str | None = None,
) -> dict[str, Any]:
    """Send text to a kitty window.

    Args:
        app_id: Instance identifier
        text: Text to send
        match: Window matching criteria (optional)

    Returns:
        Dictionary with success status
    """
    logger.info("sending_text", app_id=app_id, text_len=len(text))

    instance = await state_manager.get_instance(app_id)
    if not instance:
        raise exceptions.InstanceNotFoundError(f"Instance '{app_id}' not found")

    result = await kitty_send_text(
        socket_path=instance.socket_path,
        text=text,
        match=match,
        timeout=config.kitty.command_timeout,
    )

    return {"success": result["success"]}


@mcp.tool()
async def send_key(
    app_id: str,
    key: str,
    match: str | None = None,
) -> dict[str, Any]:
    """Send key combination to a kitty window.

    Args:
        app_id: Instance identifier
        key: Key combination (e.g., "ctrl+c", "enter")
        match: Window matching criteria (optional)

    Returns:
        Dictionary with success status
    """
    logger.info("sending_key", app_id=app_id, key=key)

    instance = await state_manager.get_instance(app_id)
    if not instance:
        raise exceptions.InstanceNotFoundError(f"Instance '{app_id}' not found")

    result = await kitty_send_key(
        socket_path=instance.socket_path,
        keys=key,
        match=match,
        timeout=config.kitty.command_timeout,
    )

    return {"success": result["success"]}


@mcp.tool()
async def launch_window(
    app_id: str,
    command: list[str],
    cwd: str | None = None,
) -> dict[str, Any]:
    """Launch a new window in an existing kitty instance.

    Args:
        app_id: Instance identifier
        command: Command to run as list of strings
        cwd: Working directory for the window (optional)

    Returns:
        Dictionary with success status and window_id
    """
    logger.info("launching_window", app_id=app_id, command=command)

    instance = await state_manager.get_instance(app_id)
    if not instance:
        raise exceptions.InstanceNotFoundError(f"Instance '{app_id}' not found")

    result = await kitty_launch_window(
        socket_path=instance.socket_path,
        command=command,
        cwd=cwd,
        timeout=config.kitty.command_timeout,
    )

    return {
        "success": result["success"],
        "window_id": result.get("window_id"),
    }


@mcp.tool()
async def get_scrollback(
    app_id: str,
    lines: int | None = None,
    match: str | None = None,
) -> dict[str, Any]:
    """Capture scrollback buffer from a kitty window.

    Args:
        app_id: Instance identifier
        lines: Number of lines to capture (default: all)
        match: Window matching criteria (optional)

    Returns:
        Dictionary with success status and content
    """
    logger.info("getting_scrollback", app_id=app_id, lines=lines)

    instance = await state_manager.get_instance(app_id)
    if not instance:
        raise exceptions.InstanceNotFoundError(f"Instance '{app_id}' not found")

    content = await kitty_get_scrollback(
        socket_path=instance.socket_path,
        extent="all",
        match=match,
        timeout=config.kitty.command_timeout,
    )

    # Limit lines if specified
    if lines:
        content_lines = content.split("\n")
        content = "\n".join(content_lines[-lines:])

    return {
        "success": True,
        "content": content,
    }


@mcp.tool()
async def close(
    app_id: str,
    force: bool = False,
) -> dict[str, Any]:
    """Close a kitty instance.

    Args:
        app_id: Instance identifier
        force: Force close if true (optional)

    Returns:
        Dictionary with success status
    """
    logger.info("closing_instance", app_id=app_id, force=force)

    instance = await state_manager.get_instance(app_id)
    if not instance:
        raise exceptions.InstanceNotFoundError(f"Instance '{app_id}' not found")

    # Try to close window, but clean up state even if it fails
    success = True
    try:
        await close_window(
            socket_path=instance.socket_path,
            force=force,
            timeout=config.kitty.command_timeout,
        )
    except exceptions.KittyCommandError as e:
        logger.warning("close_window_failed", app_id=app_id, error=str(e))
        # If socket is gone, that's fine - still clean up state
        if "no such file or directory" not in str(e).lower():
            raise
    finally:
        # Always clean up state
        await state_manager.remove_instance(app_id)

    return {"success": success}


@mcp.tool()
async def get_app_id(
    app_id: str,
) -> dict[str, Any]:
    """Get the app-id of a running kitty instance.

    Retrieves the app-id (window class) set via --app-id when the instance
    was launched. This can be used to identify the instance to window managers
    or other tools.

    Args:
        app_id: Instance identifier

    Returns:
        Dictionary with success status and app_id value
    """
    logger.info("getting_app_id", app_id=app_id)

    instance = await state_manager.get_instance(app_id)
    if not instance:
        raise exceptions.InstanceNotFoundError(f"Instance '{app_id}' not found")

    # Get os_window info via ls command to retrieve actual app_id from kitty
    from kitty_mcp.kitty import _run_kitten
    import json

    returncode, stdout, stderr = await _run_kitten(
        instance.socket_path, "ls", [], config.kitty.command_timeout
    )

    if returncode != 0:
        raise exceptions.KittyCommandError(
            f"ls failed: {stderr}", returncode=returncode, stderr=stderr
        )

    # Extract wm_class from os_window level
    actual_app_id = None
    try:
        data = json.loads(stdout)
        if data and len(data) > 0:
            actual_app_id = data[0].get("wm_class")
    except json.JSONDecodeError:
        pass

    return {
        "success": True,
        "app_id": actual_app_id or instance.app_id,
        "configured_app_id": instance.app_id,
    }


@mcp.tool()
async def set_app_id(
    app_id: str,
    new_app_id: str,
) -> dict[str, Any]:
    """Set/update the app-id for a kitty instance in state management.

    Note: This updates the internal state management tracking only. The actual
    window class (app-id) of a running kitty instance cannot be changed after
    launch. To change the app-id, close the current instance and launch a new
    one with the desired app-id.

    Args:
        app_id: Current instance identifier
        new_app_id: New app_id to use for tracking

    Returns:
        Dictionary with success status and new app_id
    """
    logger.info("setting_app_id", old_app_id=app_id, new_app_id=new_app_id)

    instance = await state_manager.get_instance(app_id)
    if not instance:
        raise exceptions.InstanceNotFoundError(f"Instance '{app_id}' not found")

    # Check if new_app_id already exists
    existing = await state_manager.get_instance(new_app_id)
    if existing:
        raise exceptions.KittyMcpError(f"App ID '{new_app_id}' is already in use")

    # Update instance tracking: remove old, add new
    await state_manager.remove_instance(app_id)

    new_instance = KittyInstance(
        app_id=new_app_id,
        socket_path=instance.socket_path,
        pid=instance.pid,
        created_at=instance.created_at,
    )
    await state_manager.add_instance(new_instance)

    logger.info("app_id_updated", old=app_id, new=new_app_id)

    return {
        "success": True,
        "old_app_id": app_id,
        "new_app_id": new_app_id,
    }


@mcp.tool()
async def list_instances() -> dict[str, Any]:
    """List all active managed kitty instances.

    Returns:
        Dictionary with success status and instances list
    """
    logger.info("listing_instances")

    instances = await state_manager.list_instances()

    return {
        "success": True,
        "instances": [
            {
                "app_id": inst.app_id,
                "socket_path": inst.socket_path,
                "pid": inst.pid,
                "created_at": inst.created_at.isoformat(),
            }
            for inst in instances
        ],
    }
