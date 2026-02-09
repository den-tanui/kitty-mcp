"""Kitty remote control command wrappers."""

from __future__ import annotations

import asyncio
import json
import os
from pathlib import Path
from typing import TYPE_CHECKING

from kitty_mcp.exceptions import KittyCommandError
from kitty_mcp.logging import get_logger

logger = get_logger(__name__)


async def _run_kitten(
    socket_path: str,
    command: str,
    args: list[str],
    timeout: int = 30,
) -> tuple[int, str, str]:
    """Run kitten @ command with timeout.

    Args:
        socket_path: Path to kitty Unix socket
        command: RC command name
        args: Additional arguments
        timeout: Timeout in seconds

    Returns:
        Tuple of (returncode, stdout, stderr)

    Raises:
        TimeoutError: If command times out
        KittyCommandError: If command fails
    """
    cmd = ["kitten", "@", "--to", f"unix:{socket_path}", command] + args

    logger.debug("running_kitten_command", command=command, socket_path=socket_path)

    proc = None
    try:
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )

        stdout, stderr = await asyncio.wait_for(
            proc.communicate(),
            timeout=timeout,
        )

        stdout_str = stdout.decode() if stdout else ""
        stderr_str = stderr.decode() if stderr else ""

        return proc.returncode or 0, stdout_str, stderr_str

    except TimeoutError:
        if proc is not None:
            proc.kill()
        raise TimeoutError(f"Command '{command}' timed out after {timeout}s") from None


def set_socket_permissions(socket_path: str, permissions: str = "0600") -> None:
    """Set Unix socket file permissions.

    Args:
        socket_path: Path to socket file
        permissions: Octal permission string (default: 0600)
    """
    mode = int(permissions, 8)
    os.chmod(socket_path, mode)
    logger.debug("socket_permissions_set", socket_path=socket_path, mode=permissions)


async def kitty_launch(
    socket_path: str,
    working_dir: str,
    app_id: str,
    timeout: int = 30,
    socket_permissions: str = "0600",
) -> dict:
    """Launch kitty with remote control enabled.

    Args:
        socket_path: Path for kitty Unix socket
        working_dir: Working directory for kitty
        app_id: App ID for window identification (--app-id)
        timeout: Timeout for socket creation
        socket_permissions: Socket file permissions

    Returns:
        Dictionary with success, socket_path, pid

    Raises:
        SocketError: If socket creation fails
        TimeoutError: If kitty doesn't start in time
    """
    # Remove old socket if exists
    if os.path.exists(socket_path):
        os.remove(socket_path)
        logger.debug("removed_old_socket", socket_path=socket_path)

    # Ensure socket directory exists
    socket_dir = Path(socket_path).parent
    socket_dir.mkdir(parents=True, exist_ok=True)

    # Build kitty command with --app-id
    cmd = [
        "kitty",
        f"--app-id={app_id}",
        f"--title={app_id}",
        f"--directory={working_dir}",
        "-o",
        "allow_remote_control=yes",
        f"--listen-on=unix:{socket_path}",
        "--detach",
    ]

    logger.info("launching_kitty", app_id=app_id, socket_path=socket_path, working_dir=working_dir)

    try:
        # Launch kitty
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )

        # Wait for socket to be created
        start_time = asyncio.get_event_loop().time()
        while not os.path.exists(socket_path):
            if asyncio.get_event_loop().time() - start_time > timeout:
                proc.kill()
                raise TimeoutError(f"Socket not created within {timeout}s")
            await asyncio.sleep(0.1)

        # Set socket permissions
        set_socket_permissions(socket_path, socket_permissions)

        # Get PID
        pid = None
        try:
            result = await asyncio.create_subprocess_exec(
                "pgrep",
                "-f",
                f"--app-id={app_id}",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout, _ = await result.communicate()
            if result.returncode == 0:
                pids = stdout.decode().strip().split("\n")
                if pids and pids[0]:
                    pid = int(pids[0])
        except Exception as e:
            logger.warning("pid_detection_failed", error=str(e))

        logger.info("kitty_launched", app_id=app_id, socket_path=socket_path, pid=pid)

        return {
            "success": True,
            "socket_path": socket_path,
            "pid": pid,
        }

    except Exception as e:
        logger.error("kitty_launch_failed", app_id=app_id, error=str(e))
        raise


async def send_text(
    socket_path: str,
    text: str,
    match: str | None = None,
    timeout: int = 30,
) -> dict:
    """Send text to kitty window.

    Args:
        socket_path: Path to kitty Unix socket
        text: Text to send
        match: Window matching criteria
        timeout: Command timeout

    Returns:
        Dictionary with success status
    """
    args = []
    if match:
        args.extend(["--match", match])
    args.append(text)

    returncode, stdout, stderr = await _run_kitten(socket_path, "send-text", args, timeout)

    if returncode != 0:
        raise KittyCommandError(
            f"send-text failed: {stderr}",
            returncode=returncode,
            stderr=stderr,
        )

    return {"success": True}


async def send_key(
    socket_path: str,
    keys: str,
    match: str | None = None,
    timeout: int = 30,
) -> dict:
    """Send key combination to kitty window.

    Args:
        socket_path: Path to kitty Unix socket
        keys: Key combination (e.g., "ctrl+c")
        match: Window matching criteria
        timeout: Command timeout

    Returns:
        Dictionary with success status
    """
    args = []
    if match:
        args.extend(["--match", match])
    args.append(keys)

    returncode, stdout, stderr = await _run_kitten(socket_path, "send-key", args, timeout)

    if returncode != 0:
        raise KittyCommandError(
            f"send-key failed: {stderr}",
            returncode=returncode,
            stderr=stderr,
        )

    return {"success": True}


async def launch_window(
    socket_path: str,
    command: list[str],
    cwd: str | None = None,
    timeout: int = 30,
) -> dict:
    """Launch new window in kitty instance.

    Args:
        socket_path: Path to kitty Unix socket
        command: Command to run
        cwd: Working directory
        timeout: Command timeout

    Returns:
        Dictionary with success status and window_id
    """
    args = ["--type=window"]
    if cwd:
        args.extend(["--cwd", cwd])
    args.extend(command)

    returncode, stdout, stderr = await _run_kitten(socket_path, "launch", args, timeout)

    if returncode != 0:
        raise KittyCommandError(
            f"launch failed: {stderr}",
            returncode=returncode,
            stderr=stderr,
        )

    # Parse window_id from stdout if available
    window_id = stdout.strip() if stdout else None

    return {
        "success": True,
        "window_id": window_id,
    }


async def get_scrollback(
    socket_path: str,
    extent: str = "all",
    ansi: bool = False,
    match: str | None = None,
    timeout: int = 30,
) -> str:
    """Get scrollback buffer content.

    Args:
        socket_path: Path to kitty Unix socket
        extent: What to get (all, screen, last_cmd_output, etc.)
        ansi: Include ANSI codes
        match: Window matching criteria
        timeout: Command timeout

    Returns:
        Scrollback content as string
    """
    args = [f"--extent={extent}"]
    if ansi:
        args.append("--ansi")
    if match:
        args.extend(["--match", match])

    returncode, stdout, stderr = await _run_kitten(socket_path, "get-text", args, timeout)

    if returncode != 0:
        raise KittyCommandError(
            f"get-text failed: {stderr}",
            returncode=returncode,
            stderr=stderr,
        )

    return stdout


async def close_window(
    socket_path: str,
    match: str | None = None,
    force: bool = False,
    timeout: int = 30,
) -> dict:
    """Close kitty window(s).

    Args:
        socket_path: Path to kitty Unix socket
        match: Window matching criteria
        force: Force close
        timeout: Command timeout

    Returns:
        Dictionary with success status
    """
    args = []
    if match:
        args.extend(["--match", match])
    if force:
        args.append("--force")

    returncode, stdout, stderr = await _run_kitten(socket_path, "close-window", args, timeout)

    if returncode != 0:
        raise KittyCommandError(
            f"close-window failed: {stderr}",
            returncode=returncode,
            stderr=stderr,
        )

    return {"success": True}


async def list_windows(
    socket_path: str,
    timeout: int = 30,
) -> list[dict]:
    """List all windows in kitty instance.

    Args:
        socket_path: Path to kitty Unix socket
        timeout: Command timeout

    Returns:
        List of window dictionaries
    """
    returncode, stdout, stderr = await _run_kitten(socket_path, "ls", [], timeout)

    if returncode != 0:
        raise KittyCommandError(
            f"ls failed: {stderr}",
            returncode=returncode,
            stderr=stderr,
        )

    try:
        data = json.loads(stdout)
        # Extract windows from nested structure
        windows = []
        for os_window in data.get("os_windows", []):
            for tab in os_window.get("tabs", []):
                for window in tab.get("windows", []):
                    windows.append(window)
        return windows
    except json.JSONDecodeError as e:
        raise KittyCommandError(
            f"Failed to parse ls output: {e}",
            returncode=returncode,
            stderr=stderr,
        ) from e
