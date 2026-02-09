"""State management for kitty-mcp."""

from __future__ import annotations

import asyncio
import json
import os
from datetime import datetime
from pathlib import Path


from pydantic import BaseModel, ConfigDict, Field

from kitty_mcp.exceptions import InstanceLimitError, InstanceNotFoundError
from kitty_mcp.logging import get_logger

logger = get_logger(__name__)


class KittyInstance(BaseModel):
    """Represents a managed kitty instance."""

    model_config = ConfigDict(frozen=False)

    app_id: str
    socket_path: str
    pid: int | None = None
    created_at: datetime = Field(default_factory=datetime.now)
    last_accessed: datetime = Field(default_factory=datetime.now)


class State(BaseModel):
    """Persistent state for kitty-mcp."""

    instances: dict[str, KittyInstance] = Field(default_factory=dict)
    version: str = "1.0"


class StateManager:
    """Manages persistent state with atomic writes."""

    def __init__(self, state_file: Path, max_instances: int = 10) -> None:
        self.state_file = Path(state_file)
        self.max_instances = max_instances
        self._cache: State | None = None
        self._lock = asyncio.Lock()

    async def load(self) -> State:
        """Load state from disk with caching."""
        if self._cache is not None:
            return self._cache

        if not self.state_file.exists():
            self._cache = State()
            return self._cache

        try:
            data = await asyncio.to_thread(self.state_file.read_text)
            parsed = json.loads(data)
            self._cache = State.model_validate(parsed)
            logger.debug(
                "state_loaded", file=str(self.state_file), instances=len(self._cache.instances)
            )
            return self._cache
        except Exception as e:
            logger.warning("state_load_failed", error=str(e), file=str(self.state_file))
            self._cache = State()
            return self._cache

    async def save(self, state: State) -> None:
        """Save state atomically to disk."""
        # Write to temp file first
        temp_file = self.state_file.with_suffix(".tmp")

        # Ensure directory exists
        await asyncio.to_thread(self.state_file.parent.mkdir, parents=True, exist_ok=True)

        # Write to temp file
        data = state.model_dump_json()
        await asyncio.to_thread(temp_file.write_text, data)

        # Atomic rename
        await asyncio.to_thread(temp_file.rename, self.state_file)

        self._cache = state
        logger.debug("state_saved", file=str(self.state_file), instances=len(state.instances))

    async def add_instance(self, instance: KittyInstance) -> None:
        """Add instance with limit check."""
        async with self._lock:
            state = await self.load()

            if len(state.instances) >= self.max_instances:
                raise InstanceLimitError(
                    f"Maximum instances ({self.max_instances}) reached. "
                    f"Close an existing instance before creating a new one."
                )

            if instance.app_id in state.instances:
                raise InstanceLimitError(f"Instance with app_id '{instance.app_id}' already exists")

            state.instances[instance.app_id] = instance
            await self.save(state)
            logger.info("instance_added", app_id=instance.app_id, pid=instance.pid)

    async def remove_instance(self, app_id: str) -> None:
        """Remove instance and clean up socket."""
        async with self._lock:
            state = await self.load()

            if app_id not in state.instances:
                raise InstanceNotFoundError(f"Instance '{app_id}' not found")

            instance = state.instances[app_id]

            # Clean up socket file
            try:
                if os.path.exists(instance.socket_path):
                    os.remove(instance.socket_path)
                    logger.debug("socket_removed", socket_path=instance.socket_path)
            except Exception as e:
                logger.warning(
                    "socket_cleanup_failed", socket_path=instance.socket_path, error=str(e)
                )

            del state.instances[app_id]
            await self.save(state)
            logger.info("instance_removed", app_id=app_id)

    async def get_instance(self, app_id: str) -> KittyInstance | None:
        """Get instance by app_id."""
        state = await self.load()
        instance = state.instances.get(app_id)
        if instance:
            # Update last accessed
            instance.last_accessed = datetime.now()
        return instance

    async def list_instances(self) -> list[KittyInstance]:
        """List all instances."""
        state = await self.load()
        return list(state.instances.values())

    async def is_at_limit(self) -> bool:
        """Check if at instance limit."""
        state = await self.load()
        return len(state.instances) >= self.max_instances

    async def instance_exists(self, app_id: str) -> bool:
        """Check if instance exists."""
        state = await self.load()
        return app_id in state.instances

    async def update_instance(self, app_id: str, **kwargs) -> None:
        """Update instance fields."""
        async with self._lock:
            state = await self.load()

            if app_id not in state.instances:
                raise InstanceNotFoundError(f"Instance '{app_id}' not found")

            instance = state.instances[app_id]
            for key, value in kwargs.items():
                if hasattr(instance, key):
                    setattr(instance, key, value)

            instance.last_accessed = datetime.now()
            await self.save(state)
            logger.debug("instance_updated", app_id=app_id, fields=list(kwargs.keys()))
