# Federal IDR dashboard (standalone)

Single-file, dependency-free HTML dashboard: six views (Overview, Who wins, Offer gaps, Service mix, Operations, Scope & limits), a category filter, light/dark themes, per-chart table view.

Built only from the accepted Phase 5–8 aggregate CSVs. Each file's SHA-256 is checked against its accepted manifest before it is embedded; no raw PUF rows are read.

```powershell
python -B -m src.build_dashboard      # writes dashboard/index.html (git-ignored)
```

Open `dashboard/index.html` directly. Deep links: `index.html#tab=outcomes&scope=air` (tabs: overview, outcomes, reimb, mix, ops, limits; scopes: all, emerg, air).

Colour rule: colour marks an entity or a state, nothing else. Provider = blue, payer = orange (everywhere), started / closed / determined = violet / grey / teal, caveats = amber. Distribution and composition charts are neutral grey.

Methodology is unchanged from the accepted phases; the page computes only sums and ratios of accepted counts (shares, throughput, net flow).
