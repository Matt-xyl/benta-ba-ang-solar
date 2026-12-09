# Identification notebook • derivations and replication conventions

## 1. What information does the model condition on?

For each one-hour local interval t, let gₜ be modeled potential PV energy; 0 ≤ gₜ ≤ p. The admissible unobserved household has 0 ≤ load power ≤ c, a total monthly demand L and no battery. If hourly load energies lₜ are known, enforce each exactly. Otherwise allow 0 ≤ lₜ ≤ c and Σlₜ=L. PV remains bounded by p, has measured/model-derived energy gₜ in that hour, and is not curtailed. c and p are in kW; energy per 1-hour interval is in kWh. No assumption of independence between load and sunlight: bounds allow extreme dependence. Across *different months*, the feasible set is the Cartesian product of the declared monthly restrictions; a shared appliance schedule or storage state invalidates that separability.

Generation = min(AC capacity, GHI in Wh/m² × DC kWp × PR / 1000). One hour at 1000 Wh/m² corresponds to one peak-sun-hour. At PR=0.8, 2 kWp yields 1.6 kWh before clipping. This is a horizontally mounted reference proxy, **not** a plane-of-array engineering simulator.

## 2. Sharp feasible self-use, including sub-hour mismatch

**Hourly netting.** Sₜ = min(lₜ,gₜ). Given only L, the maximal sum is min(L,Σmin(c,gₜ)): first allocate load opposite available PV up to min(c,gₜ), then fill unused capacity. For the minimum, concavity of Σmin(lₜ,gₜ) over a box-constrained simplex implies at least one minimizing extreme point: every coordinate but possibly one is 0 or c. Fill the lowest-g hours to c, with the residual in the next one. To see the ordering, the incremental cost of assigning a full rather than a partial slot r is min(c,g)–min(r,g), nondecreasing in g; charging a positive slot instead of zero likewise costs more at higher g. Swapping inverted pairs never increases the objective.

**Within-hour mismatch.** For fixed hourly energy totals l,g, the *sharp* lower bound is

```text
s_min(l,g) = min(c,p) max(0, l/c + g/p – 1)
s_max(l,g) = min(l,g).
```

The upper bound follows from energy conservation and is attained by constant powers equal to both hourly means. For the lower bound, normalized powers x,y lie in [0,1]; min(cx,py) ≥ min(c,p) max(0,x+y−1). Integrate and use convexity of max(0,z). Equality is possible by putting load at full rate first for l/c of the hour and solar at full rate last for g/p of the hour. They overlap only where unavoidable. If only the monthly load is known, hour t has a zero-overlap capacity of c(1−gₜ/p). Fill these first, then spill any excess into any remaining hour: the marginal overlap after each threshold is the same, min(c,p)/c. The upper bound uses the same maximal allocation as hourly netting.

**Every intermediate S is physically admissible** under these restrictions. For sub-hour bounds, time-share the low and high witness schedules *inside each hour* by α=(S−lo)/(hi−lo): run duration-scaled versions of the low path for 1−α of the hour and the high path for α. Each hour retains its original PV energy/caps and any imposed hourly load; the sum retains L. For hourly netting interpolate the endpoint load vectors. The objective is continuous; solve along breakpoints when lₜ=gₜ to return an exact load vector. No Monte Carlo or approximate global optimizer is needed. The routine returns constructive certificates in `overlap.py` and `monthly_witnesses.csv`, which stores the two hourly load vectors plus their within-hour mixing share.

**Why this can be loose:** Giving an hour’s average solar energy does not identify its within-hour power shape. No household appliance ramp, minimum dwell time, occupancy, temperature or clear-sky shape is enforced. More credible restrictions shrink the set; they cannot be silently assumed.

## 3. Bills do not preserve all intermediate savings values

Import I=L−S. Export E=G−S with G=Σgₜ. B(I;L) is the non-lifeline import bill with social subsidies assessed on total consumption L (imports + onsite use); the no-PV baseline B(L;L) is the ordinary bill. The capacity of the customer, interconnection, eligibility and applied export rate are assumptions, not identified by GHI.

The public 2025 tariff has four all-unit distribution tiers; exact category at 400 kWh belongs to the lower tier. Above 650 kWh a separate tax has **marginal** kinks. `Curve` reconstructs each known affine branch in rational arithmetic from two interior points and evaluates the documented endpoints independently. With subsidy basis fixed, the adjustment to an ordinary bill at import I is (L−I) × (lifeline + senior marginal subsidies) × (1 + VAT-other + franchise-tax rate). Signed credits are retained.

For an eligible whole-bill example, the net debit before carry is N(S)=B(L−S;L)−v(G−S). Within each branch N is affine in S. Break the physical range at every preimage of a tariff boundary; test the closed exact points and the endpoints/one-sided limits of the intervening **open** branches. Constant branches have an interior witness. Report an infimum/supremum if the optimum is not attained. For an exact cash-savings quote, solve the affine equation inside every branch and test closed boundary points and any cash-floor plateaus. The image can have gaps. For example, the April post-solar bill jumps at S=50 as grid imports fall to 400 kWh; “between minimum and maximum” is not the same as attainable. Real quotes expressed only to a peso have rounding ambiguity; `Month.quote` explicitly checks an *exact* amount, not a nearby-amount tolerance interval.

## 4. Chronological settlement theorem

Let Fₘ be an identified or explicitly assumed **peso** floor that export credits may not offset on this account. It must be nonnegative and no greater than the smallest gross bill in the considered set. Denote Bₘ gross import bill, Vₘ=vₘEₘ same-period export credit, K₀ opening credit bank, and Nₘ=Bₘ−Fₘ−Vₘ. Monthly:

```text
credit used = min(Bₘ−Fₘ, Kₘ₋₁+Vₘ)
cash due    = Bₘ − credit used
new bank    = Kₘ₋₁ + Vₘ − credit used.
```

This bank is not a cash payout. All results here assume one continuing commissioned account, same-period availability, no expiry or transfer in the horizon, no cash-out and fixed monthly Fₘ. No-solar counterfactual is the ordinary gross bill, without a pre-existing solar bank (opening K₀=0 in both headline examples). Exclude household-specific fees unless their basis is known; Fₘ does not emulate an arbitrarily energy-dependent eligibility rule.

With cumulative prefix Pₖ=Σₘ≤ₖ Nₘ−K₀, the total cash is

```text
ΣFₘ + max(0, maxₖ Pₖ).
```

Proof: excluding F, cash accumulates only when the current bank cannot cover a new debit. By induction cumulative cash after k equals the largest positive shortfall over prefixes up to k. Reflecting the running shortfall this way leaves a nonnegative bank and satisfies the recurrence. The function is nondecreasing in every Nₘ. Under separable monthly physical restrictions, choosing all coordinate infima or all suprema yields the **sharp** lower/upper limit of total cash. Subtract cash bounds in reverse order from the no-PV baseline to obtain savings bounds. This does not equal the sum of independent monthly settlements in general.

For a maximal cash bound, one binding prefix whose coordinates can all attain their coordinate maxima suffices. For a minimal cash bound, *all* binding prefixes must be able to attain their infima; for any nonbinding prefix, perturb an open coordinate toward its one-sided limit by less than the smallest slack. The empty zero prefix is always attainable. `horizon` returns both the bound and a feasible witness/ledger; when unattainable, the witness is *not* mislabeled as an extremizer.

## 5. Whole-centavo posting on an energy grid

The continuous model is not an invoice made of rounded lines. `MeshMonth` restricts monthly S to points kh inside the **same physical interval**, with specified h (0.001 kWh in the examples); each has a physical witness by §2. Compute import bills using `Tariff.bill`’s month-specific ordinary public rounding convention plus the gross subsidy base. Round the computed monthly export credit separately to two decimals; carry and settle credits in whole centavos. QE meter resolution, override rates and exact posting scope are not independently customer-verified.

**Certifiable pruning:** Jan–Apr’s ordinary schedule rounds once. May onward independently rounds five VAT groups, local franchise tax and the final amount, so the posted import bill differs from the corresponding unrounded modeled amount by ≤₱0.035. Rounding earned credit adds ≤₱0.005. Thus |Nposted−Nraw|≤₱0.040 *for the same published coefficient set*. This is separate from rate-publication uncertainty in July/September. In a linear band raw values move monotonically. No point whose raw debit is over ₱0.080 worse than the best raw grid endpoint can beat it even under opposite rounding errors. Conservatively search every point within ₱0.100 of the chosen band-endpoint value, plus exact grid tariff-boundary atoms. Flat bands search all their points. Apply both extrema, settle using the same chronological theorem. Pruning does not change the exhaustive optimum.

## 6. Data lineage and replication checks

- [NASA POWER hourly](https://power.larc.nasa.gov/docs/services/api/temporal/hourly/): one documented request (see `data/observation_sources.json`), source SYN1DEG; start includes Dec 31 of the preceding UTC year. Normalize to UTC+08:00, enforce all 8,760 unique consecutive labels and original units. Never silently fill missing-hour sentinel values. The source grid location is not a claimed roof geolocation.
- [DOE monitor](https://doe.gov.ph/data-and-prices/electricity): residential and generation historical summaries, MERALCO row only. Preserve dated missing slots, no imputation or use in customer settlement. Their historical averages need not equal either the marginal retail/import tariff or the QE credit. For April 2025 the DOE generation summary 7.78 is **not** substituted for the scenario’s 7.7854.
- Before re-fetching mutable upstream time series, use a separate directory and compare the pinned hashes, label order, units and timezone. See `python tools/fetch_inputs.py --help`. For tariffs see [TARIFFS.md](TARIFFS.md). All historical schedules are for the 2025 paper experiment, not today’s quote.
- Programmatic truth checks include construction of hourly witnesses, exact rational discontinuity and bank plateau cases, discrete credit-bank enumeration, source-defined 180-cell chronological validation and independent brute-force comparisons. Full tests and source are in the bundle. To validate actual net-metering statements requires appropriately consented import/production registers, billed date range, eligibility/rates, opening bank and itemization. No such customer evidence was available for this study.

### Printed-rate sensitivity is distinct from posting-rounding precision

For July and September, vary only public system-loss rates independently by ±0.00005 PHP/kWh. For a fixed physical path, let s be total savings. The prefix theorem writes s as the minimum of (sum baseline − floors − prefix debits) over prefixes, including the empty zero prefix. Increasing one system-loss rate increases its corresponding baseline bill by L times the positive VAT/local-tax multiplier and its with-PV import debit by (L−S) times that same multiplier. If the month is in the prefix, the marginal change is S times the multiplier; outside, it is L times the multiplier. All these slopes are nonnegative, so the minimum and its optimized endpoints are nondecreasing in each loss rate. Thus lower-all/upper-all coefficients enclose the continuous savings envelope under this particular uncertainty model. In the full-year headline scenario the low-rate envelope is ₱20,917.94–₱41,443.69; the high-rate envelope is ₱20,917.94–₱41,443.73. These are *not* confidence intervals. Other components and undocumented account fees may matter much more.
