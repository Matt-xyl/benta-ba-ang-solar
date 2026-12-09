# Independent solver verification

Run `python -B -m unittest discover -s tests -p test_independent.py -v` from the repository root. These tests rerun offline.

| Check | Independent oracle | Coverage |
| --- | --- | --- |
| Posted centavo search | Separate Decimal transcription of public schedule rates, both VAT/franchise posting regimes, and separately half-up rounded monthly export credit | Jan, Apr, May, Jul 2025. All 1,201 allowed indices at 0.25 kWh and 401 indices at 0.001 kWh per month (6,408 cases), crossing the 400 kWh all-units tariff jump in both grids. The pruned bounds and witnesses match exhaustive search. Raw-to-posted net difference stays within ₱0.04 in these cases. July is the published-rate estimate, not an independent invoice certification. |
| Posted chronological bank | Separate per-bill recursion on the same Decimal transcription | All 11 × 17 paths for Apr–May and two opening banks, totaling 374 paths. First-period export credit is carried into May and used, and cash bounds and closing-credit witnesses agree. |
| Continuous bank | Separate per-bill recursion and a direct enumeration for piecewise-linear fixtures | 625 four-period net sequences, plus 315 three-month paths per opening-credit amount (945 checks), a fixed noncreditable floor, and chronology checks. |
| Overlap | Exhaustive half-unit load allocation and explicit quarter-hour power profiles | 108 three-hour grid cases, plus identical measured hourly totals with contrasting aligned and disjoint subhour profiles. |
| Continuous tariff | Decimal bill API against exact rational affine adapter | 168 comparisons: 14 test readings for every month, including the 200/300/400 kWh all-units jumps and higher marginal energy-tax bands. Additional adversarial toy tariffs test open versus attained extrema and a quote inside a tariff gap. |
| April real-data replication | Comparison against the independent audit's exact published-formula Decimal results | 720 Manila local-hour observations, 326.472992 kWh PV, gross-basis continuous savings ₱2,541.72–₱4,772.58 at 450 kWh load; fixed-flat-hour hourly-netted witness ₱3,972.25. |

The ordinary import-only calculation gives a different upper endpoint, ₱4,772.91. The earlier audit and the solar case instead apply the social subsidies to gross consumption (imports plus self-use). At the maximum 326.472992 kWh self-use, the exact difference is `326.472992 × 0.0009 × (1 + 0.005 + 0.12) = ₱0.3305539044`. This is a modeling difference, not centavo error. Ordinary and gross-basis calculations coincide with no self-use. The test suite also verifies that negative opening credit is rejected.

The exhaustive centavo verification is specific to the declared grid and posting rules. It does not establish any household's meter resolution, exact unrounded utility input rates, bill or financial outcome. No customer invoice or private household load profile was used.
