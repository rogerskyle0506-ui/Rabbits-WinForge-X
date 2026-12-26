"""Thread-safe Event Bus with automatic dead-widget cleanup so destroyed views never crash or lag."""

from __future__ import annotations

import threading
from typing import Any, Callable


class EventBus:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        # Each entry: (callback, optional_owner_widget)
        self._subscribers: dict[str, list[tuple[Callable[[Any], None], Any]]] = {}
        self._tk_root: Any = None

    def bind_root(self, root: Any) -> None:
        self._tk_root = root

    def subscribe(self, topic: str, callback: Callable[[Any], None], owner: Any = None) -> None:
        with self._lock:
            lst = self._subscribers.setdefault(topic, [])
            if not any(cb is callback for cb, _ in lst):
                lst.append((callback, owner))

    def unsubscribe_owner(self, owner: Any) -> None:
        with self._lock:
            for topic, lst in self._subscribers.items():
                self._subscribers[topic] = [(cb, ow) for cb, ow in lst if ow is not owner]

    def clear(self) -> None:
        with self._lock:
            self._subscribers.clear()

    def publish(self, topic: str, payload: Any = None) -> None:
        with self._lock:
            entries = list(self._subscribers.get(topic, []))

        def _dispatch_all() -> None:
            dead_owners: list[Any] = []
            for cb, owner in entries:
                if owner is not None:
                    try:
                        if not owner.winfo_exists():
                            dead_owners.append(owner)
                            continue
                    except Exception:
                        dead_owners.append(owner)
                        continue
                try:
                    cb(payload)
                except Exception:
                    pass
            if dead_owners:
                with self._lock:
                    cur = self._subscribers.get(topic, [])
                    self._subscribers[topic] = [(c, o) for c, o in cur if o not in dead_owners]

        if self._tk_root is not None:
            try:
                self._tk_root.after(0, _dispatch_all)
                return
            except Exception:
                pass
        _dispatch_all()


bus = EventBus()
