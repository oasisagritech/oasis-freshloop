# FreshLoop virtual store (Sadat City)

A simulated neighbourhood vegetable shop in Sadat City, Monufia, Egypt. It runs
day by day from November 2023 to October 2026 on real Egyptian market data:
WFP retail prices, FAOSTAT consumer price indices, EgyptERA electricity
tariffs, National Wages Council minimum wages and dated Obour wholesale
quotes. Its order and price rules sit behind one interface, so a forecasting
model or an AI agent can replace them later.

**Status: model output on real prices and stated assumptions.** No real shop
has been run. Shop volume, spoilage and shopper behaviour are assumptions;
every one is listed with its range in [`vstore/sim.py`](vstore/sim.py)
(`ASSUMPTIONS`) and [`data/costs.json`](data/costs.json), and the main ones
are varied in the sensitivity runs. Revenue and profit figures are scenarios,
not predictions.

Results: [`results/RESULTS.md`](results/RESULTS.md) · page:
[`results/index.html`](results/index.html) · feasibility of each question:
[`docs/FEASIBILITY.md`](docs/FEASIBILITY.md) · sources:
[`data/SOURCES.md`](data/SOURCES.md) · data gaps:
[`docs/DATA_GAPS.md`](docs/DATA_GAPS.md) · path to an AI-run store:
[`docs/AI_STAGES.md`](docs/AI_STAGES.md)

## Run it

Python 3.10+ with numpy and matplotlib (`pip install -r virtual-store/requirements.txt`).

    python virtual-store/run_all.py            # backtest, sensitivities, forecasts, charts (~1 min)
    python virtual-store/run_all.py --quick    # fewer seeds
    python -m pytest -q virtual-store/tests
    python virtual-store/tools/fetch_data.py   # refresh the WFP and FAOSTAT snapshots (network)
    python virtual-store/build_site_page.py    # write the page into a local oasisagritech-site checkout

## What is in it

| Path | What it does |
|---|---|
| `data/raw/` | Snapshots: WFP Egypt food prices (HDX, CC BY-IGO), FAOSTAT CPI for Egypt (CC BY 4.0) |
| `data/obour_quotes.csv` | Dated Obour wholesale quotes, with the press source of each |
| `data/costs.json` | Running costs: every figure with source, date and status (official / press / listing / estimate) |
| `vstore/data.py` | Loaders, daily interpolation, implied EGP/USD rate, wholesale-to-retail ratio |
| `vstore/costs.py` | Electricity bill by EgyptERA bracket, minimum wage by date, rent, water, transport, turnover tax |
| `vstore/policy.py` | `Policy.decide(observation) -> Decision` interface; FreshLoop rules; fixed-order comparison shop; `ApprovalGate` for human approval |
| `vstore/sim.py` | Day-by-day shop: buying, arrival culls, FIFO sales with FreshLoop markdowns, overnight loss, discards, P&L |
| `vstore/forecast.py` | Naive, seasonal naive, inflation-adjusted seasonal naive, Holt-Winters, ridge regression, ensemble; rolling-origin scoring; empirical intervals |
| `vstore/report.py` | Charts, RESULTS.md, results page, site page |

The markdown rule is the published FreshLoop one (`software/freshloop/pricing.py`):
the morning price is a ceiling, crates only get cheaper as they age, and
nothing depends on who the shopper is.

## How inflation and the 2024 devaluation are handled

All money is simulated in nominal Egyptian pounds, day by day, at the prices of
that day. Results are then shown three ways: nominal EGP; real EGP, with each
month's profit restated at October 2026 prices using the CPI general index; and
USD, with each month converted at the EGP/USD rate implied by WFP's own
conversions (about 30.9 before March 2024, about 48 after the 6 March 2024
float). Costs that we estimated are indexed with the CPI. Official costs
(tariffs, minimum wage) step on their effective dates.

## Licence

Code MIT, documents CC BY 4.0, as for the rest of this repository. The WFP price
data are CC BY-IGO (World Food Programme, via the Humanitarian Data Exchange).
The FAOSTAT data are CC BY 4.0 (FAO).
