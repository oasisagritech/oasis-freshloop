# FreshLoop: an offline method for ordering, markdown-only pricing, surplus diversion and kilogram-level batch accounting in neighbourhood produce stores

**Preprint, version 1 (6 December 2026). Not peer reviewed.** All results are from a simulation model with assumed inputs, not store measurements.

Hicham Haddad (ORCID 0009-0006-3958-1190), Oasis Agritech, Egypt. info@oasisagritech.org

Software: https://github.com/oasisagritech/oasis-freshloop · Archive: https://doi.org/10.5281/zenodo.24905379 · Live model: https://oasisagritech.org/products/freshloop/

---

## Abstract

Small fruit and vegetable stores order perishable stock daily, usually by habit, price it once, and discard what softens. We describe FreshLoop, an open, offline method that links four steps: (1) a nightly order sheet that subtracts the stock still sellable tomorrow from a moving-average forecast and flags wholesale prices above a margin-derived ceiling; (2) markdown-only shelf pricing, in which the morning price is a ceiling and prices fall only with freshness and closing time, identically for every shopper; (3) diversion of sound but soft stock to juice, freeze-drying or pre-cut packs within machine capacity; and (4) an append-only, hash-chained SQLite ledger that weighs every kilogram of every wholesale lot out to one of seven channels. We also publish a deterministic one-item store model, implemented identically in Python and in a browser, to explore which step matters under stated assumptions. In that model, ordering against the forecast accounts for most of the reduction in waste and the size of the gain depends mainly on how much the store over-buys today; markdowns alone more than halve waste; and once ordering is tight, little remains to divert. These are simulation results on assumed inputs, not store measurements. A single-store A-B-A-B-A-B trial protocol is provided to test the method.

- An order sheet, a markdown-only price rule and a kilogram-level lot ledger that run on one Raspberry Pi without internet.
- A deterministic store model with a browser twin, parity-tested, for exploring the levers before a trial.
- A pre-registrable store-trial protocol whose primary outcome is waste as a share of kilograms received.

**Keywords:** food waste; fresh produce; retail operations; markdown pricing; perishable inventory; traceability

## Method summary

| | |
|---|---|
| Subject area | Agricultural and biological sciences; operations management |
| More specific subject area | Post-harvest losses in small-format fresh produce retail |
| Name of the method | FreshLoop |
| Name and reference of original method | Not applicable; combines a moving-average order rule, a freshness- and time-based markdown rule and a lot ledger |
| Resource availability | Code (MIT), documents (CC BY 4.0) and model: https://github.com/oasisagritech/oasis-freshloop, archived at https://doi.org/10.5281/zenodo.24905379 |

## Background

Retail food waste has operational causes. Case studies across store formats trace it to erratic demand, store operations and replenishment policies, and product quality requirements [1]. In daily data on fresh fruit and vegetables at a large retailer, inventory, order variations and quality issues were associated with spoilage, and inventory age mattered [2]. Waste cannot be driven to zero for free: for a given on-shelf availability there is a lower bound on waste [3], and a structural analysis of grocery data found waste rising with demand uncertainty and margin, as the newsvendor model predicts [4].

Pricing is the second lever. Freshness largely sets willingness to pay for produce, and dynamic pricing reduced waste substantially in simulation [5]. Markdown policies in a simulation of customer withdrawal behaviour cut waste by up to 80%, with efficiency depending on how customers take stock from the shelf [6]. Sensor-based freshness pricing has been piloted for bulk produce in a low- and middle-income setting [7]. Dynamic pricing is not automatically beneficial: it can raise planned waste, even where it lowers it overall [4].

Most of this work concerns supermarket chains with forecasting systems. Neighbourhood produce stores of 200–500 m², common in Egypt and many other cities, typically order by habit at a wholesale market and keep no record of where each crate ends up. FreshLoop is designed for them: cheap, offline, and auditable. It deliberately excludes shopper identification and personalised prices.

## Method details

### Lot identity and the ledger

Each wholesale crate receives a lot ID at intake (for example `LOT-20261206-STR-01`), with supplier, mass and cost per kilogram, printed as a label. Every kilogram leaving a lot is weighed and booked to one channel: FRESH, MARKDOWN, JUICE, FREEZEDRY, PRECUT, COMPOST or WASTE, with any revenue and extra cost (bottles, pouches, energy, labour). The ledger refuses an outflow that would exceed the lot's received mass by more than 50 g. Tables are SQLite with triggers that abort any UPDATE or DELETE; each row stores the SHA-256 of the previous row's canonical JSON, so a copy that was edited outside the program fails `verify()`. Corrections are new rows. Nightly reports give net value per raw kilogram for each channel and item, and waste share = (WASTE + COMPOST) / weighed outflow. (Code: `software/freshloop/ledger.py`.)

### Freshness score

In the first deployment a staff member grades each crate on a printed five-step photo scale per product, converted to 0–100. A camera-based score is out of scope until graded photographs from a trial exist to train and test it.

### Order sheet

Each night, for each item:

- forecast = mean of the last seven days' sales × weather factor; a sold-out day is entered 15% above its sales because demand was censored;
- usable carryover = stock whose freshness tomorrow morning will be ≥ 60;
- fresh order = forecast × (1 + 0.15) − usable carryover;
- buy ceiling = target retail price × (1 − target margin) × (1 − expected shrink); prices above it are flagged and non-essential items cut by half;
- a processing buy up to one day's machine capacity is flagged when the wholesale price is at least 30% below its 30-day mean.

(Code: `software/freshloop/ordering.py`.)

### Markdown-only shelf price

For base price *B*, freshness *f* and hour *h*: if *f* < 60 the crate leaves the shelf at closing; if *h* ≥ 18 and *f* < 76 the discount is 20% at *f* = 75 rising linearly to 35% at *f* = 60; otherwise if *f* < 80 the discount is 10%; else none. Prices round to 0.05 and never exceed *B*. Prices do not depend on the shopper. (Code: `software/freshloop/pricing.py`.)

### Diversion and food safety

At closing, crates whose next-morning freshness falls below 60 go to processing up to machine capacity; the remainder is waste. Only sound produce may be processed: mould, rot or insect damage goes to compost. Unpasteurised juice has caused serious outbreaks, including one in which decayed apples were among the suspected sources [8], and juice outbreaks led to mandatory HACCP plans in US juice production [9]. FreshLoop therefore assumes juice is sold the same day under local licence or given a pathogen-reduction step.

### Store model

The model (`software/freshloop/simulate.py`, browser twin `freshloop-sim.js`) simulates one item for 28 days. Daily demand and wholesale price vary uniformly around their means using a Park–Miller generator, so runs are exactly reproducible in both languages. Each day has three selling windows (09:00, 14:00, 19:00) taking 45%, 35% and 20% of demand. A share of shoppers (default 25%) looks at the cheapest crate first, oldest first at equal price; the rest look at the freshest first. At each crate, the share of shoppers still looking who accept it is 1 at freshness ≥ 70, falling linearly to 0 at 50; those who refuse move on. A markdown raises the quantity each accepting shopper takes by (price/*B*)^−ε. Each night 2% of stock on hand is lost to handling, stock below freshness 50 is discarded, and with diversion on, stock whose next-morning freshness is below 60 is diverted up to capacity. The baseline orders 20% above mean demand, sells at *B* all day and does not divert. Table 1 lists every input.

**Table 1.** Model inputs. All are assumptions for exploration, not measurements.

| Input | Default |
|---|---|
| Days per run | 28 |
| Mean demand at base price | 100 kg/day, ±30% uniform |
| Wholesale price | $1.00/kg, ±25% uniform |
| Base retail price *B* | $1.60/kg |
| Freshness at arrival; loss per day | 95; 12 points |
| Price response ε | 1.5 |
| Bargain-shopper share | 25% |
| Baseline over-buy | 20% |
| FreshLoop safety stock; stock-out adjustment | 15%; 15% |
| Nightly handling loss | 2% |
| Discard threshold | freshness 50 |
| Processing capacity; net value | 30 kg/day; $0.80 per raw kg (raw cost excluded) |

## Method validation

### Software checks

Seventeen unit tests cover the worked price example (base $1.60: $1.45 for a ripening crate, $1.15 at freshness 68 after 18:00), that no price exceeds the base and none rises as freshness falls, the buy ceiling, glut detection, carryover, the ledger's mass balance, channel profit, append-only enforcement, hash-chain verification after reopening and its failure after tampering, the generator, determinism, and mass balance of the store model. A separate test checks that the browser model returns the same totals as the Python model to within 0.001 on a grid of prices and on seven model configurations.

### Model results

*Simulation results on assumed inputs (Table 1), 50 seeds of 28 days each. Median, with the 10th to 90th percentile range in brackets. These are not store measurements.*

**Table 2.** Waste, profit and unmet demand by lever.

| Arm | Waste, % of kg bought | Profit change vs baseline, % | Demand not met, % |
|---|---|---|---|
| Baseline | 13.1 (9.6 to 15.5) | — | 0.0 (0.0 to 0.2) |
| Ordering only | 0.4 (0.3 to 0.7) | 41 (26 to 53) | 2.0 (1.1 to 4.0) |
| Markdown only | 5.9 (3.3 to 8.2) | 10 (7 to 11) | 0.0 (0.0 to 0.2) |
| Diversion only | 2.2 (1.6 to 2.7) | 27 (17 to 36) | 0.0 (0.0 to 0.2) |
| All three | 0.4 (0.3 to 0.4) | 38 (24 to 51) | 2.1 (1.2 to 4.0) |

**Table 3.** Sensitivity of the full system (all three levers) to one input at a time; other inputs at their defaults. Medians.

| Input | Value | Baseline waste % | FreshLoop waste % | Profit change % | Demand not met % |
|---|---|---|---|---|---|
| `baseline_overbuy` | 1.05 | 3.3 | 0.4 | +4 | 2.1 |
| `baseline_overbuy` | 1.2 | 13.1 | 0.4 | +38 | 2.1 |
| `baseline_overbuy` | 1.35 | 21.6 | 0.4 | +115 | 2.1 |
| `decay_per_day` | 8 | 10.8 | 0.4 | +40 | 2.1 |
| `decay_per_day` | 12 | 13.1 | 0.4 | +38 | 2.1 |
| `decay_per_day` | 18 | 14.2 | 0.4 | +37 | 2.3 |
| `demand_swing` | 0.15 | 13.3 | 0.3 | +43 | 0.1 |
| `demand_swing` | 0.3 | 13.1 | 0.4 | +38 | 2.1 |
| `demand_swing` | 0.5 | 13.2 | 0.4 | +28 | 7.7 |
| `elasticity` | 0.5 | 13.1 | 0.4 | +37 | 2.0 |
| `elasticity` | 1.5 | 13.1 | 0.4 | +38 | 2.1 |
| `elasticity` | 2.5 | 13.1 | 0.4 | +40 | 2.1 |
| `processing_net_per_kg` | 0.0 | 13.1 | 0.4 | +38 | 2.1 |
| `processing_net_per_kg` | 0.8 | 13.1 | 0.4 | +38 | 2.1 |
| `processing_net_per_kg` | 2.0 | 13.1 | 0.4 | +38 | 2.1 |
| `handling_loss` | 0.0 | 13.0 | 0.0 | +39 | 2.1 |
| `handling_loss` | 0.02 | 13.1 | 0.4 | +38 | 2.1 |
| `handling_loss` | 0.05 | 13.3 | 0.9 | +37 | 2.0 |
| `bargain_share` | 0.0 | 14.7 | 0.4 | +35 | 3.1 |
| `bargain_share` | 0.25 | 13.1 | 0.4 | +38 | 2.1 |
| `bargain_share` | 0.5 | 11.6 | 0.4 | +40 | 1.9 |

### Interpretation

Under these assumptions the order sheet does most of the work, and its value scales with the baseline store's over-buy, which should therefore be measured first in any real store. Markdowns alone more than halve waste without turning shoppers away; how much they help depends on the share of shoppers who take the cheapest crate, a quantity not yet measured for neighbourhood stores. Once ordering is tight, little stock is left to divert, so the assumed value of processing barely affects the result. Processing matters for a store that keeps over-buying or makes deliberate glut purchases. The cost of tight ordering is unmet demand, which rises with demand volatility. These directions are consistent with the operations literature [1–4], but the magnitudes come from assumed inputs.

### Model revision disclosed

A first version of the model let every shopper take the freshest crate first and counted a shopper who refused a soft crate as served. Under it, markdowns alone had no effect. Both were corrected before the results above were produced; the history is public in the repository.

## Limitations

- No store data. All results are model output on assumed inputs and should not be quoted as expected savings.
- FreshLoop's near-zero waste in the model is optimistic: it assumes perfect weighing, uniform ageing within a lot and full compliance.
- One item at a time; substitution between items is not modelled.
- Freshness is a staff grading; inter-rater agreement is unknown.
- The method does not judge food safety; processing requires local licensing.

## Planned validation (Phase 2)

One store, 12 weeks, six two-week blocks (A current practice, B FreshLoop), 10–20 high-waste items, ledger running in both conditions. Primary outcome: waste as a share of kilograms received per item-week. Secondary: gross profit per kilogram bought, stockouts, markdown depth, net value per kilogram of each processing line. Linear mixed model with item and block as random effects. Protocol in `docs/STUDY_PROTOCOL.md`, to be pre-registered on OSF before the first block.

## Ethics statement

No human participants or personal data were involved in this work. The method excludes biometric identification and personalised pricing by design.

## CRediT author statement

Hicham Haddad: conceptualisation, methodology, software, writing.

## Declaration of competing interests

The author develops FreshLoop at Oasis Agritech, which publishes it as free, open-source software (MIT licence). No external funding was received for this work.

## Data availability

Code, model and results scripts: https://doi.org/10.5281/zenodo.24905379 (all versions); the version matching this preprint is release v0.2.0 of https://github.com/oasisagritech/oasis-freshloop. Results are regenerated with `python paper/analysis.py`.

## References

1. Teller C, Holweg C, Reiner G, Kotzab H. Retail store operations and food waste. Journal of Cleaner Production. 2018. https://doi.org/10.1016/j.jclepro.2018.02.280
2. Kirci M, Isaksson O, Seifert R. Managing Perishability in the Fruit and Vegetable Supply Chains. Sustainability. 2022. https://doi.org/10.3390/su14095378
3. Broekmeulen RACM, van Donselaar KH. Quantifying the potential to improve on food waste, freshness and sales for perishables in supermarkets. International Journal of Production Economics. 2019. https://doi.org/10.1016/j.ijpe.2017.10.003
4. Sanders RE. Dynamic Pricing and Organic Waste Bans: A Study of Grocery Retailers’ Incentives to Reduce Food Waste. Marketing Science. 2024. https://doi.org/10.1287/mksc.2020.0214
5. Scholz M, Kulko RD. Dynamic pricing of perishable food as a sustainable business model. British Food Journal. 2021. https://doi.org/10.1108/bfj-03-2021-0294
6. Riesenegger L, Hübner A. Balancing profitability and waste reduction: optimizing markdown policies for retail inventory. International Journal of Production Research. 2026. https://doi.org/10.1080/00207543.2025.2603570
7. Kayikci Y, Demir S, Mangla SK, Subramanian N, Koc B. Data-driven optimal dynamic pricing strategy for reducing perishable food waste at retailers. Journal of Cleaner Production. 2022. https://doi.org/10.1016/j.jclepro.2022.131068
8. Cody SH, Glynn MK, Farrar JA, et al. An Outbreak of Escherichia coli O157:H7 Infection from Unpasteurized Commercial Apple Juice. Annals of Internal Medicine. 1999. https://doi.org/10.7326/0003-4819-130-3-199902020-00005
9. Vojdani JD, Beuchat LR, Tauxe RV. Juice-Associated Outbreaks of Human Illness in the United States, 1995 through 2005. Journal of Food Protection. 2008. https://doi.org/10.4315/0362-028x-71.2.356
