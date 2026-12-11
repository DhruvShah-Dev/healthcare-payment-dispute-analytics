"""Small synthetic fixtures for Phase 6 eligibility rules, never analysis data."""

from __future__ import annotations

import unittest
from pathlib import Path

import duckdb
import pyarrow as pa


class FinancialRulesTests(unittest.TestCase):
    def test_measure_specific_denominators_and_zero_offer(self) -> None:
        rows = [
            dict(period="2023 Q3", line_item_type="Single", provider_offer=100.0,
                 payer_offer=0.0, prevailing_offer=100.0, qpa=50.0,
                 monetary_candidate=True, field_states_json="{}"),
            dict(period="2023 Q3", line_item_type="Single", provider_offer=None,
                 payer_offer=20.0, prevailing_offer=20.0, qpa=10.0,
                 monetary_candidate=False, field_states_json='{"Provider/Facility Offer":"suppressed"}'),
            dict(period="2023 Q3", line_item_type="Batched", provider_offer=100.0,
                 payer_offer=10.0, prevailing_offer=100.0, qpa=40.0,
                 monetary_candidate=False, field_states_json="{}"),
            dict(period="2023 Q1", line_item_type=None, provider_offer=100.0,
                 payer_offer=10.0, prevailing_offer=100.0, qpa=40.0,
                 monetary_candidate=False, field_states_json="{}"),
        ]
        con = duckdb.connect()
        try:
            con.register("qpa", pa.Table.from_pylist(rows))
            ledger = con.execute(Path("sql/phase6/eligibility.sql").read_text(encoding="utf-8")).fetchall()
            counts = {(period, metric, status): count for period, _, metric, status, count, _ in ledger}
            self.assertEqual(counts[("2023 Q3", "offer_gap_abs_usd", "eligible")], 1)
            self.assertEqual(counts[("2023 Q3", "prevailing_to_qpa_ratio", "eligible")], 2)
            self.assertEqual(counts[("2023 Q3", "offer_gap_abs_usd", "missing_or_marked_offer")], 1)
            self.assertEqual(counts[("2023 Q1", "offer_gap_abs_usd", "type_unavailable")], 1)
            results = con.execute(Path("sql/phase6/distributions.sql").read_text(encoding="utf-8")).fetchall()
            observed = {(row[0], row[1]): row for row in results}
            self.assertEqual(observed[("ALL", "offer_gap_abs_usd")][5], 100.0)
            self.assertEqual(observed[("ALL", "prevailing_to_qpa_ratio")][2], 2)
        finally:
            con.close()


if __name__ == "__main__":
    unittest.main()
