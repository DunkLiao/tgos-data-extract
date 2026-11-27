from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

DONE_STATUSES = {"completed", "expired"}


class StateStore:
    def __init__(self, state_path: Path):
        self.path = Path(state_path)
        self.data: dict[str, dict[str, Any]] = {"processed_messages": {}, "processed_jobs": {}}
        if self.path.exists():
            try:
                loaded = json.loads(self.path.read_text(encoding="utf-8"))
                for k in self.data:
                    self.data[k] = loaded.get(k, {})
            except (json.JSONDecodeError, OSError):
                pass

    def _save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(self.path.suffix + ".tmp")
        tmp.write_text(json.dumps(self.data, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(tmp, self.path)

    def is_message_processed(self, message_id: str) -> bool:
        return self.data["processed_messages"].get(message_id, {}).get("status") in DONE_STATUSES

    def is_job_processed(self, job_id: str) -> bool:
        return self.data["processed_jobs"].get(job_id, {}).get("status") in DONE_STATUSES

    def record_message(self, message_id: str, status: str, **extra: Any) -> None:
        self.data["processed_messages"][message_id] = {
            "status": status, "updated_at": datetime.now().isoformat(timespec="seconds"), **extra,
        }
        self._save()

    def record_job(self, job_id: str, status: str, **extra: Any) -> None:
        self.data["processed_jobs"][job_id] = {
            "status": status, "updated_at": datetime.now().isoformat(timespec="seconds"), **extra,
        }
        self._save()
