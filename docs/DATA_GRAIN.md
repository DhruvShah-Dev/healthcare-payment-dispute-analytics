# Data grain and key audit

**Evidence:** `data/manifests/profile_2026-12-09.json`; `python -m src.profile_sources`.
**Publisher definition:** CMS PUF General Information and official data dictionary archived in `data/raw/`; direct links in `docs/SOURCE_REGISTER.md`.

CMS defines the three PUF groups as line-item-level records for payment determinations closed in the quarter. Dispute Number is documented as a dispute identifier and DLI Number as a line-item identifier in the two service-detail groups. Batched and bundled disputes can have multiple DLIs. The QPA and Offers group contains line-item amounts but publishes neither identifier, so it has no validated row-level join to the service-detail groups. Equal row counts do not establish a join key.

| Quarter | Emergency/non-emergency rows | Air ambulance rows | QPA/offers rows | Detail distinct disputes (sum of tab counts; overlap not removed) | Detail blank DLIs | Detail repeated normalized rows |
|---|---:|---:|---:|---:|---:|---:|
| 2023 Q1 | 65271 | 2736 | 68007 | 26724 | 0 | 0 |
| 2023 Q2 | 113121 | 3398 | 116519 | 57125 | 0 | 0 |
| 2023 Q3 | 76540 | 3356 | 79896 | 49920 | 0 | 0 |
| 2023 Q4 | 78438 | 2466 | 80904 | 75558 | 0 | 0 |
| 2024 Q1 | 186533 | 4660 | 191193 | 141194 | 0 | 0 |
| 2024 Q2 | 377786 | 9233 | 387019 | 207413 | 0 | 0 |
| 2024 Q3 | 660860 | 10104 | 670964 | 304279 | 0 | 0 |
| 2024 Q4 | 947215 | 13535 | 960750 | 394687 | 0 | 0 |
| 2025 Q1 | 1114674 | 13398 | 1128072 | 466224 | 0 | 0 |
| 2025 Q2 | 1632680 | 14349 | 1647029 | 616013 | 0 | 0 |
| 2025 Q3 | 1573101 | 14852 | 1587953 | 602897 | 0 | 0 |
| 2025 Q4 | 1407684 | 12296 | 1419980 | 542132 | 0 | 0 |

## Identifier checks

The profiler inspected 8,338,286 service-detail key rows. It found 960,213 quarter/dispute groups with multiple distinct DLIs, 0 quarter/DLI identifiers present in both service-detail tabs, 8,649 DLI identifiers and 3,310 dispute identifiers appearing in multiple quarters. Cross-quarter reuse must be interpreted against CMS correction rules; these counts alone do not prove duplicate determinations.

The machine profile field `duplicate_exact_rows` counts repeats after converting values to trimmed text and hashing the whole row; it is not a byte-exact source comparison or a business-key test. Do not sum dispute-level fields such as IDRE Compensation across DLIs.

## Supplemental tables

Supplemental workbooks are publisher-defined aggregate layouts, not one fact row per spreadsheet row. The profile records physical and nonempty rows for every tab; table populations and periods must be selected from the CMS supplemental-table documentation before KPI implementation.

| Quarter | Tab | Physical rows | Nonempty rows |
|---|---|---:|---:|
| 2023 Q1 | Contents | 6 | 6 |
| 2023 Q1 | Summary Tables | 45 | 40 |
| 2023 Q1 | Initiations by State | 66 | 61 |
| 2023 Q1 | Top Disputing Parties | 54 | 50 |
| 2023 Q1 | Payment Determination Outcomes | 35 | 33 |
| 2023 Q2 | Contents | 6 | 6 |
| 2023 Q2 | Summary Tables | 50 | 40 |
| 2023 Q2 | Initiations by State | 63 | 61 |
| 2023 Q2 | Top Disputing Parties | 54 | 50 |
| 2023 Q2 | Payment Determination Outcomes | 36 | 33 |
| 2023 Q3 | Contents | 6 | 6 |
| 2023 Q3 | Summary Tables | 45 | 40 |
| 2023 Q3 | Initiations by State | 63 | 60 |
| 2023 Q3 | Top Disputing Parties | 53 | 50 |
| 2023 Q3 | Payment Determination Outcomes | 37 | 34 |
| 2023 Q4 | Contents | 6 | 6 |
| 2023 Q4 | Summary Tables | 45 | 40 |
| 2023 Q4 | Initiations by State | 63 | 60 |
| 2023 Q4 | Top Disputing Parties | 53 | 50 |
| 2023 Q4 | Payment Determination Outcomes | 38 | 35 |
| 2024 Q1 | Contents | 6 | 6 |
| 2024 Q1 | Summary Tables | 45 | 40 |
| 2024 Q1 | Initiations by State | 63 | 60 |
| 2024 Q1 | Top Disputing Parties | 53 | 50 |
| 2024 Q1 | Payment Determination Outcomes | 46 | 43 |
| 2024 Q2 | Contents | 6 | 6 |
| 2024 Q2 | Summary Tables | 45 | 40 |
| 2024 Q2 | Initiations by State | 63 | 60 |
| 2024 Q2 | Top Disputing Parties | 53 | 50 |
| 2024 Q2 | Payment Determination Outcomes | 48 | 45 |
| 2024 Q3 | Contents | 6 | 6 |
| 2024 Q3 | Summary Tables | 45 | 40 |
| 2024 Q3 | Initiations by State | 63 | 61 |
| 2024 Q3 | Top Disputing Parties | 53 | 50 |
| 2024 Q3 | Payment Determination Outcomes | 50 | 48 |
| 2024 Q4 | Contents | 6 | 6 |
| 2024 Q4 | Summary Tables | 45 | 40 |
| 2024 Q4 | Initiations by State | 63 | 61 |
| 2024 Q4 | Top Disputing Parties | 53 | 50 |
| 2024 Q4 | Payment Determination Outcomes | 54 | 52 |
| 2025 Q1 | Contents | 6 | 6 |
| 2025 Q1 | Summary Tables | 45 | 40 |
| 2025 Q1 | Initiations by State | 63 | 61 |
| 2025 Q1 | Top Disputing Parties | 55 | 51 |
| 2025 Q1 | Payment Determination Outcomes | 55 | 52 |
| 2025 Q2 | Contents | 6 | 6 |
| 2025 Q2 | Summary Tables | 45 | 40 |
| 2025 Q2 | Initiations by State | 63 | 61 |
| 2025 Q2 | Top Disputing Parties | 53 | 50 |
| 2025 Q2 | Payment Determination Outcomes | 57 | 54 |
| 2025 Q3 | Contents | 6 | 6 |
| 2025 Q3 | Summary Tables | 45 | 40 |
| 2025 Q3 | Initiations by State | 63 | 61 |
| 2025 Q3 | Top Disputing Parties | 53 | 50 |
| 2025 Q3 | Payment Determination Outcomes | 56 | 53 |
| 2025 Q4 | Contents | 6 | 6 |
| 2025 Q4 | Summary Tables | 45 | 40 |
| 2025 Q4 | Initiations by State | 63 | 61 |
| 2025 Q4 | Top Disputing Parties | 53 | 50 |
| 2025 Q4 | Payment Determination Outcomes | 59 | 56 |

## Unresolved grain limits

The QPA and Offers tab lacks public DLI and dispute identifiers. Its line-item values cannot be linked to service-detail outcomes or geography using row order or shared counts. Bundled components and batched items require separate treatment; source rows are not interchangeable with distinct disputes or claims. Publication snapshots and later corrections can change which quarter contains a dispute.

## Published determination reconciliation

CMS Supplemental Table 5 reports payment determinations by quarter and service category. The table below compares that published total with the sum of distinct Dispute Number counts in the two PUF service-detail tabs. The PUF excludes some closed disputes and uses release snapshots, so differences are evidence to investigate, not an instruction to alter source records.

| Quarter | Published determinations | PUF detail distinct disputes | PUF minus published | QPA rows minus detail rows |
|---|---:|---:|---:|---:|
| 2023 Q1 | 26741 | 26724 | -17 | 0 |
| 2023 Q2 | 57127 | 57125 | -2 | 0 |
| 2023 Q3 | 49920 | 49920 | 0 | 0 |
| 2023 Q4 | 75558 | 75558 | 0 | 0 |
| 2024 Q1 | 141194 | 141194 | 0 | 0 |
| 2024 Q2 | 207413 | 207413 | 0 | 0 |
| 2024 Q3 | 304280 | 304279 | -1 | 0 |
| 2024 Q4 | 394688 | 394687 | -1 | 0 |
| 2025 Q1 | 466227 | 466224 | -3 | 0 |
| 2025 Q2 | 616020 | 616013 | -7 | 0 |
| 2025 Q3 | 602901 | 602897 | -4 | 0 |
| 2025 Q4 | 542138 | 542132 | -6 | 0 |

**Machine evidence:** `data/manifests/count_reconciliation_2026-12-09.json`, including source IDs, exact supplemental row labels and row numbers, and category-level comparisons.
