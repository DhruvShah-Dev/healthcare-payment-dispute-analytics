# Colorectal screening opportunity: Power BI view for a field team

Open `ScreeningOpportunity.pbip` in Power BI Desktop and select **Refresh now**, then **Apply changes** if asked. If the repository has moved, change the `DataRoot` parameter (Transform data > Manage parameters) to its folder.

**The screening rates are from 2022.** CDC's 2025 release still uses 2022 survey responses for this measure.

![Opportunity map page](../../docs/images/screening-map.png)

| Page | Use it to |
|---|---|
| Opportunity map | See where unscreened adults are, and filter by state or segment |
| County visit list | Rank counties by unscreened adults and by physicians, then select one to see its ZIP codes with practices |
| Read before use | Check what the numbers mean, and why claims data cannot show who orders tests |

The map needs no online map service. Alaska and Hawaii are drawn as insets, not to scale. Connecticut counties are ranked but have no ZIP detail.

![Read before use page](../../docs/images/screening-read-before-use.png)

Data come from `lenses/access_gaps/data/processed/screening_*.csv`, which are not stored in Git; see the Access Gaps README to rebuild them. Regenerate this report with `python -B src/build_screening_pbip.py`. That script overwrites edits made in Desktop.
