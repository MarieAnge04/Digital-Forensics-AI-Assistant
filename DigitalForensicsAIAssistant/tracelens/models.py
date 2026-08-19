from __future__ import annotations

from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class EvidenceRecord:
    evidence_id: str
    timestamp: str
    source: str
    event_type: str
    message: str
    user: str = "unknown"
    host: str = "unknown"
    severity: str = "info"
    origin_file: str = ""
    line_number: int = 0

    def searchable_text(self) -> str:
        return (
            f"Evidence {self.evidence_id}\nTimestamp: {self.timestamp}\n"
            f"Source: {self.source}\nEvent type: {self.event_type}\n"
            f"User: {self.user}\nHost: {self.host}\nSeverity: {self.severity}\n"
            f"Observation: {self.message}\nOrigin: {self.origin_file}:{self.line_number}"
        )

    def metadata(self) -> dict[str, str | int]:
        data = asdict(self)
        data.pop("message")
        return data

