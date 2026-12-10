# When two kilowatt-hours of storage move a bill across a tariff step

A **hypothetical four-hour trace** under the April 2025 Meralco rate schedule has **401.75 kWh** of monthly imports with solar alone. A 2 kWh battery brings imports to **399.95 kWh**. Modeled cash due drops from **₱5,683.66 to ₱5,448.01**. The **₱235.65** difference is operating cash only: no purchase price, battery aging, lifetime, or payback is inferred.

| Slot (one hour each) | End-use load | PV | AC charge | AC discharge | End SOC |
|---:|---:|---:|---:|---:|---:|
| 1 | 1 | 3 | 1.5625 | 0 | 1.25 |
| 2 | 1 | 2 | 0.9375 | 0 | 2 |
| 3 | 2 | 0 | 0 | 1.8 | 0 |
| 4 | 2 | 0 | 0 | 0 | 0 |

Every entry except slot number is **kWh**. The remainder of the illustrative month is 397.75 kWh of grid load with no PV and no battery movement. Direct solar serves load before charging. Charging takes 2.5 kWh and returns 1.8 kWh; the remaining 0.7 kWh is lost, not credited. Several schedules can have the same monthly bill; the table gives one feasible optimum in the discrete model.

### Reproduce the witness

```sh
python -m solar.storage_dispatch
python -m pytest -q
```

`optimize(slots, battery, tariff=..., background_load=...)` accepts exact values such as `"1/4"` rather than binary floats. `Slot(hours, load_kwh, pv_kwh)` contains energies for a slot, not power. A 2 kW AC power limit permits at most 1 kWh over 30 minutes. Capacity is internal energy; SOC changes in 0.25 kWh internal steps in the example. Charge and discharge efficiencies are respectively 0.8 and 0.9. SOC starts and ends at zero. Charging from grid, discharging to grid, simultaneous charge/discharge, self-discharge, and compounding credit across billing months are excluded.

### What the algorithm proves

It enumerates reachable pairs **(end SOC, cumulative internal charge)** in time order. For a fixed pair, cumulative internal discharge equals cumulative internal charge minus SOC. Thus the meter totals, all future choices and the eventual monthly bill depend only on the state, under the stated assumptions. A predecessor for each state reconstructs a feasible trace. The solver considers *every* reachable terminal-throughput value rather than assuming maximum throughput is optimal. This gives an optimum for the declared SOC grid, not for continuous dispatch. The budget is 32 slots, 64 capacity ticks and two million candidate transitions; oversized searches stop instead of quietly approximating.

The test suite independently enumerates tiny action sequences, calculates their cash cost directly with Decimal tariff components, and checks returned schedules slot by slot. Zero capacity reduces exactly to PV alone. Shuffling the PV arrival can change what is feasible.

**Boundary:** This counterfactual applies the historical, unrounded central April rate schedule and same-month export credit, floored at zero cash due. The social-subsidy basis is end-use load (battery losses excluded). That is a modeling assumption, not a claim about an approved battery settlement contract. The four hours are constructed to expose a discontinuity, not taken from a real household or the repository's irradiance series. [Tariff provenance and precision](docs/TARIFFS.md).

## Original research and sources


> **On a 450 kWh Meralco bill (April 2025), a 2 kWp Manila solar array can reduce your monthly cash bill by ₱2,541.72 to ₱4,772.58—yet saving *exact* ₱3,000 is mathematically impossible.**

![Why saving exact ₱3,000 is impossible on a 450 kWh Meralco bill](artifacts/social-preview-cliff.png)

**What can a monthly electricity bill actually tell you about a solar quote in Manila?** Less than a single payback number suggests, but enough to rule out inflated claims. This offline applied-math study finds every defensible extreme under stated power, billing, and settlement assumptions—supplying exact load-path witnesses instead of guessing a typical household.

**Open-source release (MIT License):** [Six-page institutional research dossier (PDF)](artifacts/Benta-ba-ang-Solar-Research-Brief.pdf) · [Technical companion (HTML)](artifacts/Benta-ba-ang-Solar-Technical-Companion.html) · [Three publication plates](docs/FIGURE_REVIEW.md) · [Independent source audit](docs/INDEPENDENT_SOURCE_AUDIT.md)

[The Missing ₱3,000 (75-second film, MP4)](artifacts/the-missing-3000.mp4) traces the jump in modeled April savings when grid imports drop to 400 kWh. [English captions (SRT)](artifacts/the-missing-3000.en.srt).

### Can my exact saving happen?

Run `python -m solar.april_claim 3000` for a three-row meter check. The rows show both sides of the 400 kWh breakpoint. The decision checks every attainable segment, not just those three rows. Try `3200` for comparison. The historic calculation uses unrounded money; rounding the displayed result does not define membership.

### The one-minute result

For **April 2025**, the no-solar bill modeled for a non-lifeline customer at 450 kWh is **₱6,389.53**. A horizontal 2 kWp array at an assumed 0.80 performance ratio produces **326.472992 modeled kWh** from satellite-derived hourly irradiance estimates. With only a monthly load total, and a 4 kW maximum load, the continuous model admits **₱2,541.72 to ₱4,772.58** of cash bill reduction. Both ends have constructive physical witnesses. This is a historical *set of possibilities*, not a prediction, probability, quote, payback date or recommendation to buy.

| April claim or assumption | What the calculation says |
|---|---|
| “Save ₱5,500 in this billing period” | Outside the upper bound; rejected **for these inputs**. |
| “Save exactly ₱3,000” | Inside the envelope, but impossible in this model: the all-units distribution rate jumps when imports cross 400 kWh. Exact point membership checks each branch separately. |
| Average retail rate × monthly PV = ₱4,635.58 | Not an upper bound. A feasible path saves ₱137 more. It is not a retail-credit formula either. |
| Assume uniform hourly demand, net energy within each hour | ₱3,972.25. Know the same household’s hourly totals, but permit physically admissible within-hour mismatch, and the interval is **₱2,541.72–₱3,972.25**. |
| Post import bills and export credits to cents, restrict feasible self-use to a 0.001 kWh grid | **₱2,541.72–₱4,772.57**, exact for the stated discrete model. 326,473 attainable grid states, only 150 billed, with an independently testable pruning proof. This grid is a modeling choice, not a confirmed meter specification. |

**Why a second model?** The first treats money and energy as exact rationals, then rounds for display. The second really posts rounded bills and credits at each step. Their one-centavo difference is a result, not a formatting error.

### Can you trust the bill calculator?

| Evidence gate | Actual result |
|---|---|
| Historical import tariffs | 12 monthly schedules plus 12 generation tables; expected totals independently extracted from 12 official typical-bill tables. 36 source PDFs hash-verified; files not redistributed. |
| Specification check, Jan–Jun | **90/90** ordinary example bills match the published centavo. |
| Chronological test, Jul–Dec | **68/90** exact, worst difference **₱0.10**. Higher-precision system-loss amounts appear in July and September examples than in their four-decimal public schedules. No coefficients were refitted to the answers. |
| Full-year benchmark coverage | **158/180** exact (10 complete months); **180/180** inside the published-rate precision envelopes under the documented rate-rounding assumption. `strict=True` refuses both unresolved months. |
| Real inputs | **8,760 unique consecutive local hours** at 14.60°N, 120.98°E; two DOE historical series with 108 dated slots each. DOE average prices are a cross-check, not substitutes for household marginal rates. |
| Offline verification | **40 tests passed, 188 subtests passed**. Independent grid oracle enumerated 6,408 single-month cases and 374 two-month paths/bank scenarios. |
| Customer net-metering invoices | **Not validated against private customer statements.** Model uses one commissioned account, same-period credit, carryover, a specified noncreditable floor, and weighted pre-adjustment generation rates. The apartment, roof, read dates and actual credit eligibility can differ. |

### Where time matters

Run twelve independent **physical** month models but settle them **chronologically**. At 450 kWh in each month, 2 kWp, and 0.5% local tax, the continuous 2025 range is **₱20,917.94–₱41,443.71**, against a modeled no-solar total of ₱75,004.91. July/September use central published rates. Allowing each of their loss rates to differ by up to 0.00005 peso/kWh gives an outer annual envelope of **₱20,917.94–₱41,443.73**, versus ₱41,443.71 at the published central upper end. This covers that specific coefficient uncertainty only, not customer invoice accuracy.

A second, deliberately extreme, example alternates 80 and 650 kWh with a 4 kWp array. The true modeled range with carryover is **₱41,835.87–₱60,387.73**. Resetting the bank every month gives ₱28,049.33–₱47,615.22 instead. Neither ending credit nor equipment cost is included in cash saved. The difference illustrates a bookkeeping error, not an earnings opportunity. [See credit-bank graphic](artifacts/figure-03-credit-bank.png).

### Reproduce it

Run from this directory. The core, cached study, and scenario CLI need only Python's standard library. The optional file below pins the analysis/figure/test environment used for this build; online source extraction is optional. On Windows use `py -3.13` where the examples say `python`.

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

To independently check a downloaded release, run `python tools/verify_release.py path/to/benta-ba-ang-solar-research-v1-institutional-r02.zip`. It verifies every bundled hash, extracts into a temporary directory, reruns the suite, and replays the numeric outputs without network access. The included manifest verifies packaging integrity, not the authenticity of an unsigned publisher.

Use a **new output directory** for independent reproduction. For a custom case, copy [examples/case.json](examples/case.json). Change total demand, system size, AC/load capacity, PR, municipal rate, starting bank, ineligible floor and consecutive periods. Supply `hourly_load: "flat"` or an array of local-clock hourly consumption instead of assuming unknown timing. Omit `grid_kwh` for continuous bounds; retain it for centavo-posted results. `mode:"hourly"` nets energy within an hour, `"fine"` allows intra-hour mismatch. The example sets `strict_tariff:true`; July/September require an explicit non-strict historical sensitivity scenario. Never provide credentials or upload a customer bill.

**Start with the [six-page illustrated research dossier](artifacts/Benta-ba-ang-Solar-Research-Brief.pdf).**

**Inspect:** [math and constructive proofs](docs/MODEL.md) · [tariff checks and primary citations](docs/TARIFFS.md) · [defense questions](docs/INTERVIEW.md) · [independent audit](docs/INDEPENDENT_QA.md) · [monthly CSV](artifacts/monthly_results.csv) · [exact fractions & chronological ledgers](artifacts/research_results.json) · [hourly endpoint certificates](artifacts/monthly_witnesses.csv) · [non-convex bill gap](artifacts/figure-02-tariff-cliff.svg).


### Build-completion & public release scope

**Verified, reproducible historical applied-math study (MIT License for original code, derivations, and figures).** An independent verifier used a different PDF extraction engine and independent arithmetic rather than calling the original model. It verified all 300 modeled Meralco tariff fields, 180 source-example totals, 8,760 NASA timestamp/irradiance pairs, 216 DOE dated records, 17,520 hourly witness rows, and 3,700,715 discrete monthly states. All **158/180** nominal centavo reproductions and both source-precision exceptions (July/September) were independently recovered.

Read the [independent source and result audit](docs/INDEPENDENT_SOURCE_AUDIT.md) or [machine-readable audit results](artifacts/source-audit.json). Raw Meralco PDFs are hash-referenced and **not redistributed**; see [LICENSE](LICENSE) for upstream public dataset attribution (NASA POWER, Philippine DOE, ERC, Meralco).

**Before claiming household invoice accuracy:** verify missing July/September rate precision from an independent primary source and test against permissioned net-metering customer invoices and actual utility read cycles. Implementation was AI-assisted with independent verification and human review.

### What this does not establish

- This is partial identification **under a model**, not an estimated causal treatment effect or empirical share of quotes rejected. No customer quotes, meter readings or bills were used. Practical rejection rates are unknown.
- NASA POWER is a gridded irradiance estimate, not a rooftop meter. Orientation, tilt, shading, temperature, soiling, batteries, circuit constraints, anti-export rules and outages change generation or feasible load paths. The model permits intentionally extreme, fast within-hour schedules; a real household may have much narrower bounds.
- The PV and load examples use calendar months in Philippine time; do not equate these with an individual utility read cycle. The fixed-charge and non-lifeline model near zero imports, LGU-specific taxes, precise export rates, rounding and creditability require customer-specific evidence. Noncreditable floor = ₱0 is a transparent scenario, not a blanket ERC claim.
- Business viability, avoided emissions, installation cost, financing, degradation, tax treatment, and monetary return are **not evaluated**. Code and original artifacts are released under the [MIT License](LICENSE); upstream datasets retain their issuers' provenance. Implementation was AI-assisted and independently audited.

### Primary materials

[Meralco historical rates](https://www.meralco.com.ph/governance/regulatory/rates-archive), [Meralco solar net metering](https://www.meralco.com.ph/residential/energy-solutions/solar-and-renewables/solar-net-metering), [ERC 2019 Annex A §14](https://www.meralco.com.ph/uploads/documents/solar/source-library-2026-10-01/045845f7f8b6854484438f77358283622c4ab8503afeb93851c8879e6eb82dab.pdf#page=12), [DOE Electricity Rates & Power Market Monitor](https://doe.gov.ph/data-and-prices/electricity), [NASA POWER hourly API](https://power.larc.nasa.gov/docs/services/api/temporal/hourly/). All 36 source IDs, raw fingerprints, exact data-host links, units and extraction tools are in [data](data/) and [tools](tools/).
