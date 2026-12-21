from __future__ import annotations

import threading
from collections import deque
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable
from uuid import uuid4

from ..utils import append_jsonl


def _audit_value(value: Any, key: str = "") -> Any:
    sensitive = {"secret", "token", "password", "authorization", "api_key", "apikey"}
    if any(marker in key.lower() for marker in sensitive):
        return "[REDACTED]"
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, dict):
        return {str(item_key): _audit_value(item, str(item_key)) for item_key, item in value.items() if not str(item_key).startswith("_")}
    if isinstance(value, (list, tuple)):
        return [_audit_value(item) for item in value]
    if hasattr(value, "to_dict"):
        return _audit_value(value.to_dict())
    return f"<{type(value).__name__}>"


class FIFOMessageBus:
    def __init__(self, message_log: Path, result_log: Path):
        self.message_log = message_log
        self.result_log = result_log
        self._queue: deque[dict[str, Any]] = deque()
        self._handlers: dict[str, Callable[[dict[str, Any]], dict[str, Any]]] = {}
        self._sequence = 0
        self._lock = threading.Lock()

    def register(self, department: str, handler: Callable[[dict[str, Any]], dict[str, Any]]) -> None:
        self._handlers[department] = handler

    def send(self, department: str, payload: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            self._sequence += 1
            message = {
                "message_id": str(uuid4()),
                "sequence": self._sequence,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "department": department,
                "run_id": payload.get("run_id"),
                "video_id": payload.get("video_id"),
                "payload": _audit_value(payload),
            }
            self._queue.append(message)
            while self._queue:
                current = self._queue.popleft()
                append_jsonl(self.message_log, current)
                try:
                    result = self._handlers[current["department"]](payload)
                    record = {
                        "message_id": current["message_id"],
                        "sequence": current["sequence"],
                        "timestamp": datetime.now(timezone.utc).isoformat(),
                        "department": current["department"],
                        "status": result.get("status", "unknown"),
                        "result": _audit_value(result),
                    }
                    append_jsonl(self.result_log, record)
                    return result
                except Exception as exc:
                    append_jsonl(self.result_log, {
                        "message_id": current["message_id"],
                        "sequence": current["sequence"],
                        "timestamp": datetime.now(timezone.utc).isoformat(),
                        "department": current["department"],
                        "status": "error",
                        "error_type": type(exc).__name__,
                        "error": str(exc),
                    })
                    raise
