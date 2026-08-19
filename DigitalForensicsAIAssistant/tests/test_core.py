import csv
import unittest
from pathlib import Path
from types import SimpleNamespace

from tracelens.assistant import format_context, local_summary
from tracelens.demo import generate_demo_case
from tracelens.parser import parse_file


class TraceLensTests(unittest.TestCase):
    scratch = Path(__file__).parent / "scratch"

    def test_demo_has_3200_records_and_incident(self):
        path = generate_demo_case(self.scratch)
        records = parse_file(path)
        self.assertEqual(3200, len(records))
        self.assertTrue(any("Base64" in item.message for item in records))
        self.assertEqual("E000001", records[0].evidence_id)

    def test_csv_normalizes_aliases_and_preserves_extra_fields(self):
        path = self.scratch / "browser.csv"
        with path.open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fieldnames=["time", "category", "username", "url"])
            writer.writeheader(); writer.writerow({"time": "2026-01-01", "category": "visit", "username": "marie", "url": "https://example.test"})
        record = parse_file(path)[0]
        self.assertEqual("2026-01-01", record.timestamp)
        self.assertEqual("visit", record.event_type)
        self.assertIn("url=https://example.test", record.message)

    def test_summary_preserves_evidence_citations(self):
        doc = SimpleNamespace(page_content="Observation: suspicious process\nOrigin: demo.csv:1", metadata={"evidence_id": "E000777"})
        results = [(doc, 0.91)]
        self.assertIn("[E000777]", local_summary("what happened", results))
        self.assertIn("E000777", format_context(results))


if __name__ == "__main__":
    unittest.main()
