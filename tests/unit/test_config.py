"""Unit tests for configuration management."""

import pytest
from pathlib import Path

from kitty_mcp.config import Config, KittyConfig, LoggingConfig


class TestLoggingConfig:
    """Tests for LoggingConfig."""

    def test_default_level(self):
        config = LoggingConfig()
        assert config.level == "INFO"

    def test_valid_levels(self):
        for level in ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]:
            config = LoggingConfig(level=level)
            assert config.level == level

    def test_invalid_level(self):
        with pytest.raises(ValueError):
            LoggingConfig(level="INVALID")


class TestKittyConfig:
    """Tests for KittyConfig."""

    def test_defaults(self):
        config = KittyConfig()
        assert config.launch_timeout == 30
        assert config.socket_timeout == 10
        assert config.command_timeout == 30
        assert "--detach" in config.default_args


class TestConfig:
    """Tests for main Config."""

    def test_defaults(self):
        config = Config()
        assert config.max_instances == 10
        assert config.socket_permissions == "0600"
        assert isinstance(config.logging, LoggingConfig)
        assert isinstance(config.kitty, KittyConfig)

    def test_socket_permissions_validation(self):
        # Valid permissions
        config = Config(socket_permissions="0600")
        assert config.socket_permissions == "0600"

        config = Config(socket_permissions="0777")
        assert config.socket_permissions == "0777"

        # Invalid permissions
        with pytest.raises(ValueError):
            Config(socket_permissions="invalid")

        with pytest.raises(ValueError):
            Config(socket_permissions="999")

    def test_max_instances_validation(self):
        # Valid
        config = Config(max_instances=1)
        assert config.max_instances == 1

        config = Config(max_instances=100)
        assert config.max_instances == 100

        # Invalid - too low
        with pytest.raises(ValueError):
            Config(max_instances=0)

        # Invalid - too high
        with pytest.raises(ValueError):
            Config(max_instances=101)

    def test_get_socket_path(self):
        config = Config(socket_dir="/tmp/test")
        path = config.get_socket_path("myapp")
        assert path == "/tmp/test/myapp.sock"

    def test_model_dump_json(self):
        config = Config()
        json_str = config.model_dump_json()
        assert '"max_instances":' in json_str
        assert '"socket_permissions":' in json_str
