# Readmissions and payment disputes: state-level link

**Can the two healthcare datasets be joined by hospital? No.** IDR identifies a provider by NPI; HRRP identifies a hospital by CMS Certification Number (CCN). Neither dataset ships a crosswalk, IDR parties are mostly physician and facility groups rather than HRRP hospitals, and name matching would be guesswork. The shared key is the **state**, so the comparison below is ecological and descriptive.

States compared: **51** (those with both IDR line items and HRRP hospitals).

| Comparison | Spearman rho | p-value |
|---|---:|---:|
| IDR line items per hospital vs mean excess readmission ratio | 0.53 | <0.001 |
| Provider win rate vs mean excess readmission ratio | 0.36 | 0.011 |
| IDR line items per hospital vs share of hospital-conditions with excess readmissions | 0.53 | <0.001 |
| Same as first row, Texas excluded | 0.54 | <0.001 |

![State scatter](images/state_link_readmissions_disputes.png)

Reading: with about 50 states and one dominant outlier (Texas holds roughly 40% of IDR line items), a state-level rank correlation says nothing about any hospital's behaviour. The moderate positive rank correlation (about 0.5) may reflect regional market structure or state-level confounders (this analysis does not test which), not a causal link. Treat it as a screen for follow-up, not a finding. Data: `analysis/state_link.csv`.
