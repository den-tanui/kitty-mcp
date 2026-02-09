"""Configuration management for kitty-mcp."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field, field_validator


class LoggingConfig(BaseModel):
    """Logging configuration."""

    level: str = "INFO"
    format: str = "json"
    output: str = "stderr"

    @field_validator("level")
    @classmethod
    def validate_level(cls, v: str) -> str:
        valid_levels = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
        if v.upper() not in valid_levels:
            raise ValueError(f"Invalid log level: {v}. Must be one of {valid_levels}")
        return v.upper()


class KittyConfig(BaseModel):
    """Kitty-specific configuration."""

    default_args: list[str] = Field(default_factory=lambda: ["--detach"])
    launch_timeout: int = 30
    socket_timeout: int = 10
    command_timeout: int = 30


class Config(BaseModel):
    """Main configuration for kitty-mcp."""

    socket_dir: str = Field(default_factory=lambda: f"/tmp/kitty-mcp-{os.getuid()}")
    state_file: str = Field(default_factory=lambda: f"/tmp/kitty-mcp-{os.getuid()}/state.json")
    max_instances: int = 10
    socket_permissions: str = "0600"
    logging: LoggingConfig = Field(default_factory=LoggingConfig)
    kitty: KittyConfig = Field(default_factory=KittyConfig)

    @field_validator("socket_permissions")
    @classmethod
    def validate_socket_permissions(cls, v: str) -> str:
        """Validate socket permissions are valid octal string."""
        try:
            int(v, 8)
        except ValueError as e:
            raise ValueError(f"Invalid socket permissions: {v}. Must be valid octal string.") from e
        return v

    @field_validator("max_instances")
    @classmethod
    def validate_max_instances(cls, v: int) -> int:
        """Validate max_instances is positive."""
        if v < 1:
            raise ValueError("max_instances must be at least 1")
        if v > 100:
            raise ValueError("max_instances cannot exceed 100")
        return v

    def get_socket_path(self, app_id: str) -> str:
        """Get the socket path for an app_id."""
        return str(Path(self.socket_dir) / f"{app_id}.sock")

    def model_dump_json(self, **kwargs: Any) -> str:
        """Dump config to JSON string."""
        return json.dumps(self.model_dump(), indent=2)

    @classmethod
    def load(cls, config_path: Path | str | None = None) -> Config:
        """Load configuration from file.

        Args:
            config_path: Path to config file. If None, uses default locations
                        or environment variable KITTY_MCP_CONFIG.

        Returns:
            Config instance with loaded or default values.
        """
        # Determine config file path
        if config_path is None:
            config_path = os.environ.get("KITTY_MCP_CONFIG")
            if config_path is None:
                # Try default locations
                home = Path.home()
                default_paths = [
                    home / ".config" / "kitty-mcp" / "config.json",
                    home / ".kitty-mcp.json",
                    Path("config.json"),
                ]
                for path in default_paths:
                    if path.exists():
                        config_path = path
                        break

        # Load from file if found
        if config_path and Path(config_path).exists():
            with open(config_path, encoding="utf-8") as f:
                data = json.load(f)
            return cls.model_validate(data)

        # Return defaults
        return cls()

    def save(self, config_path: Path | str) -> None:
        """Save configuration to file."""
        path = Path(config_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(self.model_dump_json())
