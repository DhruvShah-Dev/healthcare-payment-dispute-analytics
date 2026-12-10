"""Phase 4 safety checks with temporary, explicitly non-analytical fixtures."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import duckdb

from src.model_phase4 import select_inputs, write_model


class ModelSafetyTests(unittest.TestCase):
    def test_partial_staging_is_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "coverage"):
            select_inputs({"files": [], "period_counts_path": "unused", "identifier_reuse_path": "unused"})

    def test_duplicate_staged_population_is_rejected(self) -> None:
        entry = {"period": "2023 Q1", "group": "qpa_and_offers", "path": "unused",
                 "input_rows": 1, "staged_rows": 1, "quarantined_rows": 0}
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            select_inputs({"files": [entry, entry], "period_counts_path": "unused",
                           "identifier_reuse_path": "unused"})

    def test_existing_output_is_not_overwritten(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "model.parquet"
            path.write_bytes(b"existing")
            con = duckdb.connect()
            try:
                with self.assertRaises(FileExistsError):
                    write_model(con, "SELECT 1", path)
            finally:
                con.close()
            self.assertEqual(path.read_bytes(), b"existing")


if __name__ == "__main__":
    unittest.main()
