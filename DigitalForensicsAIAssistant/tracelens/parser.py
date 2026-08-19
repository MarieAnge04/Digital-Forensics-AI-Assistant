from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path
from typing import Any, Iterable

from .models import EvidenceRecord


FIELD_ALIASES = {
    "time": "timestamp", "datetime": "timestamp", "date": "timestamp",
    "type": "event_type", "category": "event_type", "event": "event_type",
    "computer": "host", "hostname": "host", "device": "host",
    "username": "user", "account": "user", "level": "severity",
    "description": "message", "details": "message", "text": "message",
}


def _stable_id(path: Path, line: int, data: dict[str, Any]) -> str:
    supplied = data.get("evidence_id") or data.get("id")
    if supplied:
        return str(supplied)
    seed = f"{path.resolve()}|{line}|{json.dumps(data, sort_keys=True, default=str)}"
    return "E" + hashlib.sha256(seed.encode("utf-8")).hexdigest()[:10].upper()


def _normalize(path: Path, line: int, raw: dict[str, Any]) -> EvidenceRecord:
    data = {FIELD_ALIASES.get(str(k).strip().lower(), str(k).strip().lower()): v for k, v in raw.items()}
    known = {"evidence_id", "id", "timestamp", "source", "event_type", "message", "user", "host", "severity"}
    extras = [f"{k}={v}" for k, v in data.items() if k not in known and v not in (None, "")]
    message = str(data.get("message") or "").strip()
    if extras:
        message = (message + "; " if message else "") + "; ".join(extras)
    return EvidenceRecord(
        evidence_id=_stable_id(path, line, data),
        timestamp=str(data.get("timestamp") or "unknown"),
        source=str(data.get("source") or path.stem),
        event_type=str(data.get("event_type") or "generic"),
        message=message or "(empty record)",
        user=str(data.get("user") or "unknown"),
        host=str(data.get("host") or "unknown"),
        severity=str(data.get("severity") or "info"),
        origin_file=path.name,
        line_number=line,
    )


def parse_file(filename: str | Path) -> list[EvidenceRecord]:
    path = Path(filename)
    suffix = path.suffix.lower()
    rows: Iterable[dict[str, Any]]
    if suffix == ".csv":
        with path.open("r", encoding="utf-8-sig", errors="replace", newline="") as stream:
            rows = list(csv.DictReader(stream))
    elif suffix == ".jsonl":
        with path.open("r", encoding="utf-8-sig", errors="replace") as stream:
            rows = [json.loads(line) for line in stream if line.strip()]
    elif suffix == ".json":
        payload = json.loads(path.read_text(encoding="utf-8-sig", errors="replace"))
        rows = payload.get("records", []) if isinstance(payload, dict) else payload
        if not isinstance(rows, list):
            raise ValueError("JSON evidence must be a list or contain a 'records' list")
    elif suffix in {".log", ".txt"}:
        with path.open("r", encoding="utf-8-sig", errors="replace") as stream:
            rows = [{"message": line.strip(), "source": path.stem} for line in stream if line.strip()]
    else:
        raise ValueError(f"Unsupported evidence type: {suffix}")
    return [_normalize(path, index, row if isinstance(row, dict) else {"message": row}) for index, row in enumerate(rows, 1)]

