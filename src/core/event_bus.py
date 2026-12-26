"""Thread-safe Event Bus so tabs stay synchronized after every fix or toggle."""

from __future__ import annotations

import threading
from typing import Any, Callable


class EventBus:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._subscribers: dict[str, list[Callable[[Any], None]]] = {}
        self._tk_root: Any = None

    def bind_root(self, root: Any) -> None:
        self._tk_root = root

    def subscribe(self, topic: str, callback: Callable[[Any], None]) -> None:
        with self._lock:
            self._subscribers.setdefault(topic, [])
            if callback not in self._subscribers[topic]:
                self._subscribers[topic].append(callback)

    def publish(self, topic: str, payload: Any = None) -> None:
        with self._lock:
            callbacks = list(self._subscribers.get(topic, []))
        for cb in callbacks:
            if self._tk_root is not None:
                try:
                    self._tk_root.after(0, lambda fn=cb, data=payload: fn(data))
                    continue
                except Exception:
                    pass
            try:
                cb(payload)
            except Exception:
                pass


bus = EventBus()
