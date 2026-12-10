"""Phase 5 safety checks with small, non-analytical fixtures."""

from __future__ import annotations

import unittest

from src.eda_phase5 import mapping_rows, summarize_mix


class EdaSafetyTests(unittest.TestCase):
    def test_partial_source_mapping_is_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "one service-detail source"):
            mapping_rows({"files": []})

    def test_missing_values_remain_in_line_denominator(self) -> None:
        rows = [("2023 Q1", "air_ambulance", "service_code", "A", 2),
                ("2023 Q1", "air_ambulance", "service_code", None, 1)]
        summary = summarize_mix(rows, {("2023 Q1", "air_ambulance"): 3})
        self.assertEqual(sum(item[5] for item in summary), 3)
        self.assertEqual({item[3]: item[5] for item in summary},
                         {"recorded": 2, "missing_or_marked": 1})
        self.assertTrue(all(item[6] == 3 for item in summary))


if __name__ == "__main__":
    unittest.main()
