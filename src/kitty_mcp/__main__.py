"""Entry point for kitty-mcp server."""

from __future__ import annotations

from pathlib import Path

from kitty_mcp.config import Config
from kitty_mcp.logging import configure_logging, get_logger
from kitty_mcp.state import StateManager
from kitty_mcp import server


def main() -> None:
    """Main entry point for kitty-mcp server."""
    # Load configuration
    config = Config.load()

    # Configure logging
    configure_logging(config.logging.level)
    logger = get_logger(__name__)

    logger.info("starting_kitty_mcp_server", version="0.1.0")

    # Initialize state manager
    state_manager = StateManager(
        state_file=Path(config.state_file),
        max_instances=config.max_instances,
    )

    # Inject into server module
    server.config = config
    server.state_manager = state_manager

    # Run server
    logger.info("server_initialized", max_instances=config.max_instances)
    server.mcp.run()


if __name__ == "__main__":
    main()
