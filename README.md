# Benta ba ang Solar?

> For a 450 kWh Meralco bill in April 2025, the model puts savings from a 2 kWp Manila array between ₱2,541.72 and ₱4,772.58. No load pattern in the model saves exactly ₱3,000.

![Why saving exact ₱3,000 is impossible on a 450 kWh Meralco bill](artifacts/social-preview-cliff.png)

A monthly bill doesn't say how much power a household used while its panels were generating. This offline study asks which savings a Manila solar quote can support given the limits on power, billing and settlement. For each extreme it gives a feasible load path that attains it.

The original work is open source (MIT License): [Six-page institutional research dossier (PDF)](artifacts/Benta-ba-ang-Solar-Research-Brief.pdf) · [Technical companion (HTML)](artifacts/Benta-ba-ang-Solar-Technical-Companion.html) · [Three publication plates](docs/FIGURE_REVIEW.md) · [Independent source audit](docs/INDEPENDENT_SOURCE_AUDIT.md)

[The Missing ₱3,000 (75-second film, MP4)](artifacts/the-missing-3000.mp4) traces the jump in modeled April savings when grid imports drop to 400 kWh. [English captions (SRT)](artifacts/the-missing-3000.en.srt).

## Branches & Major Variants

| Branch | What changes |
|---|---|
| [Tariff cliff atlas](https://github.com/Matt-xyl/benta-ba-ang-solar/tree/variant/tariff-cliff-atlas) | Twelve schedules have 36 true jumps in 72 checks. The April example has four separate ranges of attainable savings. |
| [Storage-coupled dispatch](https://github.com/Matt-xyl/benta-ba-ang-solar/tree/variant/storage-coupled-dispatch) | In a four-hour synthetic trace, 2 kWh of storage moves monthly imports from 401.75 to 399.95 kWh, crossing April's 400 kWh tariff step. |

### Check a savings claim

Run `python -m solar.april_claim 3000` to see three meter readings that span the 400 kWh breakpoint. The calculation checks every attainable segment before it returns a verdict. Try `3200` for comparison. It checks unrounded historical amounts; two values can round to the same display amount without being equal.

### April bill and generation

For April 2025, a non-lifeline customer using 450 kWh has a modeled bill of ₱6,389.53 without solar. A horizontal 2 kWp array at an assumed 0.80 performance ratio produces 326.472992 modeled kWh from satellite estimates of hourly irradiance. With a monthly load total and a 4 kW maximum load, cash savings in the continuous model range from ₱2,541.72 to ₱4,772.58. A feasible load pattern reaches each endpoint. The bounds give no probability for any particular saving and cannot predict a bill, give a quote, set a payback date or tell you whether to buy.

| April claim or assumption | What the calculation says |
|---|---|
| “Save ₱5,500 in this billing period” | Outside the upper bound; rejected **for these inputs**. |
| “Save exactly ₱3,000” | Inside the envelope, but impossible in this model: the all-units distribution rate jumps when imports cross 400 kWh. Exact point membership checks each branch separately. |
| Average retail rate × monthly PV = ₱4,635.58 | Not an upper bound. A feasible path saves ₱137 more. It is not a retail-credit formula either. |
| Assume uniform hourly demand, net energy within each hour | ₱3,972.25. Know the same household’s hourly totals, but permit physically admissible within-hour mismatch, and the interval is **₱2,541.72–₱3,972.25**. |
| Post import bills and export credits to cents, restrict feasible self-use to a 0.001 kWh grid | **₱2,541.72–₱4,772.57**, exact for the stated discrete model. 326,473 attainable grid states, only 150 billed, with an independently testable pruning proof. This grid is a modeling choice, not a confirmed meter specification. |

The continuous model keeps money and energy as exact fractions until it displays the result. The second model rounds bills and credits when it posts them. The models differ by one centavo at the upper end.

### How closely the calculator matches published bills

| Evidence gate | Actual result |
|---|---|
| Historical import tariffs | 12 monthly schedules plus 12 generation tables; expected totals independently extracted from 12 official typical-bill tables. 36 source PDFs hash-verified; files not redistributed. |
| Specification check, Jan–Jun | **90/90** ordinary example bills match the published centavo. |
| Chronological test, Jul–Dec | **68/90** exact, worst difference **₱0.10**. Higher-precision system-loss amounts appear in July and September examples than in their four-decimal public schedules. No coefficients were refitted to the answers. |
| Full-year benchmark coverage | **158/180** exact (10 complete months); **180/180** inside the published-rate precision envelopes under the documented rate-rounding assumption. `strict=True` refuses both unresolved months. |
| Real inputs | **8,760 unique consecutive local hours** at 14.60°N, 120.98°E; two DOE historical series with 108 dated slots each. DOE average prices are a cross-check, not substitutes for household marginal rates. |
| Offline verification | **40 tests passed, 188 subtests passed**. Independent grid oracle enumerated 6,408 single-month cases and 374 two-month paths/bank scenarios. |
| Customer net-metering invoices | **Not validated against private customer statements.** Model uses one commissioned account, same-period credit, carryover, a specified noncreditable floor, and weighted pre-adjustment generation rates. The apartment, roof, read dates and actual credit eligibility can differ. |

### Carrying credit from month to month

The load and generation models run independently for twelve months. The bill calculation settles them in order so unused credit carries forward. At 450 kWh each month, 2 kWp and 0.5% local tax, the continuous 2025 savings range is ₱20,917.94–₱41,443.71 on a modeled no-solar bill of ₱75,004.91. July and September use the central published rates. If the loss rates for those months differ by up to 0.00005 peso/kWh, the outer annual envelope is ₱20,917.94–₱41,443.73, compared with ₱41,443.71 at the published central upper end. This allowance covers only that uncertainty in the coefficient. It gives no measure of accuracy for a customer's invoice.

In a deliberately extreme case, demand alternates between 80 and 650 kWh with a 4 kWp array. Carrying credit forward gives a modeled savings range of ₱41,835.87–₱60,387.73. Resetting the bank every month gives ₱28,049.33–₱47,615.22 instead. Cash saved excludes the ending credit balance and equipment cost. The two results differ because of how the credit is booked; they don't represent two earning opportunities. [See credit-bank graphic](artifacts/figure-03-credit-bank.png).

### Reproduce it

Run the commands from this directory. The core model, cached study and scenario CLI use only Python's standard library. The optional requirements file pins the versions used for analysis, figures and tests. You can reproduce the study without extracting sources online. On Windows use `py -3.13` wherever the examples say `python`.

```sh
python -m solar --no-plots --out my_results
python -m solar.case examples/case.json --out my_april.json
python -m solar.case examples/ledger_stress.json --out my_ledger.json

# Optional: tests and publication figures (a personal virtualenv is recommended)
python -m pip install -r requirements-review.txt
python -m pytest -q
python -m solar --out my_figures
python -m solar.review_pdf --out my_figures
python -m solar.companion --out my_figures
```

To check a downloaded release, run `python tools/verify_release.py path/to/benta-ba-ang-solar-research-v1-institutional-r02.zip`. The script verifies each bundled hash, extracts the files to a temporary directory and reruns the tests and numeric results offline. The manifest detects changes to the package. It cannot authenticate an unsigned publisher.

For an independent reproduction, use a new output directory. To set up your own case, copy [examples/case.json](examples/case.json). Set demand, system size, AC and load capacity, performance ratio, municipal rate, opening credit balance, ineligible floor and consecutive periods. If you know the timing of demand, supply `hourly_load: "flat"` or an array of local-clock hourly consumption. Omit `grid_kwh` for continuous bounds; keep it to post amounts to centavos. Use `mode:"hourly"` to net energy within each hour. Use `"fine"` to allow a mismatch within the hour. The example sets `strict_tariff:true`; for July or September you must explicitly select a non-strict historical sensitivity scenario. Never provide credentials or upload a customer bill.

For a printable account of the results, read the [six-page illustrated research dossier](artifacts/Benta-ba-ang-Solar-Research-Brief.pdf).

Supporting material: [math and constructive proofs](docs/MODEL.md) · [tariff checks and primary citations](docs/TARIFFS.md) · [defense questions](docs/INTERVIEW.md) · [independent audit](docs/INDEPENDENT_QA.md) · [monthly CSV](artifacts/monthly_results.csv) · [exact fractions & chronological ledgers](artifacts/research_results.json) · [hourly endpoint certificates](artifacts/monthly_witnesses.csv) · [non-convex bill gap](artifacts/figure-02-tariff-cliff.svg).

### Independent checks and source files

The MIT License covers the original code, derivations and figures. An independent verifier read the PDFs with a different extraction engine and repeated the arithmetic without calling the original model. It checked all 300 modeled Meralco tariff fields, 180 source-example totals, 8,760 NASA timestamp/irradiance pairs, 216 DOE dated records, 17,520 hourly witness rows and 3,700,715 discrete monthly states. The verifier reproduced the same 158/180 bills to the centavo and found the same source-precision exceptions in July and September.

Read the [independent source and result audit](docs/INDEPENDENT_SOURCE_AUDIT.md) or [machine-readable audit results](artifacts/source-audit.json). The repository lists hashes for the raw Meralco PDFs without redistributing the files. See [LICENSE](LICENSE) for attribution to NASA POWER, the Philippine DOE, ERC and Meralco.

Checking accuracy against household invoices would require an independent primary source for the missing July and September rate precision, permission to use actual net-metering invoices, and the read cycles for those accounts. The implementation was AI-assisted and received independent verification and human review.

### Limits of the model

- The bounds describe the outcomes compatible with the model (partial identification). They do not estimate a causal treatment effect. Without customer quotes, meter readings or bills, the share of actual quotes the bounds would rule out remains unknown.
- NASA POWER estimates irradiance on a grid. Actual rooftop generation and feasible load patterns depend on orientation, tilt, shade, temperature, soiling, batteries, circuit limits, export rules and outages. The model allows fast changes in demand within an hour. A real household may have much narrower bounds.
- The PV and demand examples use calendar months in Philippine time. Check the utility's read cycle, fixed charges and non-lifeline rules near zero imports, local taxes, export rates, rounding and credit eligibility against the customer's circumstances. The example assumes a noncreditable floor of ₱0; the example makes no general claim about ERC rules.
- The study does not evaluate business viability, avoided emissions, installation cost, financing, degradation, tax treatment or monetary return. The [MIT License](LICENSE) covers the code and original artifacts. The upstream data retain their issuers' attribution.

### Primary materials

[Meralco historical rates](https://www.meralco.com.ph/governance/regulatory/rates-archive), [Meralco solar net metering](https://www.meralco.com.ph/residential/energy-solutions/solar-and-renewables/solar-net-metering), [ERC 2019 Annex A §14](https://www.meralco.com.ph/uploads/documents/solar/source-library-2026-10-01/045845f7f8b6854484438f77358283622c4ab8503afeb93851c8879e6eb82dab.pdf#page=12), [DOE Electricity Rates & Power Market Monitor](https://doe.gov.ph/data-and-prices/electricity), [NASA POWER hourly API](https://power.larc.nasa.gov/docs/services/api/temporal/hourly/). All 36 source IDs, raw fingerprints, exact data-host links, units and extraction tools are in [data](data/) and [tools](tools/).
