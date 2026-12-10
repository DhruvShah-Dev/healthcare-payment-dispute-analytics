# Official source notes for Phase 1

**Online review:** December 8, 2026. The listed CMS documents were downloaded and integrity checked on December 9, 2026. Their raw paths and hashes are in `data/manifests/acquisition_log_2026-12-09.jsonl`. The notes below summarize publisher documentation, not project data findings.

## Access and attribution

The [CMS Data Disclaimer – User Agreement](https://www.cms.gov/files/document/federal-idr-puf-data-disclaimer-user-agreement.pdf), page 1, states that the PUF and supplemental tables are publicly available to download and that use acknowledges the disclaimer. CMS asks users to cite CMS in research or publication. It says altered or converted data are the user's responsibility and must not be presented as CMS data. Terms may change. These points permit planning for local acquisition; publication and redistribution remain separate decisions under `codex.md`.

## Release structure relevant to acquisition

The [PUF General Information](https://www.cms.gov/files/document/federal-idr-puf-general-information.pdf), pages 2–3, describes three line-item-level PUF tab or CSV groups: OON emergency and non-emergency, OON air ambulance, and QPA and offers. It says 2023–2024 PUFs were released only as Excel, while 2025 releases include Excel and CSV. A ZIP may contain multiple representations; acquire the original ZIP once and do not append both representations as separate analytical populations. The PUF covers payment determinations closed in the quarter. Later corrections can cause a dispute to appear in the quarter of correction, so a quarterly filename alone does not prove a unique dispute population.

The [Supplemental Tables General Information](https://www.cms.gov/files/document/federal-idr-supplemental-tables-general-information.pdf), pages 1–3, says the supplemental XLSX contains multiple aggregate tables, including initiation and closure measures. Those tables have their own definitions and date bases; do not treat them as line items or join them directly to PUF rows.

CMS's [reports portal](https://www.cms.gov/initiatives/no-surprise-billing/overview/policies-resources/independent-dispute-resolution-reports) lists the 2023–2025 quarterly releases, supporting documents, 2022 reports, and 2026 operational updates. It labels the general documentation as updated July 22, 2026. A listed “as of” date is recorded separately from an actual publication date, which has not been verified for every artifact.

## Downstream cautions to carry into Phase 2

The PUF general information describes suppression and missing-value markers and notes field changes across quarters. The disclaimer cautions that captured QPA values may be unverified, nominal placeholders, or unit prices; a QPA-relative percentage may therefore be misleading. It also states that the published length-of-time definition changed in 2025. These are **publisher limitations**, not project findings. Phase 2 must verify the current dictionary and actual files before defining metrics.

## Remaining interpretation work

- Phase 2 must examine the archived dictionary and actual source schemas before metric design. The 2025 PUF ZIPs contain both CSV and XLSX members; choose one analytical representation and reconcile it to the other without counting both.
- The current CMS portal lists one PUF and one supplemental table per core quarter. Historical revisions not linked on the current portal are not guaranteed absent; any later-discovered revision must be recorded separately and discussed with the owner before changing the analytical snapshot.
