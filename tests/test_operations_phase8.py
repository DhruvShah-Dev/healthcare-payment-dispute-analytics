"""Source-shaped fixtures for Phase 8 period and duration rules."""

from __future__ import annotations

import unittest
from decimal import Decimal
from pathlib import Path

import duckdb
import pyarrow as pa


SQL_ROOT = Path("sql/phase8")


class OperationsPhase8Tests(unittest.TestCase):
    def test_throughput_uses_matched_period_scope_and_zero_is_null(self) -> None:
        data = []
        for scope, initiated, closed, determined in (("air_ambulance", 10, 12, 7),
                                                      ("emergency_nonemergency", 0, 3, 2)):
            for name, value in (("Total Federal IDR disputes initiated", initiated),
                                ("Total Closed Disputes", closed),
                                ("Payment Determination Reached", determined)):
                data.append({"period": "2025 Q4", "scope": scope, "measure": name,
                             "value": value, "source_id": "cms", "source_row_number": 4})
        con = duckdb.connect()
        try:
            con.register("period_summary", pa.Table.from_pylist(data))
            rows = con.execute((SQL_ROOT / "operations_period.sql").read_text(encoding="utf-8")).fetchall()
            self.assertEqual([(r[1], r[2:5], r[-1]) for r in rows], [
                ("air_ambulance", (10, 12, 7), 1.2),
                ("emergency_nonemergency", (0, 3, 2), None)])
        finally:
            con.close()

    def test_duration_parent_statuses_and_line_accounting(self) -> None:
        cases = {
            "A": [("10", "2025_definition"), ("10", "2025_definition")],
            "B": [("5", "2025_definition"), ("7", "2025_definition")],
            "C": [("", "2025_definition")],
            "D": [("NR", "2025_definition")],
            "E": [("8", "2025_definition"), ("", "2025_definition")],
            "F": [("9", "2025_definition"), ("9", "2023_2024_definition")],
            "G": [("-1", "2025_definition")],
            "H": [("1.5", "2025_definition")],
        }
        detail = []
        parents = []
        for dispute, records in cases.items():
            parents.append({"period": "2025 Q4", "tab": "service", "source_id": "cms",
                            "dispute_number": dispute})
            for text, definition in records:
                detail.append({"period": "2025 Q4", "tab": "service", "source_id": "cms",
                               "category": "air_ambulance", "dispute_number": dispute,
                               "duration_business_days": Decimal(text) if text not in {"", "NR"} else None,
                               "duration_definition": definition,
                               "raw_values_json": '{"Length of Time to Make Determination":"' + text + '"}'})
        con = duckdb.connect()
        try:
            con.register("detail", pa.Table.from_pylist(detail))
            con.register("parents", pa.Table.from_pylist(parents))
            con.execute((SQL_ROOT / "duration_parent_audit.sql").read_text(encoding="utf-8"))
            statuses = dict(con.execute("SELECT dispute_number, duration_status "
                                        "FROM duration_parent_audit").fetchall())
            self.assertEqual(statuses, {"A": "consistent_numeric", "B": "conflicting_numeric",
                                        "C": "all_blank", "D": "all_marked",
                                        "E": "mixed_missing_or_marked", "F": "definition_conflict_or_missing",
                                        "G": "consistent_numeric", "H": "consistent_numeric"})
            result = con.execute((SQL_ROOT / "duration_audit.sql").read_text(encoding="utf-8"))
            row = dict(zip([item[0] for item in result.description], result.fetchone()))
            self.assertEqual((row["parent_rows"], row["line_rows"], row["numeric_lines"],
                              row["blank_lines"], row["marked_lines"]), (8, 12, 9, 2, 1))
            self.assertEqual((row["consistent_numeric_parents"], row["conflicting_numeric_parents"],
                              row["definition_conflict_parents"], row["wrong_definition_lines"],
                              row["negative_lines"], row["fractional_lines"]), (3, 1, 1, 1, 1, 1))
        finally:
            con.close()


if __name__ == "__main__":
    unittest.main()
