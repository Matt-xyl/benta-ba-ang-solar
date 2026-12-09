# What exactly is a "centavo-accurate" bill?

**Result:** The model reproduces every published ordinary residential typical bill in 10 of 12 months. July and September **fail** the all-month exactness gate. Do not pass them off as verified point invoices. We did not fit the two missing higher-precision rates to the test data.

| 2025 period | Independent grid | Exact to centavo | Maximum absolute residual |
|---|---:|---:|---:|
| Jan–Jun, specification/development | 90 | 90 | ₱0.00 |
| Jul–Dec, chronological holdout | 90 | 68 | ₱0.10 |
| All months | 180 | 158 | ₱0.10 |

Each month is a separate tariff schedule, generation-cost table and typical-bill table. There are 15 non-lifeline observations/month: 50, 70, 100, 200, 300, 400, 500, 600, 700, 800, 900, 1000, 1500, 3000, 5000 kWh. These are utility-published **examples**, not independently metered customer statements. The error is against the March etc. *billing* month, not production or supply month. Holdout totals played no part in setting import rates, tax rates or rounding rules. Reading the failed holdout after model freeze diagnosed the discrepancy, not an opportunity to refit.

## Sources and reproduction

The [Meralco Rates Archive](https://www.meralco.com.ph/governance/regulatory/rates-archive) contains the monthly **Summary of Schedule of Rates**, **Generation** and **Typical Consumption Level** documents. `data/tariffs_sources_2025.json` lists each exact source URL and pinned SHA-256, in row order `[billing_month, kind, URL, SHA256]`. Derived numeric facts are in `data/tariffs_2025.json`; expected totals live separately in `data/tariffs_benchmarks_2025.json`. Rates are VAT-exclusive and captured as Decimal strings. Reproducing the tables **does not require** contacting any utility or sharing a customer bill. PDFs are not distributed.

To verify cached PDFs, install PyMuPDF in a separate test environment, then:

```text
python tools/fetch_tariffs.py --cache PATH_OUTSIDE_THE_PROJECT --check
python -m unittest discover -s tests -p test_tariff.py -v
```

Use `--download` only if source-use rules allow fetching these 36 public official files into private cache; omit `--check` only to deliberately regenerate the derived JSON. Checksums must match. No raw text, screenshots or utility tables should be redistributed without assessing rights; this is an unpublished research artifact. No dependency is required for the ordinary model.

## Bill construction

For imports $I$ in kWh, choose the distribution rate **on all units**: $I\le200$, $(200,300]$, $(300,400]$, or $I>400$. Zero to 100 kWh assumes a household **not enrolled** in lifeline; this cannot be applied to a registered beneficiary. The exact thresholds differ from marginal blocks: at 400 kWh the April right-hand jump equals $400(2.0941-1.5837)(1+0.12+0.005)=229.68$ pesos, *before* one more unit of electricity. Boundaries from 650 kWh onward are the separate energy tax: first 650 exempt; next 350 at ₱0.10/kWh; next 500 at ₱0.20; additional units at ₱0.35.

Other charges include monthly generation, transmission, system loss, supply and metering fixed/variable, source-specific signed adjustments, lifeline and senior subsidies, RPT, applicable UC components, FIT-All and January's Power Act Reduction. Municipal franchise tax uses the stated base and is an **explicit scenario parameter**: January's published example has zero local tax; February–December's footnotes say 0.5%. The study's default 0.5% is not asserted for every LGU. Zero imports leave ₱21.38 fixed supply and metering charges before VAT and local tax (₱24.05 gross at 0.5%); no official 0-kWh benchmark is provided. Fractional kWh are a mathematical extension, not proof of a particular meter's settlement granularity.

Start with `a=load_tariffs()['2025-04']`; `a.raw_bill(450)` is ₱6389.53243650; `a.bill(450, strict=True)` is ₱6389.53. `raw_bill` is continuous within each band and preserves the one-sided jumps between distribution bands. Historical invoice reconstruction `bill` uses Decimal half-up:
- Jan–Apr: apply the published component VAT rates to unrounded amounts and round the final invoice.
- From May: round each of five VAT classes (generation, transmission, system loss, distribution/supply/metering plus adjustments, and signed subsidies); round local franchise tax separately; then round the invoice. This aggregation rule is an empirical inference from the independent May/June example columns, not a published specification of Meralco's software. It predicts August, October, November and December without changes.

The difference between smooth-in-band `raw_bill` and rounded `bill` is at most ₱0.005 (Jan–Apr) or ₱0.035 (May–Dec) per modeled invoice *at exactly the same input rates*. The latter follows by the triangle inequality: 5 independently rounded VAT groups + local tax + final rounding, each changing by at most half a centavo. This budget is **not** the July/Sept hidden rate error; it is also not a certified bound for a real account with unmodeled charges. Mathematical savings over credit banking and actual cash bills should not be conflated.

### What the blind test found

At 5,000 kWh the July published four-place system loss rate 0.6706 gives ₱3,353.00. Yet the utility’s typical-bill **system loss** column is ₱3,353.09. September's 0.6873 gives ₱3,436.50 compared with ₱3,436.42. These are input precision mismatches **before** adding VAT or rounding the total. July's largest total difference was −₱0.10; September's was +₱0.09. A good-looking total at a few other consumptions does not qualify either month.

`bill(k, strict=True)` rejects both months. `bill(k)` is the publicly reproducible four-place point estimate; `bill_interval(k)` additionally propagates the whole rate-publication rounding interval, not a value inferred from expected totals. Assuming the published system loss rate is rounded to the nearest fourth decimal and all other study inputs fixed, the unseen rate is within ±0.00005. Bill components that depend on this rate are monotone; evaluate both endpoints with invoice rounding for a conservative peso interval. All 180 reference observations fall inside this gate; this is conditional coverage of published examples, **not** a predictive confidence level. For July at 5000 kWh this yields ₱70,265.49–₱70,266.05 against the reference ₱70,265.87. Other months return the nominal point value as a pair, not a warranty of customer-level precision. [ERC Case 2026-015 CF](https://erc.gov.ph/Notices-Singular/84910) addresses recovery for 2023–2025; the public hearing material gives aggregated recoveries, not independently verified extra monthly decimals. A full-precision signed July/Sept secondary-voltage computation could unlock those months in a future release.

## Solar-specific assumptions

[ERC 6 s.2019 Annex A §§13–14](https://www.meralco.com.ph/uploads/documents/solar/source-library-2026-10-01/045845f7f8b6854484438f77358283622c4ab8503afeb93851c8879e6eb82dab.pdf#page=12) and [ERC 15 s.2025 Annex A §§13–14,18](https://www.meralco.com.ph/uploads/documents/solar/source-library-2026-10-01/0660a6fa53011da79f95964c9b61d1ec301721e9c13f7d20c0850044314ffba6.pdf#page=12) distinguish export value from retail price. The [Meralco customer guide](https://www.meralco.com.ph/residential/energy-solutions/solar-and-renewables/solar-net-metering) explains that export credits require an approved, commissioned account. The blend **prior** to Other Generation Adjustments is taken from the 100% TOTAL row of the monthly official generation breakdown, not the final adjusted import generation rate and not the historical cost of purchases from export customers inside that generation mix. April 2025: modeled export **₱7.7854/kWh**, import generation ₱7.7795/kWh; the purchases-from-net-metering-customers row ₱7.0526 is a distinct quantity. No privately identifiable export statement was used to verify individual settlement.

For a qualified ordinary net-metered household use `subsidy_kwh=imports+own_use`; for conventional households leave it unset (imports). This applies the signed lifeline/senior rates to their gross basis instead of letting self-use silently extinguish them. Households without the meter required to evidence actual generation may have a separate regulatory estimation basis; not simulated. Exclusions: registered lifeline/senior beneficiaries, time-of-use/contestable customers, special taxes/exemptions, interest, deposits, remittances, arrears, waivers, account transition, installation/connection fees, batteries and billing-cycle proration. A household quote requires its billing cycle, LGU, actual rates and account details. The January–December 2025 schedules must **not** be used as a current or forecast tariff.

