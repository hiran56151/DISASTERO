"""TTL cache abstraction supporting optional Redis with in-memory fallback."""

from __future__ import annotations

import json
import time
from threading import Lock
from typing import Any

from app.core.config import get_settings


class CacheBackend:
    def __init__(self) -> None:
        self._lock = Lock()
        self._mem: dict[str, tuple[float, Any]] = {}
        self._redis_client: Any = None
        settings = get_settings()
        if settings.REDIS_URL:
            try:
                import redis

                client = redis.Redis.from_url(settings.REDIS_URL, decode_responses=True, socket_connect_timeout=2)
                client.ping()
                self._redis_client = client
            except Exception:
                self._redis_client = None

    @property
    def backend_name(self) -> str:
        return "redis" if self._redis_client is not None else "in_memory_ttl"

    def get(self, key: str) -> Any | None:
        if self._redis_client is not None:
            try:
                raw = self._redis_client.get(key)
                return json.loads(raw) if raw is not None else None
            except Exception:
                pass
        with self._lock:
            item = self._mem.get(key)
            if not item:
                return None
            expires_at, val = item
            if time.time() > expires_at:
                self._mem.pop(key, None)
                return None
            return val

    def set(self, key: str, value: Any, ttl_seconds: int = 300) -> None:
        if self._redis_client is not None:
            try:
                self._redis_client.setex(key, ttl_seconds, json.dumps(value, default=str))
                return
            except Exception:
                pass
        with self._lock:
            self._mem[key] = (time.time() + ttl_seconds, value)

    def clear_prefix(self, prefix: str) -> None:
        with self._lock:
            keys = [k for k in self._mem if k.startswith(prefix)]
            for k in keys:
                self._mem.pop(k, None)


cache = CacheBackend()
