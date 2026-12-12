# Federal IDR interactive dashboard

Local, four-view web dashboard built from the accepted Phase 5–8 aggregate CSVs. It shows descriptive observations, not final KPIs or released findings. No raw PUF rows are embedded.

## Open locally

From the repository root:

```powershell
python -m http.server 8765 --bind 127.0.0.1 --directory web-dashboard/dist
```

Open `http://127.0.0.1:8765/`. Serve the whole `dist` directory because the build loads its reviewed-data sidecar.

## Rebuild

The source CSVs under `reports/` are ignored local files. They must be present to regenerate the snapshot. The builder checks each file against its accepted Phase 5–8 manifest hash.

```powershell
python -B -m src.build_web_dashboard_snapshot --output web-dashboard/src/data.json
node "<installed-data-plugin>/output_formats/html/scripts/data-app.mjs" build --project-dir web-dashboard --separate-data
```

The app's reviewed snapshot is `src/data.json`; it and `dist/` are generated locally and ignored. The Python builder retains the stable app ID and verifies every accepted aggregate CSV hash before writing the snapshot. Replace `<installed-data-plugin>` with the installed Data plugin path. The original local build uses the shared Data app runtime; see this app's `AGENTS.md` for build rules. If accepted inputs change, perform a reviewed refresh rather than silently replacing previously accepted evidence.

## Boundaries

- Publisher total and category rows overlap; the dashboard selects one scope at a time.
- Service codes count PUF service lines, not disputes. The chart displays ten recorded codes; source inspection retains the selected quarter/category export.
- Outcome shares use recognized payer/provider parent observations; split and missing outcomes are excluded from that denominator.
- Financial medians and percentiles use independent Single-item QPA/offers rows and are never summed or joined to service/outcome rows.
- The current portal snapshot, 41-record PUF/publisher gap, QPA reliability, historical revisions, and cross-quarter correction identity remain project limitations. This dashboard is local and unpublished.
