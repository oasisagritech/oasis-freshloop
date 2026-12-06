# FreshLoop: ordering, markdown-only pricing, surplus diversion and a batch ledger for neighbourhood produce stores

**Blueprint V3 and study plan.** Formerly "AIHUT" (V2, 2026-12). Oasis Agritech, Hicham Haddad (ORCID 0009-0006-3958-1190). Software MIT, documents CC BY 4.0.

**Stage: concept with working software.** The ordering, pricing and ledger code runs and is tested. The store model runs on assumed inputs. Nothing has been run in a store yet. Every number below that comes from the model is labelled as model output.

---

## 1. What FreshLoop is

A produce store of 200–500 m² buys perishable stock every morning, prices it once, and throws away what goes soft. FreshLoop links four steps that are usually handled separately:

1. **Order** against a simple demand forecast, minus the stock that will still be sellable tomorrow, with a wholesale price ceiling for each item.
2. **Mark down, never mark up.** The morning price is the ceiling for the day. Prices only fall, as freshness drops and closing time nears.
3. **Divert** sound but soft stock at closing to juice, freeze-drying or pre-cut packs, within what the machines can take. Peel, pulp and trim go to compost or BSF-Pulse larvae.
4. **Record** every kilogram of every wholesale lot in an append-only ledger by the channel it left through (fresh, markdown, juice, freeze-dried, pre-cut, compost, waste). The ledger gives profit per kg for each channel and feeds tomorrow's order.

FreshLoop runs on one Raspberry Pi in the store. It keeps working with no internet; wholesale prices and weather forecasts are used when available and cached when not ("offline-tolerant").

### What changed from V2 (AIHUT)

| V2 | V3 | Why |
|---|---|---|
| "Morning peak" full margin, lower prices later | Morning price is a **ceiling**; only markdowns | Surge pricing on food draws public backlash and is hard to defend in a waste study. Markdowns are already accepted practice. |
| Face and appearance recognition at checkout for personalised prices and gifts | **Removed.** Opt-in loyalty by QR card or phone number | Faces are sensitive biometric data under Egypt's Law 151/2020, the EU GDPR (Art. 9), the EU AI Act and Illinois BIPA. Personal prices by face would block ethics approval. A loyalty card gives the same rewards. |
| SMS/WhatsApp to regulars "within 1 km" | Opt-in list, no location data | Same reason. |
| "100% offline" with live price feeds | Offline-tolerant | The two claims contradicted each other. |
| Juice yield 85–92% | 55–80% depending on produce; pulp is often 20–45% of input | 85–92% is not typical for cold presses. |
| "3–4% inedible residue" | Residue measured per lot in the ledger | Pulp alone exceeds 4% for most produce. |
| "Non-destructive Brix" with a refractometer | Refractometer is destructive (a drop of juice); NIR (AS7265x) is non-destructive but needs a calibration per fruit | Correct description. |
| HRC100 / X-Large prices mixed up (13,895 listed for X-Large) | X-Large commercial $4,995; HRC100 Pro $14,795 list, $13,895 sale | harvestright.com, Dec 2026. |
| Processed products "outsell raw produce 3–7×", "12–25 year shelf life" | Removed as claims; to be measured | No source. Retail shelf-life labels need testing. |
| No food safety section | Section 6 | Raw cold-pressed juice is a high-risk food. |
| No ESL cost | ESLs in the BOM, trial on 10–20 SKUs only | They are the largest hardware cost of a full store. |

---

## 2. Ordering

Every night after closing, for each SKU:

- **Forecast** = mean of the last 7 days' sales × weather factor. A day that sold out is logged 15% above its sales, because the real demand was higher than what could be sold (censored demand). The forecast is deliberately simple; the study asks whether ordering against any forecast beats a fixed habit.
- **Usable carryover** = stock whose freshness score tomorrow morning will still be ≥ 60.
- **Fresh order** = forecast × (1 + safety) − usable carryover. Safety 15% by default.
- **Buy ceiling** = target retail price × (1 − target margin) × (1 − expected shrink). If the market price is above the ceiling, the sheet flags it; for non-essential items the order is cut by half.
- **Glut buy**: if today's wholesale price is ≥ 30% below its 30-day average, the sheet adds a processing buy up to one day's machine capacity. A freeze dryer runs one batch per 24–40 h, so "one day's capacity" is one batch, not more.

Code: `software/freshloop/ordering.py`.

## 3. Markdown-only shelf pricing

| Window | Rule | Mango example, base $1.60/kg, cost $1.00/kg |
|---|---|---|
| Opening to 18:00 | Freshness ≥ 80: base price | $1.60 |
| Opening to 18:00 | Freshness 60–79: −10% | $1.45 |
| From 18:00 | Freshness 60–75: −20% at 75, rising to −35% at 60 | $1.15 at freshness 68 |
| Closing | Freshness tomorrow < 60: off the shelf, to processing | — |

Prices round to $0.05. No price is ever above the morning base. Optional floor (for example unit cost). Prices do not depend on who the shopper is.

**Freshness score (0–100).** In Phase 1 it is a staff grading on a printed 5-step photo scale per product, converted to 0–100. A camera model is only worth building once graded photos from the trial exist to train and test it. Until then, any "camera freshness score" would be unvalidated.

Code: `software/freshloop/pricing.py`. The browser lab runs a line-for-line JavaScript copy, and a website test checks both give the same numbers.

## 4. Loyalty without biometrics

- Opt-in QR card or phone number at the till. Shoppers can see and delete their record.
- Rewards are the V2 ideas without the camera: a free 250 ml juice from today's pressing for regulars, a "welcome back" offer after a gap, a discount on a pre-cut pack that fits the basket.
- Loyalty discounts apply at the till on top of the public shelf price. The shelf price is the same for everyone.
- No faces, no location. Store only a random ID, visit dates and basket totals.

## 5. Processing

| Line | What goes in | Notes |
|---|---|---|
| Cold-press juice | Sound soft fruit and roots: citrus, mango, strawberry, apple, carrot, beet | Yield 55–80% by mass. Same-day sale chilled, unless pasteurised or HPP-treated (section 6). |
| Freeze-drying | Sliced fruit, herbs | Harvest Right X-Large commercial: 7 trays, maker rates 11,000 lb fresh food/year, $4,995. HRC100 Pro: 65–100 lb a batch, 18,300 lb/year, 30 A circuit, $13,895–14,795. Batches take 24–40 h. Log kWh with a CT clamp. |
| Pre-cut packs | Firm vegetables with surface marks: zucchini, peppers, carrots, onions | Chamber vacuum sealer, chilled, short date. |
| Compost / BSF-Pulse | Peel, pulp, trim, anything unsound | Weighed into the ledger as COMPOST. |

Every input and output is weighed into the ledger, so the yield and net value per raw kg come from the store's own data, not from this document.

## 6. Food safety (required before any processed product is sold)

- **Only sound produce goes to processing.** Soft, bruised or ripe is fine; mould, rot, insect damage or off-smell goes to compost. "Freshness below 60" is a shelf rule, not a food-safety grade.
- **Juice.** Unpasteurised juice is a known risk for E. coli O157:H7 and Salmonella. US rules (21 CFR 120) require a HACCP plan with a 5-log pathogen reduction for packaged juice, or a warning label for untreated juice sold at retail. In Egypt the National Food Safety Authority licenses the premises. Options: same-day sale from a licensed counter, or pasteurisation/HPP for anything held longer.
- **Freeze-dried products.** Low water activity is safe once dry; check dryness by weight and store in sealed mylar with oxygen absorbers. Do not print a 12–25-year date; set a conservative best-before (for example 12 months) until tested.
- **Pre-cut produce.** Chilled at ≤ 5 °C, short date, sanitised knives and boards, separate area from raw intake.
- **Records.** Lot ID on every bottle and pouch, traceable in the ledger back to the wholesale lot and supplier.

## 7. The batch ledger

- Each wholesale crate gets a lot ID (for example `LOT-20261206-STR-01`) with supplier, kg and cost per kg, printed as a label.
- Every kg leaving the lot is weighed and booked to a channel: FRESH, MARKDOWN, JUICE, FREEZEDRY, PRECUT, COMPOST, WASTE. Revenue and extra cost (bottles, pouches, energy, labour) are booked with it.
- The ledger refuses more kg out than came in (with a 50 g tolerance).
- SQLite, append-only: update and delete are blocked by triggers. Each row carries the SHA-256 of the previous row, so an edited copy is detectable. Corrections are new rows.
- Nightly report: net per raw kg for each channel and SKU, and shrink % = (WASTE + COMPOST) / all weighed outflow.

Code: `software/freshloop/ledger.py`.

---

## 8. Phase 1 result: what the store model says

`software/freshloop/simulate.py` is a deterministic one-SKU, 28-day model. It compares a **baseline** store (orders 20% over mean demand, one price all day, discards stock under freshness 50) with FreshLoop. Every input is an **assumption**: demand 100 kg/day ± 30%, wholesale $1.00 ± 25%, base price $1.60, 12 freshness points lost a day, price elasticity 1.5, 2% of stock crushed each night, processing nets $0.80 per raw kg. Three in four shoppers take the freshest crate; one in four (bargain shoppers) takes the cheapest, oldest first at equal price. At each crate, shoppers who will not accept its freshness move on to the next.

Median of 50 seeds, with the 10th–90th percentile range (`python paper/analysis.py`; full tables in `paper/results/`):

| Arm | Waste, % of kg bought | Profit change vs baseline | Demand not met |
|---|---|---|---|
| Baseline | 13.1 (9.6–15.5) | — | 0.0% |
| Ordering only | 0.4 (0.3–0.7) | +41% (26 to 53) | 2.0% |
| Markdown only | 5.9 (3.3–8.2) | +10% (7 to 11) | 0.0% |
| Diversion only | 2.2 (1.6–2.7) | +27% (17 to 36) | 0.0% |
| All three | 0.4 (0.3–0.4) | +38% (24 to 51) | 2.1% |

What the model suggests, and what it cannot show:

1. **Most of the gain comes from ordering less.** How much FreshLoop helps depends mainly on how much the store over-buys today: with a 5% over-buy the profit gain is +4%; with 35% it is +115%. So the first thing to measure in a real store is its current over-buy.
2. **Markdowns alone more than halve waste in this model** (13.1% → 5.9%) and add about 10% profit, without turning shoppers away. Their effect depends on the share of bargain shoppers, which no one has measured for a neighbourhood store in Egypt.
3. **Once ordering is tight, there is little left to divert**, so the assumed value of processing barely changes the result. Processing matters as a waste outlet for a store that keeps over-buying, or for glut buys. Whether the machines pay back is a question for the trial ledger.
4. **The cost of ordering tighter is unmet demand**, about 2% of shoppers at the default swing and 7.7% when demand swings ±50%.
5. FreshLoop's 0.4% waste is too good to be true. The model assumes perfect weighing, every crate of a lot ages equally, and staff follow every rule. Real waste will be higher.
6. An earlier version of this model let every shopper take the freshest crate first and counted a shopper who refused a soft crate as served. That made markdowns look useless. Both were corrected before these results were produced; the change is in the repository history.

---

## 9. Phase 2: store trial (protocol summary; full draft in `STUDY_PROTOCOL.md`)

- **Design:** one partner store, 12 weeks, alternating 2-week blocks: A (current practice, ledger only) and B (FreshLoop ordering + markdowns + diversion), A-B-A-B-A-B. The ledger runs in both conditions so waste is measured the same way.
- **SKUs:** 10–20 high-turnover, high-waste items (for example tomato, cucumber, banana, mango, strawberry, leafy greens, herbs).
- **Primary outcome:** shrink % by weight per SKU-week.
- **Secondary:** gross profit per kg bought, sell-through, stockout days, markdown depth, kg diverted and net per kg of each processing line, shopper complaints.
- **Analysis:** mixed model of shrink by condition with SKU and block as random effects; a planned comparison of the first and last B block to check for drift. Pre-registered on OSF before the first block.
- **Ethics:** no personal data beyond opt-in loyalty IDs; store owner consent; staff briefed; no biometrics.

## 10. Hardware

See `BOM.csv`. Phase 1 bench node about $175–265 (planning estimates). Phase 2 adds a platform scale, 10–20 ESLs and a base station (quotes needed), label printer and UPS. Processing machines are optional and only for stores that want them.

## 11. Where it sits in Oasis Agritech

- Same edge stack as the other products (Raspberry Pi, HX711 load cells, SHT31 climate sensors, offline append-only records).
- Residue to **BSF-Pulse** larvae bins and **FrassPulse** compost, with the lot ID carried through, so the full chain from market crate to soil amendment is traceable.
- **SolarDry** is a low-cost alternative to freeze-drying for tomatoes, dates and herbs.

## 12. Limits

- Nothing has been run in a store. All results in section 8 are model output on assumed inputs.
- Freshness is a staff grading until a camera model is trained and tested on trial photos.
- Elasticity, decay rates and processing values differ by product, city and season.
- One store, 12 weeks, cannot show effects across seasons or store types.
- The system advises; the buyer and the shop owner decide.

## References to add before submission

Through the `oasis-paper` workflow: markdown pricing and food waste in grocery retail; censored demand in perishable inventory; juice HACCP (21 CFR 120); Egypt Law 151/2020 on personal data; freeze-drying quality and water activity; cold-press juice yields.
