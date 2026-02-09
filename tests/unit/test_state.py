"""Unit tests for state management."""

import pytest
from pathlib import Path

from kitty_mcp.state import KittyInstance, StateManager
from kitty_mcp.exceptions import InstanceNotFoundError, InstanceLimitError


class TestKittyInstance:
    """Tests for KittyInstance model."""

    def test_creation(self):
        instance = KittyInstance(
            app_id="test",
            socket_path="/tmp/test.sock",
            pid=1234,
        )
        assert instance.app_id == "test"
        assert instance.socket_path == "/tmp/test.sock"
        assert instance.pid == 1234


class TestStateManager:
    """Tests for StateManager."""

    @pytest.fixture
    async def state_manager(self, tmp_path):
        return StateManager(
            state_file=tmp_path / "state.json",
            max_instances=3,
        )

    @pytest.mark.asyncio
    async def test_add_and_get_instance(self, tmp_path):
        manager = StateManager(state_file=tmp_path / "state.json", max_instances=3)
        instance = KittyInstance(app_id="test", socket_path="/tmp/test.sock")

        await manager.add_instance(instance)
        retrieved = await manager.get_instance("test")

        assert retrieved is not None
        assert retrieved.app_id == "test"
        assert retrieved.socket_path == "/tmp/test.sock"

    @pytest.mark.asyncio
    async def test_get_nonexistent_instance(self, tmp_path):
        manager = StateManager(state_file=tmp_path / "state.json", max_instances=3)
        retrieved = await manager.get_instance("nonexistent")
        assert retrieved is None

    @pytest.mark.asyncio
    async def test_instance_limit(self, tmp_path):
        manager = StateManager(state_file=tmp_path / "state.json", max_instances=2)

        await manager.add_instance(KittyInstance(app_id="a", socket_path="/tmp/a.sock"))
        await manager.add_instance(KittyInstance(app_id="b", socket_path="/tmp/b.sock"))

        with pytest.raises(InstanceLimitError):
            await manager.add_instance(KittyInstance(app_id="c", socket_path="/tmp/c.sock"))

    @pytest.mark.asyncio
    async def test_remove_instance(self, tmp_path):
        manager = StateManager(state_file=tmp_path / "state.json", max_instances=3)
        instance = KittyInstance(app_id="test", socket_path="/tmp/test.sock")

        await manager.add_instance(instance)
        await manager.remove_instance("test")

        retrieved = await manager.get_instance("test")
        assert retrieved is None

    @pytest.mark.asyncio
    async def test_remove_nonexistent_instance(self, tmp_path):
        manager = StateManager(state_file=tmp_path / "state.json", max_instances=3)

        with pytest.raises(InstanceNotFoundError):
            await manager.remove_instance("nonexistent")

    @pytest.mark.asyncio
    async def test_list_instances(self, tmp_path):
        manager = StateManager(state_file=tmp_path / "state.json", max_instances=3)

        await manager.add_instance(KittyInstance(app_id="a", socket_path="/tmp/a.sock"))
        await manager.add_instance(KittyInstance(app_id="b", socket_path="/tmp/b.sock"))

        instances = await manager.list_instances()
        assert len(instances) == 2
        app_ids = {i.app_id for i in instances}
        assert app_ids == {"a", "b"}

    @pytest.mark.asyncio
    async def test_is_at_limit(self, tmp_path):
        manager = StateManager(state_file=tmp_path / "state.json", max_instances=2)

        assert not await manager.is_at_limit()

        await manager.add_instance(KittyInstance(app_id="a", socket_path="/tmp/a.sock"))
        assert not await manager.is_at_limit()

        await manager.add_instance(KittyInstance(app_id="b", socket_path="/tmp/b.sock"))
        assert await manager.is_at_limit()

    @pytest.mark.asyncio
    async def test_instance_exists(self, tmp_path):
        manager = StateManager(state_file=tmp_path / "state.json", max_instances=3)

        assert not await manager.instance_exists("test")

        await manager.add_instance(KittyInstance(app_id="test", socket_path="/tmp/test.sock"))
        assert await manager.instance_exists("test")
