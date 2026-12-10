"""Phase 3 staging rules on small, labeled fixtures."""

from __future__ import annotations

import json
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

import pyarrow.parquet as pq
import openpyxl

from src.stage_sources import SCHEMA, make_puf_row, row_id, stage_supplemental, write_rows


SOURCE = {"source_id": "fixture", "raw_sha256": "0" * 64, "period": "2025 Q4"}
HEADERS = ["Dispute Line Item Type", "QPA", "Provider/Facility Offer",
           "Health Plan/Issuer Offer", "Prevailing Offer"]


class StageSourceTests(unittest.TestCase):
    def test_lineage_and_candidate_rules(self) -> None:
        row = make_puf_row(("Single", "10.25", "20", "5", "20"), HEADERS,
                           source=SOURCE, tab="QPA", number=2, group="qpa_and_offers")
        self.assertEqual(row["source_row_id"], row_id("fixture", "QPA", 2))
        self.assertTrue(row["monetary_candidate"])
        self.assertEqual(row["qpa"], Decimal("10.25"))
        component = make_puf_row(("Component Item or Service", "10", "20", "5", "20"), HEADERS,
                                 source=SOURCE, tab="QPA", number=3, group="qpa_and_offers")
        self.assertFalse(component["monetary_candidate"])
        self.assertEqual(component["monetary_screen_reason"], "not_single_item")

    def test_markers_and_zero_are_distinct(self) -> None:
        row = make_puf_row(("Single", "^", "0", "N/R", "20"), HEADERS,
                           source=SOURCE, tab="QPA", number=2, group="qpa_and_offers")
        self.assertIsNone(row["qpa"])
        self.assertEqual(row["provider_offer"], Decimal(0))
        self.assertIsNone(row["payer_offer"])
        states = json.loads(row["field_states_json"])
        self.assertEqual(states["QPA"], "suppressed")
        self.assertEqual(states["Health Plan/Issuer Offer"], "not_reported")

    def test_earliest_quarters_have_no_candidate(self) -> None:
        source = SOURCE | {"period": "2023 Q1"}
        row = make_puf_row(("Single", "10", "20", "5", "20"), HEADERS,
                           source=source, tab="QPA", number=2, group="qpa_and_offers")
        self.assertEqual(row["monetary_screen_reason"], "line_item_type_unavailable")

    def test_parquet_round_trip(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "fixture.parquet"
            count, reasons = write_rows(enumerate([("Single", "10", "20", "5", "20")], 2), path,
                                        SCHEMA, lambda raw, n: make_puf_row(raw, HEADERS,
                                        source=SOURCE, tab="QPA", number=n, group="qpa_and_offers"), 1)
            self.assertEqual(count, 1)
            self.assertEqual(reasons["candidate_only"], 1)
            table = pq.read_table(path)
            self.assertEqual(table.num_rows, 1)
            self.assertEqual(table["source_row_number"][0].as_py(), 2)

    def test_supplemental_repeated_heading_requires_complete_total(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            workbook = openpyxl.Workbook()
            sheet = workbook.active
            sheet.title = "Summary Tables"
            sheet.append(["Total Federal IDR disputes initiated", 10, 2, 12])
            sheet.append(["Total Federal IDR disputes initiated", 10, None, None])
            sheet.append(["Payment Determination Reached", 8, 1, 9])
            sheet.append(["Total Closed Disputes", 9, 2, 11])
            path = root / "supplemental.xlsx"
            workbook.save(path)
            source = SOURCE | {"path": str(path), "tabs": [{"tab": "Summary Tables", "physical_rows": 4}]}
            files, counts = stage_supplemental(source, root / "out", 2)
            self.assertEqual(files[0]["staged_rows"], 4)
            self.assertEqual(len(counts), 3)
            self.assertEqual(next(x for x in counts if x["measure"] == "Total Federal IDR disputes initiated")["total"], 12)


if __name__ == "__main__":
    unittest.main()
