# How to defend the solar audit

**The question:** An installer promises a specific peso reduction. Given one monthly consumption total and hourly sunlight, is that promise impossible, possible, or actually established? A bill does not say *when* the household used electricity. Two homes can use the same kWh yet buy and export different amounts. The project computes what the available measurements rule out; it does not invent the missing readings.

## Reproduce it in six minutes

From the project root, with Python and the plotting dependency installed:

```powershell
py -3.13 -m unittest discover -s tests -v
py -3.13 -m solar --out "$env:TEMP\benta-review"
Import-Csv "$env:TEMP\benta-review\monthly_results.csv" | Where-Object month -eq '2025-04'
```

Open the three figure PNGs in that output directory. The CSV contains monthly results, `research_results.json` contains exact annual ledger rows, and `monthly_witnesses.csv` records timing constructions. Source URLs and hashes are in `data/observation_sources.json` and `data/tariffs_sources_2025.json`. No private bills or paid APIs are required.

## Five questions worth asking

1. **What was actually measured?** NASA POWER supplied 8,760 hourly Manila irradiance observations for local calendar 2025; these are gridded sunlight estimates, not rooftop production or household meter records. For the April example, a horizontal 2 kWp array at assumed 0.80 performance ratio gives 326.473 kWh (rounded). No battery, curtailment or site-specific shading is modeled. Two DOE series have 108 monthly slots each, including 1 missing residential and 25 missing generation values; neither sets the export credit. The study uses the pre-adjustment generation blend from the Meralco monthly source. See [tariff evidence](TARIFFS.md).

2. **Why is a bound “sharp”?** Let monthly self-use be `S`, known load `L`, and modeled solar generation `G`. Imports are `L−S`; exports are `G−S`. Put load beside or away from generation subject to the hourly PV energies, the monthly load total and the declared power caps. The supplied timing constructions attain the endpoints when marked attained. Even measured hourly totals can hide intra-hour mismatch: 1 kWh consumed in the first half-hour and 1 kWh generated in the second yields zero self-use, not the 1 kWh an hourly netting rule would assign (2 kW instantaneous rates suffice). This is uncertainty about feasible timing, not a statistical confidence interval.

3. **Can an amount inside the range still be impossible?** Yes. April, 450 kWh: baseline ₱6,389.53. The continuous research model spans ₱2,541.72–₱4,772.58. An average-rate shortcut gives ₱4,635.58: it is not an upper bound. At 50 kWh of self-use, imports fall to 400 kWh; the lower distribution rate now applies to **all** imports. The saving jumps from a left limit of ₱2,859.68 to ₱3,089.36. A ₱3,000 April promise is impossible **in this case**, despite lying between the extrema; ₱5,500 is outside even the envelope. A possible promise is not evidence the roof will achieve it. The separate posted-centavo, 0.001-kWh lattice case gives ₱2,541.72–₱4,772.57; do not conflate the two accounting conventions.

4. **Why not add up 12 separate months?** Each month, use the lesser of available credits and the eligible import bill. Pay the remaining bill; carry unused credit forward; do not count a closing balance as cash. For the constructed alternating 80/650 kWh, 4 kWp example, least annual cash savings are ₱41,835.87. Resetting the bank each month yields ₱28,049.33 under the continuous model. This is a stress test of chronology, not an observed customer. Eligibility, municipality, opening balance and account continuity must be supplied or declared.

5. **What did not pass?** Of 180 ordinary utility-published example bills in 2025, 158 match to the centavo: 90/90 on January–June and 68/90 on July–December holdout; largest error ₱0.10. Published July and September system-loss precision is insufficient to reproduce every example. The strict point-bill path rejects these months; the conditional input-precision intervals contain all 180 examples. None are private net-metered invoice validations. The paper result is a falsifiable **historical, conditional** model, not a verified current tariff, payback estimate, install decision or customer-specific guarantee.

**The next most useful evidence:** aligned interval load and solar readings and an anonymized commissioned-account statement, obtained with permission. Those would test the timing and credit rules directly; a prettier payoff forecast would not.
