"""Small synthetic fixtures verify Phase 2 profiler behavior only."""

from __future__ import annotations

import tempfile
import unittest
import zipfile
from datetime import datetime
from pathlib import Path

import duckdb
import openpyxl

from src.profile_sources import compare_2025, display_row, family, profile_rows
from src.profile_amounts import profile_rows as profile_amount_rows


class ProfileTests(unittest.TestCase):
    def test_family_recognizes_actual_tab_name_variants(self) -> None:
        self.assertEqual(family(" QPA and Offers"), "qpa_and_offers")
        self.assertEqual(family("Federal IDR PUF - OON Emergency & Non-Emergency.csv"), "emergency_nonemergency")
        self.assertEqual(family("Air Ambulance"), "air_ambulance")
        self.assertEqual(display_row((datetime(2025, 7, 3), None)), ["2025-07-03"])

    def test_missing_tokens_invalid_values_and_duplicate_keys(self) -> None:
        rows = iter([
            ("Dispute Number", "DLI Number", "QPA", "Date of Initiation"),
            ("A", "1", "10.50", "2025-01-01"),
            ("A", "1", "10.50", "2025-01-01"),
            ("A", "2", "^", "bad-date"),
            ("", "", "not-a-number", ""),
            (None, None, None, None),
        ])
        with tempfile.TemporaryDirectory() as directory:
            con = duckdb.connect()
            con.execute("CREATE TABLE all_keys (period VARCHAR, source_id VARCHAR, tab VARCHAR, dispute VARCHAR, dli VARCHAR)")
            result = profile_rows(rows, source_id="fixture", period="2025 Q1",
                                  tab="OON Emergency and Non-Emergency", kind="puf_csv",
                                  con=con, temporary=Path(directory))
            con.close()
        self.assertEqual(result["row_count"], 4)
        self.assertEqual(result["blank_rows"], 1)
        self.assertEqual(result["duplicate_exact_rows"], 1)
        self.assertEqual(result["key_stats"]["distinct_nonblank_pairs"], 2)
        self.assertEqual(result["key_stats"]["blank_dli"], 1)
        qpa = result["fields"][2]
        self.assertEqual(qpa["tokens"], {"^": 1})
        self.assertEqual(qpa["invalid_numeric"], 1)
        self.assertEqual(result["fields"][3]["invalid_date"], 1)

    def test_duplicate_format_reconciliation_reports_difference(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            workbook = openpyxl.Workbook()
            sheet = workbook.active
            sheet.title = "QPA and Offers"
            sheet.append(["QPA", "Provider/Facility Offer"])
            sheet.append([10, 20])
            xlsx = root / "duplicate.xlsx"
            workbook.save(xlsx)
            archive_path = root / "source.zip"
            with zipfile.ZipFile(archive_path, "w") as archive:
                archive.write(xlsx, "duplicate.xlsx")
                archive.writestr("qpa-and-offers.csv", "QPA,Provider/Facility Offer\n10,21\n")
            with zipfile.ZipFile(archive_path) as archive:
                result = compare_2025(archive, "duplicate.xlsx", [{
                    "family": "qpa_and_offers", "tab": "qpa-and-offers.csv",
                    "headers": ["QPA", "Provider/Facility Offer"], "row_count": 1,
                }], root)
            self.assertEqual(result[0]["status"], "difference")
            self.assertEqual(result[0]["sample_mismatches"], 1)

    def test_amount_coverage_requires_positive_qpa_and_numeric_offers(self) -> None:
        result = profile_amount_rows(iter([
            ("QPA", "Provider/Facility Offer", "Health Plan/Issuer Offer", "Prevailing Offer"),
            ("10", "20", "5", "20"),
            ("0", "20", "5", "20"),
            ("^", "20", "5", "20"),
            ("-1", "20", "5", "20"),
        ]))
        self.assertEqual(result["rows"], 4)
        self.assertEqual(result["both_offers_numeric"], 4)
        self.assertEqual(result["both_offers_prevailing_numeric_and_positive_qpa"], 1)
        self.assertEqual(result["field_counts"]["QPA"]["negative"], 1)


if __name__ == "__main__":
    unittest.main()
