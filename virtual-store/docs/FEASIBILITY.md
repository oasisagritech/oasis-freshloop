# What was and wasn't feasible

Checked 2026-12-15. For each question in the brief: what could be done with
data that can actually be fetched, and what could not.

## 1. Costs from official sources

| Cost | Feasible? | What we used |
|---|---|---|
| Electricity | **Yes, fully.** | The four EgyptERA commercial schedules that cover the window, read on egyptera.org. The whole month is billed at the bracket the total falls in. A 450 kWh shop paid 140 pt/kWh in 2023, 150 in early 2024, 220 from August 2024 and 264 from April 2026. |
| Minimum wage | **Yes**, from press reports of the National Wages Council decisions. We did not read the decrees themselves. | 3,500 → 6,000 (May 2024) → 7,000 (Mar 2025). Two paid staff. Many small private shops pay below this in practice; we cost the legal minimum. |
| Shop rent | **Partly.** No Sadat City shop-for-rent listing was online on the day (Aqarmap blocked automated access). | An estimate from nearby towns' listings, tested from 5,000 to 15,000 EGP/month. |
| Water | **Partly.** A commercial rate exists but its effective date could not be confirmed. | Estimate. The bill is under EGP 110/month and does not change results. |
| CAPMAS | **Not directly.** CAPMAS bulletins are Arabic PDFs or behind a portal that we did not parse. | The CAPMAS-based CPI via FAOSTAT, which redistributes the national index. |
| Transport, sundries | **No official source**, as expected. | Stated estimates with ranges. Transport turns out to be one of the larger costs. |

## 2. Vegetable prices

| Need | Feasible? | What we used |
|---|---|---|
| Daily Obour wholesale bulletins | **No.** The Obour market site did not resolve, and we found no machine-readable Ministry of Agriculture daily series. | 17 dated Obour quotes from Egyptian press reports (2023-2024). Five can be matched to WFP retail on the same dates, giving wholesale ≈ 0.445 × retail (range 0.42 to 0.56). |
| Retail prices, 3 years | **Yes, for tomatoes; partly for others.** WFP's Egypt monitor (Cairo average, monthly) has tomatoes and cucumbers for the whole window except a few months. Onion, eggplant and green beans start in January 2025. | WFP via HDX. Missing months are filled from the food CPI and each item's seasonal pattern, drawn dashed and counted (23% of simulated revenue rests on filled months). |
| CAPMAS average retail prices | **Not parsed** (PDF bulletins). | Not used. They would be the obvious next source to replace the filled months. |
| FAO GIEWS FPMA | Not checked this session (its Egypt series are, as far as we know, staples such as wheat flour and rice). | Not used. |

## 3. Backtest

**Feasible, with model assumptions doing real work.** The prices and costs are
real. What a Sadat shop would sell is not observed anywhere, so volume (160
kg/day), how shoppers respond to price, shelf life and arrival culls are
stated assumptions. The day-by-day loop is daily, but the prices under it are
monthly points joined smoothly, so the simulation cannot show the day-to-day
price swings a real shop sees. Inflation and the March 2024 float are handled
explicitly: costs step on their official dates, estimated costs move with CPI,
and results are reported in nominal EGP, real EGP and USD.

Main findings (model output): at 160 kg/day the shop runs at a small loss over
three years once two paid staff are costed. Break-even is about 170 kg/day.
Results turn mostly on volume, transport cost and the wholesale-to-retail gap.
The FreshLoop rules beat a fixed daily order by about 30,000 real EGP over three
years, through less waste and fewer sell-outs. The rules' 10% safety stock is
too lean in this model; more safety stock raised profit throughout the range
tested.

## 4. Forecasting

**Feasible for one series and honest about its limits.** Only tomatoes have a
long enough history (192 months) for rolling-origin testing; the other
vegetables have 22 to 63 months, too few to score a 12-month forecast. We
compared six methods at 129 forecast dates, using only past data at each.

- The best on the development period, an ensemble of Holt-Winters, ridge
  regression and an inflation-adjusted seasonal naive, had a mean absolute error
  of about 26% at 1 month, 32% at 3 months and 31% at 12 months. The
  seasonal-naive baseline scored 35 to 36%.
- On the held-out final year it scored 27%, 30% and 44%, against 43% for the
  baseline. At 12 months ahead it does not clearly beat last year's price.
- The 80% intervals caught the actual price 66 to 75% of the time in
  development and 45 to 64% in the held-out year. They are too narrow.
- Monthly tomato prices jump with heat waves and supply shocks: they tripled
  between June and September 2024. Nothing in the data foresaw those jumps.
- Gradient-boosting and neural models were not tried. With about 190 monthly
  points, they would be unlikely to beat these models, and the needed packages
  were not installed.

A forecast here is useful for planning a range. It is not good enough to set
prices automatically or to speculate.

## 5. Path to an AI-run store

**Feasible in software now; the evidence has to come from a real shop.** See
[AI_STAGES.md](AI_STAGES.md). The simulator already takes any object with
`decide(observation)`, and `ApprovalGate` logs proposal against decision. The
backtest's own lesson: a cautious stand-in reviewer cut a bolder proposer's
profit by a third and barely changed waste. So the human's edits need scoring
too, not only the AI's proposals.
