"""Small source-shaped fixtures for Phase 7 parent outcome rules."""

from __future__ import annotations

import unittest
from pathlib import Path

import duckdb
import pyarrow as pa


SQL_ROOT = Path("sql/phase7")


class OutcomeRulesTests(unittest.TestCase):
    def test_parent_grain_split_default_conflict_and_denominator(self) -> None:
        cases = [
            ("A", "In Favor of Provider/Facility/AA Provider", "Yes"),
            ("A", "In Favor of Provider/Facility/AA Provider", "Yes"),
            ("B", "Split Decision", "No"),
            ("C", "In Favor of Plan/Issuer", "Yes"),
            ("C", "In Favor of Plan/Issuer", "No"),
            ("D", None, "NR"),
        ]
        detail = [{"period": "2025 Q4", "tab": "service", "source_id": "source",
                   "dispute_number": key, "outcome": outcome,
                   "raw_values_json": '{"Default Decision":"' + default + '"}'}
                  for key, outcome, default in cases]
        parents = [{"period": "2025 Q4", "tab": "service", "source_id": "source",
                    "dispute_number": key, "cross_quarter_id_reused": False}
                   for key in "ABCD"]
        con = duckdb.connect()
        try:
            con.register("detail", pa.Table.from_pylist(detail))
            con.register("parents", pa.Table.from_pylist(parents))
            con.register("category_map", pa.Table.from_pylist([
                {"period": "2025 Q4", "tab": "service", "source_id": "source",
                 "category": "air_ambulance"}]))
            con.execute((SQL_ROOT / "parent_audit.sql").read_text(encoding="utf-8"))
            audit = con.execute("SELECT dispute_number, line_count, outcome_status, default_status, default_conflict "
                                "FROM parent_audit ORDER BY dispute_number").fetchall()
            self.assertEqual(audit, [
                ("A", 2, "provider", "yes", False),
                ("B", 1, "split", "no", False),
                ("C", 2, "payer", "unknown_or_inconsistent", True),
                ("D", 1, "missing_or_other", "unknown_or_inconsistent", False)])
            ledger_sql = (SQL_ROOT / "outcome_ledger.sql").read_text(encoding="utf-8")
            con.execute("CREATE TEMP VIEW outcome_ledger AS " + ledger_sql)
            rates = con.execute((SQL_ROOT / "rates.sql").read_text(encoding="utf-8")).fetchall()
            row = next(x for x in rates if x[0] == "2025 Q4")
            self.assertEqual(row[2:10], (4, 1, 1, 1, 1, 0, 2, 0.5))
            defaults = con.execute((SQL_ROOT / "default_rates.sql").read_text(encoding="utf-8")).fetchall()
            self.assertEqual({x[2]: x[3] for x in defaults if x[0] == "2025 Q4"},
                             {"yes": 1, "no": 1, "unknown_or_inconsistent": 2})
        finally:
            con.close()


if __name__ == "__main__":
    unittest.main()
