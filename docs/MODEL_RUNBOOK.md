# Phase 4 model runbook

Run from the repository root with Python 3.11 and `requirements-profile.txt`. Use a **new versioned root and manifest** for any deliberate rerun; the builder refuses to overwrite existing outputs. Generated Parquet is ignored by Git. The accepted Phase 3 manifest and raw files are read only.

```powershell
python -u -B -m src.model_phase4 --stage-manifest data/manifests/staging_2026-12-09_v2.json --root data/processed/phase4_2026-12-09_v2 --output data/manifests/model_phase4_2026-12-09_v2.json
python -B -m src.normalize_model_manifest --input data/manifests/model_phase4_2026-12-09_v2.json --output data/manifests/model_phase4_2026-12-09_v3.json
python -u -B -m src.validate_model --manifest data/manifests/model_phase4_2026-12-09_v3.json
python -B -m unittest discover -s tests -v
```

The builder selects exactly 12 quarters of each PUF group, executes the versioned `sql/phase4/` queries, writes each model to a temporary `.part` path, then atomically renames completed Parquet. It writes the versioned manifest last. The v2 build recorded local absolute SQL paths; the metadata-only v3 manifest records repository-relative paths with the same SQL hashes and Parquet outputs. New builds write relative SQL paths directly, so the normalization step is specific to this completed build. A failed run may leave completed model files but no accepted manifest; inspect and use a fresh versioned root for a rerun. Do not treat a partial directory as a model release.

The validator reads the manifest, accepted staging, and published-count reconciliation. It checks source-to-model row accounting, unique grains, parent/line links and line counts, source-row lineage, reuse flags, duration labels, period scopes, publisher values, candidate-screen coverage, and the retained 41-count gap. A passing Phase 4 gate authorizes owner review before Phase 5; it does not finalize KPIs or permit monetary summation.
