from __future__ import annotations

import csv
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path


def generate_demo_case(directory: str | Path, count: int = 3200) -> Path:
    target = Path(directory)
    target.mkdir(parents=True, exist_ok=True)
    output = target / "demo_forensic_records.csv"
    rng = random.Random(42)
    start = datetime(2026, 3, 18, 8, 0, tzinfo=timezone.utc)
    normal = [
        ("browser", "browser_visit", "Visited https://intranet.example/dashboard"),
        ("auth", "login_success", "Interactive login succeeded from 10.20.4.18"),
        ("system", "service_status", "Windows Update service health check completed"),
        ("file", "file_access", "Opened quarterly-planning.xlsx"),
        ("network", "dns_query", "Resolved api.office.example to 10.30.8.12"),
    ]
    incident = {
        1740: ("browser", "browser_download", "Downloaded invoice_review.zip from hxxps://files-update.example/invoice_review.zip"),
        1744: ("process", "process_start", "WINWORD.EXE launched powershell.exe with hidden window flags"),
        1747: ("powershell", "script_block", "PowerShell decoded a Base64 command and wrote C:\\Users\\mversini\\AppData\\Local\\Temp\\sync.ps1"),
        1751: ("network", "outbound_connection", "powershell.exe connected to 198.51.100.77:443"),
        1756: ("persistence", "scheduled_task", "Created scheduled task UpdateSync executing sync.ps1 at user logon"),
        1762: ("auth", "login_failure", "Five failed login attempts for user mversini from 203.0.113.42"),
        1770: ("system", "defender_alert", "Behavior monitoring flagged suspicious PowerShell execution"),
    }
    fields = ["evidence_id", "timestamp", "source", "event_type", "user", "host", "severity", "message"]
    with output.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for index in range(count):
            source, event_type, message = incident.get(index, rng.choice(normal))
            writer.writerow({
                "evidence_id": f"E{index + 1:06d}",
                "timestamp": (start + timedelta(seconds=index * 17)).isoformat(),
                "source": source,
                "event_type": event_type,
                "user": "mversini" if index % 7 else "SYSTEM",
                "host": "FIN-WS-042",
                "severity": "high" if index in incident else "info",
                "message": message,
            })
    return output

