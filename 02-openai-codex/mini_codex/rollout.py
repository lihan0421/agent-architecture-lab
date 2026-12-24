"""Append-only JSONL Rollout writer & full replay reader.

Mirrors codex-rs/rollout/src/{recorder.rs, reverse_jsonl_scanner.rs}:
- Every event/submission gets a monotonic ordinal and timestamp.
- Thread-safe writes prevent torn JSON lines.
- Replay reads the entire log cleanly or tails the last N records.
"""

from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
import threading
import time
from typing import Any, Dict, List


@dataclass(frozen=True)
class RolloutRecord:
    ordinal: int
    kind: str
    submission_id: str
    payload: Dict[str, Any]
    timestamp: float

    def to_json(self) -> str:
        return json.dumps(
            {
                "ordinal": self.ordinal,
                "kind": self.kind,
                "submission_id": self.submission_id,
                "payload": self.payload,
                "timestamp": self.timestamp,
            },
            ensure_ascii=False,
            sort_keys=True,
        )


class RolloutStore:
    """Thread-safe append-only JSONL session log."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._ordinal = self._detect_next_ordinal()

    def _detect_next_ordinal(self) -> int:
        if not self.path.exists():
            return 0
        count = 0
        with self.path.open("r", encoding="utf-8") as fh:
            for line in fh:
                if line.strip():
                    count += 1
        return count

    def append(self, kind: str, submission_id: str, payload: Dict[str, Any]) -> RolloutRecord:
        with self._lock:
            rec = RolloutRecord(
                ordinal=self._ordinal,
                kind=kind,
                submission_id=submission_id,
                payload=payload,
                timestamp=time.time(),
            )
            with self.path.open("a", encoding="utf-8") as fh:
                fh.write(rec.to_json() + "\n")
                fh.flush()
            self._ordinal += 1
            return rec

    def replay(self) -> List[RolloutRecord]:
        if not self.path.exists():
            return []
        records: List[RolloutRecord] = []
        with self.path.open("r", encoding="utf-8") as fh:
            for line in fh:
                raw = line.strip()
                if not raw:
                    continue
                obj = json.loads(raw)
                records.append(
                    RolloutRecord(
                        ordinal=int(obj["ordinal"]),
                        kind=str(obj["kind"]),
                        submission_id=str(obj["submission_id"]),
                        payload=dict(obj.get("payload", {})),
                        timestamp=float(obj.get("timestamp", 0.0)),
                    )
                )
        return records

    def tail(self, n: int = 10) -> List[RolloutRecord]:
        all_recs = self.replay()
        return all_recs[-n:] if n > 0 else []
