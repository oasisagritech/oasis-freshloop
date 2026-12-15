"""Run the FreshLoop virtual store end to end and write results/.

    python virtual-store/run_all.py            # full run (about a minute)
    python virtual-store/run_all.py --quick    # fewer seeds, for checks

Outputs: results/summary.json, results/monthly_pnl.csv, results/forecast_scores.csv,
results/charts/*.svg, results/RESULTS.md and results/index.html (self-contained page).
"""
import csv
import json
import math
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from vstore.data import ITEMS, extend_index, load_cpi, load_wfp, mkey, mstr  # noqa: E402
from vstore.forecast import (MODELS, forecast_with_intervals, rolling_eval,  # noqa: E402
                             score)
from vstore.policy import ApprovalGate, FreshLoopRules, LimitReviewer  # noqa: E402
from vstore.sim import ASSUMPTIONS, Market, fixed_shop_for, run, summarise  # noqa: E402
from vstore import report  # noqa: E402

OUT = os.path.join(HERE, "results")
QUICK = "--quick" in sys.argv
SEEDS = 8 if QUICK else 30
SENS_SEEDS = 4 if QUICK else 12


def pct(xs, q):
    xs = sorted(xs)
    i = (len(xs) - 1) * q
    lo, hi = int(math.floor(i)), int(math.ceil(i))
    return xs[lo] + (xs[hi] - xs[lo]) * (i - lo)


def monte_carlo(make_policy, market, seeds, **kw):
    runs = [run(make_policy(), market, seed=s, **kw) for s in range(seeds)]
    sums = [summarise(r, market) for r in runs]
    return runs, sums


def backtest():
    market = Market()
    rules_runs, rules_sums = monte_carlo(FreshLoopRules, market, SEEDS)
    fixed_runs, fixed_sums = monte_carlo(fixed_shop_for, market, SEEDS)

    def band(runs, key="profit", real=False):
        n = len(runs[0]["months"])
        base_cpi = market.cpi[runs[0]["months"][-1]["month"]]
        rows = []
        cum = [0.0] * len(runs)
        for i in range(n):
            vals = []
            for j, r in enumerate(runs):
                m = r["months"][i]
                v = m[key] * (base_cpi / m["cpi"] if real else 1)
                cum[j] += v
                vals.append(v)
            rows.append({"month": mstr(runs[0]["months"][i]["month"]),
                         "p50": statistics.median(vals), "p5": pct(vals, 0.05),
                         "p95": pct(vals, 0.95), "cum_p50": statistics.median(cum),
                         "cum_p5": pct(cum, 0.05), "cum_p95": pct(cum, 0.95)})
        return rows

    def totals(sums):
        keys = ["revenue", "cogs", "opex", "profit", "profit_real", "profit_usd",
                "shrink_pct", "fill_pct", "gross_margin_pct", "imputed_revenue_pct"]
        return {k: {"p50": statistics.median(s[k] for s in sums),
                    "p5": pct([s[k] for s in sums], 0.05),
                    "p95": pct([s[k] for s in sums], 0.95)} for k in keys}

    # Median-seed monthly P&L table (seed whose total profit is the median).
    order = sorted(range(SEEDS), key=lambda j: rules_sums[j]["profit"])
    mid = rules_runs[order[SEEDS // 2]]

    # Sensitivities: change one input, re-run SENS_SEEDS seeds, median real profit.
    base_real = statistics.median(s["profit_real"] for s in rules_sums[:SENS_SEEDS])

    def sens_run(label, lo_kw, hi_kw, lo_txt, hi_txt):
        res = []
        for kw in (lo_kw, hi_kw):
            mk = Market(**kw.get("market", {})) if kw.get("market") else market
            sums = [summarise(run(FreshLoopRules(**kw.get("policy", {})), mk, seed=s,
                                  a=kw.get("a"), cost_overrides=kw.get("cost")), mk)
                    for s in range(SENS_SEEDS)]
            res.append(statistics.median(x["profit_real"] for x in sums))
        return {"input": label, "low_label": lo_txt, "high_label": hi_txt,
                "low": res[0], "high": res[1]}

    cull = ASSUMPTIONS["arrival_cull"]
    sens = [
        sens_run("Shop volume (kg/day, all vegetables)", {"a": {"base_kg_day": 110}},
                 {"a": {"base_kg_day": 220}}, "110", "220"),
        sens_run("Obour wholesale / retail ratio", {"market": {"ratio": 0.42}},
                 {"market": {"ratio": 0.56}}, "0.42", "0.56"),
        sens_run("Local yard premium over Obour", {"market": {"local_premium": 0.0}},
                 {"market": {"local_premium": 0.25}}, "0%", "25%"),
        sens_run("Sadat retail vs Cairo average", {"market": {"retail_factor": 0.85}},
                 {"market": {"retail_factor": 1.0}}, "85%", "100%"),
        sens_run("Rent (EGP/month, Dec 2026)", {"cost": {"rent_2026_12": 5000}},
                 {"cost": {"rent_2026_12": 15000}}, "5,000", "15,000"),
        sens_run("Paid staff at minimum wage", {"cost": {"staff": 1}},
                 {"cost": {"staff": 3}}, "1", "3"),
        sens_run("Arrival cull (spoilage)", {"a": {"arrival_cull": {k: v / 2 for k, v in cull.items()}}},
                 {"a": {"arrival_cull": {k: v * 2 for k, v in cull.items()}}}, "half", "double"),
        sens_run("Shelf price vs town price (switching elasticity 1.5)",
                 {"policy": {"price_vs_market": 0.95}},
                 {"policy": {"price_vs_market": 1.05}}, "-5%", "+5%"),
        sens_run("Electricity use (kWh/month)", {"cost": {"kwh_month": 250}},
                 {"cost": {"kwh_month": 900}}, "250", "900"),
        sens_run("Transport (EGP/day, mid-2024)", {"cost": {"transport_2024_06": 200}},
                 {"cost": {"transport_2024_06": 600}}, "200", "600"),
    ]
    sens.sort(key=lambda s: -abs(s["high"] - s["low"]))

    # Break-even volume: smallest base_kg_day (step 10) with median real profit >= 0.
    breakeven = None
    for kg in range(100, 400, 10):
        v = statistics.median(summarise(run(FreshLoopRules(), market, seed=s,
                                            a={"base_kg_day": kg}), market)["profit_real"]
                              for s in range(SENS_SEEDS))
        if v >= 0:
            breakeven = kg
            break

    # Safety-stock sweep: the one lever the rules control most directly.
    sweep = []
    for sf in (0.0, 0.10, 0.20, 0.30, 0.40, 0.60):
        ss = [summarise(run(FreshLoopRules(safety=sf), market, seed=s), market)
              for s in range(SENS_SEEDS)]
        sweep.append({"safety": sf,
                      "profit_real": statistics.median(x["profit_real"] for x in ss),
                      "shrink_pct": statistics.median(x["shrink_pct"] for x in ss),
                      "fill_pct": statistics.median(x["fill_pct"] for x in ss)})

    # Stage-1 demo: a bolder proposer (safety 30%) behind a limit reviewer.
    gate = ApprovalGate(FreshLoopRules(safety=0.30), LimitReviewer(max_jump=0.25))
    gsum = summarise(run(gate, market, seed=0), market)
    psum = summarise(run(FreshLoopRules(safety=0.30), market, seed=0), market)

    prices = []
    for k in range(mkey(2022, 11), mkey(2026, 11)):
        row = {"month": mstr(k), "fx": market.fx.get(k), "cpi": market.cpi.get(k),
               "cpi_extrapolated": k >= market.cpi_extrapolated_from}
        for n in ITEMS:
            row[n] = market.monthly[n].get(k)
            row[n + "_imputed"] = (k in market.imputed[n]) or (
                k not in {kk for kk in market.wfp.get(ITEMS[n], {})})
        prices.append(row)

    return {
        "window": [mstr(mkey(2023, 11)), mstr(mkey(2026, 10))],
        "seeds": SEEDS,
        "ratio": {"used": market.ratio, "min": market.ratio_range[0],
                  "max": market.ratio_range[1], "matched": market.matched},
        "local_premium": market.local_premium, "retail_factor": market.retail_factor,
        "cpi_extrapolated_from": mstr(market.cpi_extrapolated_from),
        "imputed_months": {n: sorted(mstr(k) for k in v) for n, v in market.imputed.items()},
        "rules": totals(rules_sums), "fixed": totals(fixed_sums),
        "rules_band": band(rules_runs), "fixed_band": band(fixed_runs),
        "rules_band_real": band(rules_runs, real=True),
        "median_run_months": [{**{k: v for k, v in m.items()}, "month": mstr(m["month"])}
                              for m in mid["months"]],
        "sensitivity": sens, "sensitivity_base_real": base_real,
        "breakeven_kg_day": breakeven, "safety_sweep": sweep,
        "gate": {"agreement_rate": gate.agreement_rate(), "profit_real": gsum["profit_real"],
                 "shrink_pct": gsum["shrink_pct"],
                 "proposer_alone_profit_real": psum["profit_real"],
                 "proposer_alone_shrink_pct": psum["shrink_pct"]},
        "prices": prices, "assumptions": ASSUMPTIONS,
    }


def forecasting():
    wfp = load_wfp()
    cpi_food, _ = extend_index(load_cpi(item="Consumer Prices, Food Indices (2015 = 100)"),
                               mkey(2028, 1))
    series = {k: v[0] for k, v in wfp["Tomatoes"].items()}
    last = max(series)
    split = mkey(2025, 10)          # development targets <= split; held-out after
    rows = rolling_eval(series, cpi_food, mkey(2016, 1), last - 1)
    dev = [r for r in rows if r["target"] <= split]
    held = [r for r in rows if r["target"] > split]
    sdev = score(dev, history=rows)
    shel = score(held, history=rows)
    hs = (1, 3, 6, 12)
    ranking = sorted(MODELS, key=lambda m: sum(sdev[(m, h)]["relmae_vs_snaive"] for h in hs))
    best = [m for m in ranking if m != "seasonal_naive"][0]
    heldout_path = {m: forecast_with_intervals(series, cpi_food, split, last - split, rows, m)
                    for m in (best, "seasonal_naive")}
    actual = [{"month": mstr(k), "price": series.get(k)} for k in range(mkey(2023, 1), last + 1)]
    forward = {m: forecast_with_intervals(series, cpi_food, last, 12, rows, m)
               for m in (best, "seasonal_naive")}
    table = []
    for m in MODELS:
        for h in hs:
            table.append({"model": m, "h": h,
                          **{f"dev_{k}": v for k, v in sdev[(m, h)].items()},
                          **{f"held_{k}": v for k, v in shel.get((m, h), {}).items()}})
    return {"series": "WFP retail tomatoes, Cairo (national average), EGP/kg",
            "first_month": mstr(min(series)), "last_month": mstr(last),
            "n_months": len(series), "split": mstr(split), "best": best,
            "ranking_dev": ranking, "scores": table, "heldout": heldout_path,
            "actual": actual, "forward": forward,
            "n_origins": len({r["origin"] for r in rows})}


def main():
    os.makedirs(os.path.join(OUT, "charts"), exist_ok=True)
    bt = backtest()
    fc = forecasting()
    summary = {"backtest": bt, "forecast": fc}
    with open(os.path.join(OUT, "summary.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(summary, f, indent=1, default=str)
    with open(os.path.join(OUT, "monthly_pnl.csv"), "w", newline="", encoding="utf-8") as f:
        cols = ["month", "revenue", "cogs_bought", "gross_margin", "cost_rent", "cost_wages",
                "cost_electricity", "cost_water", "cost_other", "transport", "tax", "opex",
                "profit", "kg_bought", "kg_sold", "kg_waste", "kg_demand", "cpi", "fx"]
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        for m in bt["median_run_months"]:
            w.writerow({k: (round(v, 2) if isinstance(v, float) else v) for k, v in m.items()})
    with open(os.path.join(OUT, "forecast_scores.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(fc["scores"][0].keys()))
        w.writeheader()
        for r in fc["scores"]:
            w.writerow({k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items()})
    report.build(summary, OUT)
    r = bt["rules"]
    print(f"Rules shop, {bt['window'][0]}..{bt['window'][1]}, {SEEDS} seeds: "
          f"real profit median {r['profit_real']['p50']:,.0f} EGP "
          f"(5-95%: {r['profit_real']['p5']:,.0f} .. {r['profit_real']['p95']:,.0f}); "
          f"shrink {r['shrink_pct']['p50']:.1f}%; break-even ~{bt['breakeven_kg_day']} kg/day")
    print(f"Forecast best on development: {fc['best']}; results in {OUT}")


if __name__ == "__main__":
    main()
