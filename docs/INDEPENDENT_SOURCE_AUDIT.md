# Independent source and result audit | Benta ba ang Solar?
**Research release reviewed:** commit `6bcd9ea1b23b9852815238c012e3850f2cbb5445` · 2026-12-09 · 2025 study year  
**Verdict:** Finished as a private, reproducible historical research demonstration under its declared scenarios. **Not a universal centavo-accurate household bill calculator. Not yet cleared for public release.** Findings from this audit do not authorize distribution or monetization.

### Source evidence

| Check | Matched | What was independently tested |
|:--|--:|:--|
| Meralco schedule, generation and example-bill PDFs | 36 / 36 | New downloads matched the predeclared hashes. A second PDF extraction engine (pypdf, not the project's PyMuPDF) read values, signs, percentages and the local-tax footnotes. |
| Stored monthly tariff values | 300 / 300 | 15 component rates, four all-unit bands, four VAT rates, published generation-blend proxy and benchmark municipal rate × 12 months. Four universal-charge entries are summed; absent signed columns normalize to zero. |
| Published example totals transcribed | 180 / 180 | The peso totals from the first non-lifeline table, not the later unit-rate table. This verifies the test fixtures, not the billing formula. |
| DOE Meralco monthly series | 216 / 216 | Two 108-month series, 2018–2026, with month, value and missingness re-read from the named utility row. Residential: one missing; blended generation: 25 missing. Both official raw CSVs matched byte-for-byte. DOE rounded summaries are **not** settlement rates. |
| NASA hourly observation pairs | 8,760 / 8,760 | Every local 2025 timestamp converted independently back to its UTC source key and compared exactly to the POWER value. Hourly GHI in Wh/m², SYN1DEG, point 14.60°N, 120.98°E. No missing or duplicate hour, and no conversion to local solar time. |
| Normalized input bytes | 3 / 3 | All three normalized CSV hashes match. NASA's live JSON response **did not** match the historical response digest. Two new GETs differed only in API processing-time metadata. The original raw body is unavailable for a whole-response diff: semantic observation identity is verified, original raw-byte identity is not. |

### Where two months fail

Independent accounting rebuilt taxes, half-up invoice rounding and all-unit distribution bands using exact fractions and public tables, rather than calling the baseline tariff engine. **158/180** nominal totals match: **90/90** January–June and **68/90** July–December. July and September each reproduce only four of 15 invoices; the other ten months reproduce all 15 each. The chronological split is historical—not an experiment on newly released bills.

At 5,000 kWh, July's printed system-loss rate of 0.6706 implies ₱3,353.00; the example line prints ₱3,353.09. September's 0.6873 implies ₱3,436.50; the example prints ₱3,436.42. The maximum nominal *total invoice* discrepancies are ₱0.10 and ₱0.09 respectively. All 180 published totals fall inside the independent conditional interval allowing ±0.00005 per kWh on the suspect system-loss rate. This is compatible with unpublished precision: it does not prove the hidden values, the billing software's complete rounding rules or exactness on a private bill. Never silently calibrate these months to the examples.

### Decision-critical mathematics

April, 450 kWh demand, 2 kWp, performance ratio 0.8, 4 kW demand cap, no battery and a commissioned account: **₱6,389.53 baseline, 326.472992 modeled PV kWh, ₱2,541.72–₱4,772.58 continuous-model cash savings.** Gross-consumption social subsidies, 0.5% municipal tax and the study's export-credit convention remain in force. The naive average-rate answer, ₱4,635.58, misses both endpoints. With demand held flat within the hourly data's accounting convention, hourly netting gives ₱3,972.25; allowing subhourly mismatch with those same hourly demand totals gives ₱2,541.72–₱3,972.25. No household profile or probabilistic savings forecast is implied.

The independent solver enumerated **every one-sided branch endpoint and threshold point**. Near 50 kWh of self-use, remaining imports approach 400 kWh from above; savings approach ₱2,859.68 but the left endpoint is excluded. At precisely 400 kWh imports the lower distribution band applies to all 400 units, and savings reach ₱3,089.36. Jump: 400 × (2.0941 − 1.5837) × (1 + 0.12 + 0.005) = **₱229.68**. The union of all attainable branches does **not** contain ₱3,000, even though it lies between the global minimum and maximum. This is a model-specific counterexample, not an impossible quote for every household.

A second, fixed-point implementation checked **all 326,473 admissible April 0.001-kWh states**, with import-bill and credit posting separately to whole centavos; here the maximum is **₱4,772.57** and the minimum remains ₱2,541.72. An exhaustive 3,374,242 monthly states for the posted annual alternating-load stress case independently certify both extrema for every month. The running credit is used chronologically; there is no assumed year-end cash payout. Base annual continuous range: **₱20,917.94–₱41,443.71**, upper bound ₱41,443.73 at the joint high system-loss sensitivity. Do not sum individually settled monthly extremes across a credit-carrying case.

### Numeric evidence beyond headline values

- All 144 fields of the 12-row monthly export; all 17,520 hourly witness rows; all 24 grouped witnesses for admissibility, monthly load conservation, and exact optimum attainment.
- All 432 continuous-ledger fields, 32 annual aggregate checks, both joint annual rate-sensitivity scenarios, all five April quote/naive checks.
- All 234 posted-ledger fields, 26 month/extremum witnesses, 65 posted-case input/state-count checks, 20 posted aggregate fields. All 3,700,715 discrete states across the two examples were repriced, without using the original candidate-pruning algorithm. State counts here refer to *per-month* physical choices; chronological propagation is exact for these separable monthly cases. These are not 3.7 million independent household samples.
- Two distinct validation targets: all 180 source totals were correctly transcribed; 158/180 were *reproduced by the nominal model*. No method can upgrade the latter to 180/180 by relabeling an uncertainty interval.
- Numerical content, not a fresh legal opinion, a full independent proof for arbitrary future data, or visual certification of the separate media. Program timings and implementation-specific pruning/caching telemetry are not economic data. Source files were unchanged; no private utility statement was accessed.

### Publication gates

1. **Keep local pending approval.** The numerical research output passes its declared historical replication checks with two explicit exceptions. Do not advertise “centavo-exact, all months,” household ROI, regulatory certification, or ownership of source data. Place qualified labels and the two exceptions in the abstract, README, film and charts.
2. **Separate the software license from source permissions.** The baseline has no top-level open-source license. Check proposed redistribution of normalized tables/fixtures and the terms of each provider; if uncertain, distribute original code, a user-run fetcher subject to permitted use, hashes and derived charts with approved rights instead. Omit downloaded PDFs, extracted source text, utility logos and raw publisher graphics. A data source being readable online is not a commercial license. No publication or external outreach was performed.
3. **For wider claims:** independently documented higher-precision system-loss source for July/September; commissioned anonymized invoices/ledger histories and seasonal interval/control data with permission to establish real billing and PV accuracy. These are not required to defend this bounded historical result as such. Preserve the reproducible environment, explicit model/credit exclusions and honest AI-assistance disclosure for a CV.

### Sources and replay

[Meralco tariff archive](https://www.meralco.com.ph/governance/regulatory/rates-archive) · [Meralco website terms](https://www.meralco.com.ph/terms-conditions) · [Meralco net-metering guide](https://www.meralco.com.ph/residential/energy-solutions/solar-and-renewables/solar-net-metering) · [DOE electricity series](https://doe.gov.ph/data-and-prices/electricity) · [NASA POWER hourly API](https://power.larc.nasa.gov/docs/services/api/temporal/hourly/) · [Philippine IP Code, WIPO Lex](https://www.wipo.int/wipolex/en/legislation/details/18399). Source links and digests for the 36 actual PDFs and three numeric downloads are in the release's data manifests. Meralco's terms describe restrictions on publishing/selling its content; the IP Code distinguishes mere data from authored works. Neither statement is blanket clearance for this artifact.

In a separate private directory with Python, requests, pypdf and NumPy: run `python fetch.py PATH_TO_RELEASE`, then `python independent.py PATH_TO_RELEASE`. First command stores primary-source material in a **private local cache**. Second imports no product code and emits `source-audit.json`. Keep the cache and intermediate PDF text out of public archives. This run used Python 3.13.14 and pypdf 7.2.0.
