import time
import threading
from typing import Any, Optional


class UserTTLCache:
    """
    Thread-safe, Redis-style in-memory TTL cache strictly isolated per user (telegram_id).
    Keys are namespaced as '{telegram_id}:{key}' so separate users never overlap.
    """

    def __init__(self, default_ttl: int = 600):
        self._store = {}
        self._lock = threading.Lock()
        self.default_ttl = default_ttl

    def _make_key(self, telegram_id: int, key: str) -> str:
        return f"{telegram_id}:{key}"

    def set(self, telegram_id: int, key: str, value: Any, ttl: Optional[int] = None) -> None:
        expires_at = time.time() + (ttl if ttl is not None else self.default_ttl)
        namespaced_key = self._make_key(telegram_id, key)
        with self._lock:
            self._store[namespaced_key] = (value, expires_at)

    def get(self, telegram_id: int, key: str) -> Optional[Any]:
        namespaced_key = self._make_key(telegram_id, key)
        with self._lock:
            entry = self._store.get(namespaced_key)
            if not entry:
                return None
            value, expires_at = entry
            if time.time() > expires_at:
                del self._store[namespaced_key]
                return None
            return value

    def delete(self, telegram_id: int, key: str) -> None:
        namespaced_key = self._make_key(telegram_id, key)
        with self._lock:
            self._store.pop(namespaced_key, None)

    def clear_user(self, telegram_id: int) -> None:
        prefix = f"{telegram_id}:"
        with self._lock:
            keys_to_delete = [k for k in self._store if k.startswith(prefix)]
            for k in keys_to_delete:
                del self._store[k]


# Global per-user isolated cache instance (10-minute default TTL)
user_cache = UserTTLCache(default_ttl=600)
