"""Append-only audit log for agent and tracker actions.

Every agent run and tracker mutation is recorded as a JSON line in
``data/audit.log`` so you can always review what the portal did.
"""

from __future__ import annotations

import json
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict


class AuditLogger:
    """Thread-safe append-only JSONL audit logger."""

    def __init__(self, log_path: Path) -> None:
        self.log_path = Path(log_path)
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()

    def log(self, action: str, **details: Any) -> None:
        """Append one audit entry. Never raises - auditing must not break the app."""
        entry: Dict[str, Any] = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "action": action,
        }
        entry.update(details)
        try:
            with self._lock, self.log_path.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(entry, ensure_ascii=False, default=str) + "\n")
        except Exception:  # pragma: no cover - defensive
            pass

    def recent(self, limit: int = 100) -> list[Dict[str, Any]]:
        """Return the most recent audit entries (newest last)."""
        try:
            lines = self.log_path.read_text(encoding="utf-8").splitlines()
        except FileNotFoundError:
            return []
        entries = []
        for line in lines[-limit:]:
            try:
                entries.append(json.loads(line))
            except json.JSONDecodeError:
                continue
        return entries
