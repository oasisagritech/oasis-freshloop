"""Charts (matplotlib SVG), RESULTS.md and a self-contained results page."""
import html
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.ticker  # noqa: E402,F401
from matplotlib.dates import DateFormatter, YearLocator, MonthLocator  # noqa: E402
from datetime import date  # noqa: E402

# Dark chart style to sit on the oasisagritech.org page (bg #15122e).
# Series colours: the validated reference palette, dark-surface steps, fixed order.
S1, S2, S3, S4, S5 = "#338ced", "#e76624", "#00a888", "#d28e05", "#e24d8b"
INK, INK2, GRID = "#eee6d6", "#b9b0c9", "#3a3560"
plt.rcParams.update({
    "figure.facecolor": "none", "axes.facecolor": "none", "savefig.facecolor": "none",
    "axes.edgecolor": GRID, "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
    "text.color": INK, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6,
    "axes.spines.top": False, "axes.spines.right": False, "font.size": 10,
    "lines.linewidth": 2, "legend.frameon": False, "svg.fonttype": "none",
    "font.family": "sans-serif",
})
ITEM_COL = {"tomato": S1, "cucumber": S2, "onion": S3, "eggplant": S4, "green_beans": S5}
ITEM_LABEL = {"tomato": "Tomato", "cucumber": "Cucumber", "onion": "Onion",
              "eggplant": "Eggplant", "green_beans": "Green beans"}


def d(m):
    return date(int(m[:4]), int(m[5:7]), 15)


def _axes(w=9, h=3.6):
    fig, ax = plt.subplots(figsize=(w, h))
    ax.xaxis.set_major_locator(YearLocator())
    ax.xaxis.set_minor_locator(MonthLocator((4, 7, 10)))
    ax.xaxis.set_major_formatter(DateFormatter("%Y"))
    return fig, ax


def _float_line(ax, label=True):
    x = date(2024, 3, 6)
    ax.axvline(x, color=INK2, lw=1, ls=":")
    if label:
        ax.annotate("EGP float, 6 Mar 2024", (x, 0), xycoords=("data", "axes fraction"),
                    xytext=(4, 4), textcoords="offset points", va="bottom", fontsize=8,
                    color=INK2)


def _end_labels(ax, ends, frac=0.055):
    """Direct labels at line ends, nudged apart so they never collide."""
    lo, hi = ax.get_ylim()
    gap = (hi - lo) * frac
    ends = sorted(ends, key=lambda e: e[1])
    ys = [e[1] for e in ends]
    for i in range(1, len(ys)):
        ys[i] = max(ys[i], ys[i - 1] + gap)
    for (x, _, lab), y in zip(ends, ys):
        ax.annotate(lab, (x, y), xytext=(5, 0), textcoords="offset points", va="center",
                    fontsize=8.5, color=INK, annotation_clip=False)


def _save(fig, out, name):
    fig.tight_layout()
    p = os.path.join(out, "charts", name)
    fig.savefig(p, format="svg")
    if os.environ.get("VSTORE_PNG"):
        fig.savefig(os.path.join(os.environ["VSTORE_PNG"], name.replace(".svg", ".png")),
                    dpi=80, facecolor="#15122e")
    plt.close(fig)
    return p


def chart_prices(bt, out):
    fig, ax = _axes(9, 4)
    rows = bt["prices"]
    ends = []
    for n, col in ITEM_COL.items():
        xs = [d(r["month"]) for r in rows if r[n]]
        ys = [r[n] for r in rows if r[n]]
        imp = [r[n + "_imputed"] for r in rows if r[n]]
        # observed segments solid, imputed dashed
        for i in range(1, len(xs)):
            dashed = imp[i] or imp[i - 1]
            ax.plot(xs[i - 1:i + 1], ys[i - 1:i + 1], color=col, lw=1.4 if dashed else 2,
                    ls=(0, (3, 2)) if dashed else "-", alpha=0.7 if dashed else 1)
        ends.append((xs[-1], ys[-1], ITEM_LABEL[n]))
    _float_line(ax)
    _end_labels(ax, ends)
    ax.set_ylabel("EGP per kg (retail, Cairo average)")
    ax.set_xlim(date(2022, 11, 1), date(2027, 3, 1))
    ax.plot([], [], color=INK2, lw=2, label="WFP monthly price")
    ax.plot([], [], color=INK2, lw=1.4, ls=(0, (3, 2)), label="gap filled from food CPI")
    ax.legend(loc="upper left", fontsize=8.5)
    return _save(fig, out, "prices.svg")


def chart_fx(bt, out):
    fig, ax = _axes(9, 2.4)
    rows = [r for r in bt["prices"] if r["fx"]]
    ax.plot([d(r["month"]) for r in rows], [r["fx"] for r in rows], color=S1)
    _float_line(ax, label=False)
    ax.set_ylabel("EGP per USD")
    return _save(fig, out, "fx.svg")


def chart_profit(bt, out):
    fig, ax = _axes(9, 3.4)
    b = bt["rules_band"]
    xs = [d(r["month"]) for r in b]
    ax.bar(xs, [r["p50"] for r in b], width=22, color=S1, label="median of seeds")
    ax.errorbar(xs, [r["p50"] for r in b], yerr=[[r["p50"] - r["p5"] for r in b],
                                                 [r["p95"] - r["p50"] for r in b]],
                fmt="none", ecolor=INK2, elinewidth=0.8, capsize=0, label="5-95% of seeds")
    ax.axhline(0, color=INK2, lw=0.8)
    _float_line(ax)
    ax.set_ylabel("Monthly profit, nominal EGP")
    ax.legend(loc="upper left", fontsize=8.5)
    return _save(fig, out, "profit_monthly.svg")


def chart_cumulative(bt, out):
    fig, ax = _axes(9, 3.4)
    for key, col, lab in (("rules_band", S1, "FreshLoop rules"), ("fixed_band", S2, "Fixed daily order")):
        b = bt[key]
        xs = [d(r["month"]) for r in b]
        ax.fill_between(xs, [r["cum_p5"] for r in b], [r["cum_p95"] for r in b], color=col,
                        alpha=0.18, lw=0)
        ax.plot(xs, [r["cum_p50"] for r in b], color=col)
        ax.annotate(lab, (xs[-1], b[-1]["cum_p50"]), xytext=(5, 0), textcoords="offset points",
                    va="center", fontsize=8.5, color=INK)
    ax.axhline(0, color=INK2, lw=0.8)
    _float_line(ax)
    ax.set_xlim(None, date(2027, 4, 1))
    ax.set_ylabel("Cumulative profit, nominal EGP")
    return _save(fig, out, "profit_cumulative.svg")


def chart_costs(bt, out):
    fig, ax = _axes(9, 3.4)
    ms = bt["median_run_months"]
    xs = [d(m["month"]) for m in ms]
    parts = [("Goods bought", lambda m: m["cogs_bought"], S1),
             ("Wages", lambda m: m["cost_wages"], S2),
             ("Rent", lambda m: m["cost_rent"], S3),
             ("Transport", lambda m: m["transport"], S4),
             ("Power, water, tax, other", lambda m: m["cost_electricity"] + m["cost_water"]
              + m["cost_other"] + m["tax"], S5)]
    bottom = [0] * len(ms)
    for lab, f, col in parts:
        v = [f(m) for m in ms]
        ax.bar(xs, v, bottom=bottom, width=22, color=col, label=lab, edgecolor="#15122e", lw=0.6)
        bottom = [a + b for a, b in zip(bottom, v)]
    ax.plot(xs, [m["revenue"] for m in ms], color=INK, lw=1.6, label="Revenue")
    _float_line(ax)
    ax.set_ylabel("EGP per month (median seed)")
    ax.legend(loc="upper left", fontsize=8, ncol=3)
    return _save(fig, out, "costs.svg")


def chart_tornado(bt, out):
    s = bt["sensitivity"]
    base = bt["sensitivity_base_real"]
    fig, ax = plt.subplots(figsize=(9, 0.42 * len(s) + 1))
    for i, r in enumerate(reversed(s)):
        lo, hi = r["low"] - base, r["high"] - base
        ax.barh(i, lo, color=S2, height=0.6)
        ax.barh(i, hi, color=S1, height=0.6)
        ax.annotate(r["low_label"], (lo, i), xytext=(-4 if lo < 0 else 4, 0),
                    textcoords="offset points", ha="right" if lo < 0 else "left",
                    va="center", fontsize=8, color=INK2)
        ax.annotate(r["high_label"], (hi, i), xytext=(4 if hi > 0 else -4, 0),
                    textcoords="offset points", ha="left" if hi > 0 else "right",
                    va="center", fontsize=8, color=INK2)
    ax.set_yticks(range(len(s)))
    ax.set_yticklabels([r["input"] for r in reversed(s)], fontsize=8.5)
    ax.axvline(0, color=INK, lw=1)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel(f"Change in 3-year real profit vs base ({base:,.0f} EGP), EGP at Oct 2026 prices")
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color=S2, label="low setting"), Patch(color=S1, label="high setting")],
              loc="lower right", fontsize=8)
    lo_all = min(min(r["low"], r["high"]) - base for r in s)
    hi_all = max(max(r["low"], r["high"]) - base for r in s)
    pad = 0.18 * (hi_all - lo_all)
    ax.set_xlim(lo_all - pad, hi_all + pad)
    ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v / 1000:+,.0f}k"))
    return _save(fig, out, "sensitivity.svg")


def chart_heldout(fc, out):
    fig, ax = _axes(9, 3.6)
    act = [a for a in fc["actual"] if a["price"]]
    ax.plot([d(a["month"]) for a in act], [a["price"] for a in act], color=INK, lw=2,
            label="Actual (WFP)")
    best = fc["best"]
    for m, col in ((best, S1), ("seasonal_naive", S2)):
        p = fc["heldout"][m]
        xs = [d(r["month"]) for r in p]
        if m == best and "lo80" in p[0]:
            ax.fill_between(xs, [r["lo80"] for r in p], [r["hi80"] for r in p], color=col,
                            alpha=0.2, lw=0, label=f"{best}: 80% interval")
        ax.plot(xs, [r["point"] for r in p], color=col, ls="--",
                label=m.replace("_", " ") + " forecast")
    ax.axvline(d(fc["split"]), color=INK2, lw=1, ls=":")
    ax.annotate("forecast made\nwith data to " + fc["split"], (d(fc["split"]), 1),
                xycoords=("data", "axes fraction"), xytext=(-4, -4), textcoords="offset points",
                ha="right", va="top", fontsize=8, color=INK2)
    ax.set_ylabel("Tomato, EGP per kg")
    ax.legend(loc="upper left", fontsize=8)
    return _save(fig, out, "forecast_heldout.svg")


def chart_forward(fc, out):
    fig, ax = _axes(9, 3.6)
    act = [a for a in fc["actual"] if a["price"]][-36:]
    ax.plot([d(a["month"]) for a in act], [a["price"] for a in act], color=INK, lw=2,
            label="Actual (WFP)")
    p = fc["forward"][fc["best"]]
    xs = [d(r["month"]) for r in p]
    if "lo95" in p[0]:
        ax.fill_between(xs, [r["lo95"] for r in p], [r["hi95"] for r in p], color=S1,
                        alpha=0.12, lw=0, label="95% interval")
        ax.fill_between(xs, [r["lo80"] for r in p], [r["hi80"] for r in p], color=S1,
                        alpha=0.25, lw=0, label="80% interval")
    ax.plot(xs, [r["point"] for r in p], color=S1, ls="--", label=fc["best"] + " point forecast")
    ax.set_ylabel("Tomato, EGP per kg")
    ax.legend(loc="upper left", fontsize=8)
    return _save(fig, out, "forecast_forward.svg")


def chart_horizon(fc, out):
    fig, ax = plt.subplots(figsize=(9, 3.2))
    show = [("seasonal_naive", S2), ("naive", S4), (fc["best"], S1)]
    seen = set()
    for m, col in show:
        if m in seen:
            continue
        seen.add(m)
        rows = sorted([r for r in fc["scores"] if r["model"] == m], key=lambda r: r["h"])
        ax.plot([r["h"] for r in rows], [r["dev_mape"] for r in rows], color=col, marker="o",
                ms=6, label=m.replace("_", " ") + " (development)")
        ax.plot([r["h"] for r in rows], [r.get("held_mape") for r in rows], color=col,
                marker="o", ms=6, ls=":", mfc="none", label=m.replace("_", " ") + " (held-out)")
    ax.set_xticks([1, 3, 6, 12])
    ax.set_xlabel("Months ahead")
    ax.set_ylabel("Mean absolute % error")
    ax.set_ylim(0, None)
    ax.legend(fontsize=8, ncol=2)
    return _save(fig, out, "forecast_error.svg")


# ---------------------------------------------------------------- text

def egp(x):
    return f"{x:,.0f}"


def build(summary, out):
    bt, fc = summary["backtest"], summary["forecast"]
    charts = [chart_prices(bt, out), chart_fx(bt, out), chart_profit(bt, out),
              chart_cumulative(bt, out), chart_costs(bt, out), chart_tornado(bt, out),
              chart_heldout(fc, out), chart_forward(fc, out), chart_horizon(fc, out)]
    facts = key_facts(bt, fc)
    with open(os.path.join(out, "RESULTS.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write(results_md(bt, fc, facts))
    body = page_body(bt, fc, facts, chart_dir="charts")
    with open(os.path.join(out, "index.html"), "w", encoding="utf-8", newline="\n") as f:
        f.write(STANDALONE.replace("{{BODY}}", body))
    return charts


def key_facts(bt, fc):
    r, x = bt["rules"], bt["fixed"]
    sc = {(s["model"], s["h"]): s for s in fc["scores"]}
    b = fc["best"]
    return {
        "profit_real": r["profit_real"], "profit_nom": r["profit"], "profit_usd": r["profit_usd"],
        "fixed_profit_real": x["profit_real"], "shrink": r["shrink_pct"]["p50"],
        "fixed_shrink": x["shrink_pct"]["p50"], "fill": r["fill_pct"]["p50"],
        "gm": r["gross_margin_pct"]["p50"], "revenue": r["revenue"]["p50"],
        "imputed": r["imputed_revenue_pct"]["p50"], "breakeven": bt["breakeven_kg_day"],
        "best": b, "mape_dev": {h: sc[(b, h)]["dev_mape"] for h in (1, 3, 6, 12)},
        "mape_held": {h: sc[(b, h)].get("held_mape") for h in (1, 3, 6, 12)},
        "snaive_dev": {h: sc[("seasonal_naive", h)]["dev_mape"] for h in (1, 3, 6, 12)},
        "snaive_held": {h: sc[("seasonal_naive", h)].get("held_mape") for h in (1, 3, 6, 12)},
        "cov_dev": {h: sc[(b, h)]["dev_coverage"] for h in (1, 3, 6, 12)},
        "cov_held": {h: sc[(b, h)].get("held_coverage") for h in (1, 3, 6, 12)},
        "rel_dev": {h: sc[(b, h)]["dev_relmae_vs_snaive"] for h in (1, 3, 6, 12)},
    }


def _f(v, nd=0):
    return "n/a" if v is None else f"{v:.{nd}f}"


def results_md(bt, fc, k):
    sc_rows = "\n".join(
        f"| {s['model']} | {s['h']} | {_f(s['dev_mape'], 1)} | {_f(s['dev_relmae_vs_snaive'], 2)} | "
        f"{_f(s['dev_coverage'])} | {_f(s.get('held_mape'), 1)} | {_f(s.get('held_relmae_vs_snaive'), 2)} | "
        f"{_f(s.get('held_coverage'))} |" for s in fc["scores"])
    sens = "\n".join(f"| {s['input']} | {s['low_label']} | {egp(s['low'])} | {s['high_label']} | "
                     f"{egp(s['high'])} |" for s in bt["sensitivity"])
    pr = k["profit_real"]
    return f"""# FreshLoop virtual store: results

Generated by `python virtual-store/run_all.py`. Model output on real Egyptian
prices and stated assumptions; not a measurement of a real shop and not a
forecast of what a real shop will earn.

## Backtest, {bt['window'][0]} to {bt['window'][1]} (36 months, day by day, {bt['seeds']} demand seeds)

| | FreshLoop rules | Fixed daily order |
|---|---|---|
| 3-year profit, real EGP (Oct 2026 prices), median | {egp(pr['p50'])} | {egp(k['fixed_profit_real']['p50'])} |
| 5% to 95% of seeds | {egp(pr['p5'])} to {egp(pr['p95'])} | {egp(k['fixed_profit_real']['p5'])} to {egp(k['fixed_profit_real']['p95'])} |
| 3-year profit, nominal EGP, median | {egp(k['profit_nom']['p50'])} | {egp(bt['fixed']['profit']['p50'])} |
| 3-year profit, USD (month by month at WFP's rate), median | {egp(k['profit_usd']['p50'])} | {egp(bt['fixed']['profit_usd']['p50'])} |
| Shrink, % of kg bought | {k['shrink']:.1f} | {k['fixed_shrink']:.1f} |
| Demand served, % of kg | {k['fill']:.1f} | {bt['fixed']['fill_pct']['p50']:.1f} |
| Gross margin, % of revenue | {k['gm']:.1f} | {bt['fixed']['gross_margin_pct']['p50']:.1f} |

The owner's own labour is not costed: the profit line is what is left to pay the
owner. Break-even volume (median real profit at or above zero): about
{k['breakeven']} kg of vegetables a day. Revenue resting on gap-filled prices:
{k['imputed']:.0f}%.

Wholesale is {bt['ratio']['used']:.3f} x Cairo retail (median of
{len(bt['ratio']['matched'])} dated Obour quotes matched to WFP retail, range
{bt['ratio']['min']:.2f} to {bt['ratio']['max']:.2f}), plus a
{bt['local_premium']*100:.0f}% local-yard premium; Sadat retail is taken as
{bt['retail_factor']*100:.0f}% of the Cairo average. CPI after
{bt['cpi_extrapolated_from']} is extrapolated.

Stage-1 approval demo: a bolder proposer (30% safety stock) behind a reviewer
capping orders at 25% above last week's sales was accepted unchanged on
{bt['gate']['agreement_rate']*100:.0f}% of days; shrink
{bt['gate']['proposer_alone_shrink_pct']:.1f}% alone vs {bt['gate']['shrink_pct']:.1f}% reviewed;
real profit {egp(bt['gate']['proposer_alone_profit_real'])} alone vs {egp(bt['gate']['profit_real'])} reviewed (seed 0).

### Sensitivity (3-year real profit, EGP, one input changed at a time)

Base: {egp(bt['sensitivity_base_real'])}

| Input | Low | Profit | High | Profit |
|---|---|---|---|---|
{sens}

### Safety-stock sweep (FreshLoop rules)

| Safety stock | 3-year real profit | Shrink % | Demand served % |
|---|---|---|---|
""" + "\n".join(f"| {w['safety']*100:.0f}% | {egp(w['profit_real'])} | {w['shrink_pct']:.1f} | {w['fill_pct']:.1f} |" for w in bt["safety_sweep"]) + f"""

## Forecasting: tomato retail price, monthly

Series: {fc['series']}, {fc['first_month']} to {fc['last_month']} ({fc['n_months']} months).
Rolling origin, {fc['n_origins']} origins; development targets up to {fc['split']},
held-out targets after it. Best on development: **{k['best']}**.
MAPE = mean absolute % error. Rel. MAE = error relative to seasonal naive
(below 1 beats the baseline). Coverage = share of actuals inside the 80%
interval (should be about 80).

| Model | Months ahead | Dev MAPE | Dev rel. MAE | Dev 80% cover | Held-out MAPE | Held-out rel. MAE | Held-out 80% cover |
|---|---|---|---|---|---|---|---|
{sc_rows}

## Charts

![Prices](charts/prices.svg)
![FX](charts/fx.svg)
![Monthly profit](charts/profit_monthly.svg)
![Cumulative profit](charts/profit_cumulative.svg)
![Costs](charts/costs.svg)
![Sensitivity](charts/sensitivity.svg)
![Held-out forecast](charts/forecast_heldout.svg)
![Forward forecast](charts/forecast_forward.svg)
![Error by horizon](charts/forecast_error.svg)
"""


def _svg(chart_dir, name, alt):
    return (f'<figure><img src="{chart_dir}/{name}" alt="{html.escape(alt)}" '
            f'loading="lazy" width="900"><figcaption>{html.escape(alt)}</figcaption></figure>')


def page_body(bt, fc, k, chart_dir):
    pr = k["profit_real"]
    md, mh, sd, sh = k["mape_dev"], k["mape_held"], k["snaive_dev"], k["snaive_held"]
    cd, ch = k["cov_dev"], k["cov_held"]
    sens_rows = "".join(
        f"<tr><td>{html.escape(s['input'])}</td><td>{s['low_label']}</td><td>{egp(s['low'])}</td>"
        f"<td>{s['high_label']}</td><td>{egp(s['high'])}</td></tr>" for s in bt["sensitivity"])
    pnl_rows = "".join(
        f"<tr><td>{m['month']}</td><td>{egp(m['revenue'])}</td><td>{egp(m['cogs_bought'])}</td>"
        f"<td>{egp(m['opex'])}</td><td>{egp(m['profit'])}</td><td>{m['kg_waste'] / max(m['kg_bought'], 1) * 100:.1f}</td></tr>"
        for m in bt["median_run_months"])
    price_rows = "".join(
        f"<tr><td>{r['month']}</td>" + "".join(
            f"<td>{'' if not r[n] else ('<i>' if r[n + '_imputed'] else '') + f'{r[n]:.1f}' + ('</i>' if r[n + '_imputed'] else '')}</td>"
            for n in ITEM_COL) + f"<td>{_f(r['fx'], 1)}</td></tr>" for r in bt["prices"])
    sc_rows = "".join(
        f"<tr><td>{s['model'].replace('_', ' ')}</td><td>{s['h']}</td><td>{_f(s['dev_mape'], 1)}</td>"
        f"<td>{_f(s['dev_relmae_vs_snaive'], 2)}</td><td>{_f(s['dev_coverage'])}</td>"
        f"<td>{_f(s.get('held_mape'), 1)}</td><td>{_f(s.get('held_relmae_vs_snaive'), 2)}</td>"
        f"<td>{_f(s.get('held_coverage'))}</td></tr>" for s in fc["scores"])
    fwd = fc["forward"][fc["best"]]
    fwd_rows = "".join(
        f"<tr><td>{r['month']}</td><td>{r['point']:.1f}</td><td>{_f(r.get('lo80'), 1)} to {_f(r.get('hi80'), 1)}</td>"
        f"<td>{_f(r.get('lo95'), 1)} to {_f(r.get('hi95'), 1)}</td></tr>" for r in fwd)
    best = fc["best"].replace("_", " ")
    sweep_rows = "".join(f"<tr><td>{w['safety'] * 100:.0f}%</td><td>{egp(w['profit_real'])}</td>"
                         f"<td>{w['shrink_pct']:.1f}</td><td>{w['fill_pct']:.1f}</td></tr>"
                         for w in bt["safety_sweep"])
    best_sf = 100 * max(bt["safety_sweep"], key=lambda w: w["profit_real"])["safety"]
    top_sf = 100 * bt["safety_sweep"][-1]["safety"]
    sf_phrase = (f"rises across the whole range tested (0 to {top_sf:.0f}%)" if best_sf == top_sf
                 else f"peaks at about {best_sf:.0f}% safety stock")
    m = pr["p50"] / 36
    verdict = ("loses money in every likely run" if pr["p95"] < 0 else
               "roughly breaks even" if abs(m) < 1500 else
               ("makes a small profit" if m > 0 else "loses money"))
    short = {"Shop volume": "shop volume", "Obour wholesale / retail ratio": "the Obour wholesale-to-retail gap",
             "Transport": "daily transport cost", "Paid staff at minimum wage": "the number of paid staff",
             "Sadat retail vs Cairo average": "how Sadat retail compares with Cairo",
             "Local yard premium over Obour": "the local yard's premium over Obour",
             "Rent": "rent", "Arrival cull": "spoilage on arrival"}
    top3 = ", ".join(short.get(s["input"].split(" (")[0], s["input"].split(" (")[0].lower())
                     for s in bt["sensitivity"][:3])
    month_txt = (f"a loss of about {egp(-m)} EGP a month" if m < 0 else f"about {egp(m)} EGP a month")
    return f"""
<section class="vs-hero">
<p class="stage">Simulation on real prices · not a real shop</p>
<h1>FreshLoop virtual store, Sadat City</h1>
<p class="lede">A small vegetable shop, run day by day from November 2023 to October 2026 on Egypt's published retail prices, official electricity tariffs and minimum wages. Its order and price rules can be swapped for an AI agent later.</p>
<p class="muted">Prices and costs are real and cited. Shop volume, spoilage and shopper behaviour are stated assumptions, because no Sadat shop's sales data exist. Read every number below as model output, not as a measurement or a promise.</p>
</section>

<section class="vs-kpis">
<div class="kpi"><small>3-year profit, real EGP (Oct 2026 prices)</small><b>{egp(pr['p50'])}</b><i>5 to 95% of runs: {egp(pr['p5'])} to {egp(pr['p95'])}</i></div>
<div class="kpi"><small>Same, fixed-order shop</small><b>{egp(k['fixed_profit_real']['p50'])}</b><i>no forecasting, no markdowns</i></div>
<div class="kpi"><small>Shrink, % of kg bought</small><b>{k['shrink']:.1f}%</b><i>fixed-order shop: {k['fixed_shrink']:.1f}%</i></div>
<div class="kpi"><small>Break-even volume</small><b>~{k['breakeven']} kg/day</b><i>base case assumes 160</i></div>
<div class="kpi"><small>Tomato price forecast, 3 months ahead</small><b>{_f(mh[3])}% error</b><i>held-out mean abs. error, {best}</i></div>
<div class="kpi"><small>80% intervals: share of actuals inside</small><b>{_f(cd[3])}%</b><i>development, 3 months ahead</i></div>
</section>

<section>
<h2>What the backtest says</h2>
<p>At 160 kg of vegetables a day, the simulated shop {verdict} over three years once two paid staff, rent, power, transport and turnover tax are paid ({month_txt} on average, in October 2026 pounds). The owner's own time is not paid out of this. Break-even is about {k['breakeven']} kg a day. What moves the answer most is {top3}, not the choice of order rules. Even so, the FreshLoop rules beat a shop that buys the same amount every day by {egp(pr['p50'] - k['fixed_profit_real']['p50'])} EGP in real terms, through less waste ({k['shrink']:.1f}% against {k['fixed_shrink']:.1f}% of kg bought) and fewer sell-outs ({k['fill']:.0f}% against {bt['fixed']['fill_pct']['p50']:.0f}% of demand served).</p>
<p>The March 2024 float took the pound from about 31 to about 48 per dollar. Shelf and wholesale prices moved together, so the margin in pounds held. Fixed costs then stepped up: the minimum wage rose from 3,500 to 6,000 EGP in May 2024 and to 7,000 in March 2025, and commercial electricity tariffs rose in August 2024 and April 2026. The profit chart shows those steps.</p>
{_svg(chart_dir, 'profit_monthly.svg', 'Monthly profit of the simulated shop, nominal EGP, median and 5-95% range across demand seeds')}
{_svg(chart_dir, 'profit_cumulative.svg', 'Cumulative profit: FreshLoop rules against a fixed daily order, median and 5-95% band')}
{_svg(chart_dir, 'costs.svg', 'Where the money goes each month (median run): goods, wages, rent, transport, other; line shows revenue')}
<details><summary>Monthly P&amp;L table (median run, nominal EGP)</summary>
<table><thead><tr><th>Month</th><th>Revenue</th><th>Goods bought</th><th>Running costs</th><th>Profit</th><th>Shrink %</th></tr></thead><tbody>{pnl_rows}</tbody></table></details>
</section>

<section>
<h2>Prices it runs on</h2>
<p>Monthly retail prices from the World Food Programme's market monitor (Cairo average), {bt['window'][0]} to {bt['window'][1]}. Wholesale is taken as {bt['ratio']['used']:.2f} times retail: that is the median of {len(bt['ratio']['matched'])} dated Obour market quotes matched to WFP retail on the same dates (range {bt['ratio']['min']:.2f} to {bt['ratio']['max']:.2f}). A {bt['local_premium'] * 100:.0f}% premium is added because a Sadat shop buys at a local yard, not at Obour. Dashed lines are months WFP did not report: onion, eggplant and green beans before 2025, cucumber after March 2026, tomato in April 2026. These are filled from the food CPI and each item's seasonal pattern, and {k['imputed']:.0f}% of simulated revenue rests on filled months.</p>
{_svg(chart_dir, 'prices.svg', 'Retail vegetable prices, EGP per kg, WFP Cairo average; dashed = gap filled from food CPI')}
{_svg(chart_dir, 'fx.svg', 'Exchange rate implied by WFP (EGP per USD)')}
<details><summary>Price table (EGP/kg; italics = filled gap)</summary>
<table><thead><tr><th>Month</th><th>Tomato</th><th>Cucumber</th><th>Onion</th><th>Eggplant</th><th>Green beans</th><th>EGP/USD</th></tr></thead><tbody>{price_rows}</tbody></table></details>
</section>

<section>
<h2>Which assumptions matter</h2>
<p>Each bar changes one input and reruns the 3-year backtest. Shop volume and the wholesale-to-retail gap move the result most. Both are things a first real week of trading would measure.</p>
{_svg(chart_dir, 'sensitivity.svg', 'Sensitivity of 3-year real profit to one input at a time')}
<details><summary>Sensitivity table (3-year real profit, EGP)</summary>
<table><thead><tr><th>Input</th><th>Low</th><th>Profit</th><th>High</th><th>Profit</th></tr></thead><tbody>{sens_rows}</tbody></table></details>
<h3>Safety stock: the rules' own lever</h3>
<p>The base rules order the 7-day average plus 10%. (This table uses fewer random runs than the figure at the top, so its 10% row differs slightly.) In this model that is too lean: buying more costs a little extra waste but serves more shoppers. Profit {sf_phrase}. The model probably understates how fast extra stock loses quality in a hot shop with no cold room, so treat this as a direction to test, not a setting to copy. It follows from the model's assumed demand noise and shelf lives. A real shop would tune it on its own sales.</p>
<table><thead><tr><th>Safety stock</th><th>3-year real profit, EGP</th><th>Shrink %</th><th>Demand served %</th></tr></thead><tbody>{sweep_rows}</tbody></table>
</section>

<section>
<h2>Can prices be forecast?</h2>
<p>Partly, and not well. We forecast the monthly tomato price, the longest series ({fc['first_month']} to {fc['last_month']}). Each model was scored at {fc['n_origins']} rolling forecast dates and saw only past data each time. Models were compared on months up to {fc['split']}; the last twelve months were held out for the final check. The baseline is the price in the same month last year (seasonal naive).</p>
<ul>
<li><b>Best model on the development months: {best}.</b> Its mean absolute error was {_f(md[1])}% at 1 month ahead, {_f(md[3])}% at 3 months and {_f(md[12])}% at 12 months. The baseline scored {_f(sd[1])}%, {_f(sd[3])}% and {_f(sd[12])}%.</li>
<li><b>On the held-out year</b> the errors were {_f(mh[1])}%, {_f(mh[3])}% and {_f(mh[12])}%, against {_f(sh[1])}%, {_f(sh[3])}% and {_f(sh[12])}% for the baseline. At 12 months ahead no model clearly beats last year's price.</li>
<li><b>Intervals are too narrow.</b> The 80% intervals caught the actual price only {_f(min(v for v in cd.values() if v is not None))}% to {_f(max(v for v in cd.values() if v is not None))}% of the time in development, depending on the horizon, and {_f(min(v for v in ch.values() if v is not None))}% to {_f(max(v for v in ch.values() if v is not None))}% in the held-out year. Treat the bands below as a lower bound on uncertainty.</li>
<li>Tomato prices jump with heat waves, disease and supply shocks: for example from 8 to 26 EGP/kg between June and September 2024. No model here saw those coming. A forecast is useful for planning a range, not for betting on a price.</li>
</ul>
{_svg(chart_dir, 'forecast_heldout.svg', 'Held-out test: forecasts made with data to ' + fc['split'] + ' against what happened')}
{_svg(chart_dir, 'forecast_error.svg', 'Mean absolute percentage error by months ahead, development and held-out')}
{_svg(chart_dir, 'forecast_forward.svg', 'Tomato price forecast for the next 12 months with 80% and 95% intervals (intervals have under-covered in tests)')}
<details><summary>Forward forecast table (tomato, EGP/kg)</summary>
<table><thead><tr><th>Month</th><th>Point</th><th>80% interval</th><th>95% interval</th></tr></thead><tbody>{fwd_rows}</tbody></table></details>
<details><summary>All scores</summary>
<table><thead><tr><th>Model</th><th>Months ahead</th><th>Dev MAPE %</th><th>Dev rel. MAE</th><th>Dev 80% cover %</th><th>Held-out MAPE %</th><th>Held-out rel. MAE</th><th>Held-out 80% cover %</th></tr></thead><tbody>{sc_rows}</tbody></table>
<p class="note">Rel. MAE is the error divided by the seasonal-naive baseline's error; below 1 beats the baseline. Held-out has 12 months or fewer per horizon, so its figures are noisy.</p></details>
</section>

<section>
<h2>From rules to an AI-run shop</h2>
<ol class="vs-stages">
<li><b>Shadow.</b> The AI proposes each morning's order and price list. The shopkeeper decides as usual. We log both and score them on waste, stock-outs and margin.</li>
<li><b>Suggest and approve.</b> The AI's list is the default, and the shopkeeper approves or edits every line. In the backtest, a stand-in reviewer capped a bolder proposer (30% safety stock) at 25% above last week's sales, in one run of the model. It accepted the proposal unchanged on {bt['gate']['agreement_rate'] * 100:.0f}% of days. Shrink barely moved ({bt['gate']['proposer_alone_shrink_pct']:.1f}% to {bt['gate']['shrink_pct']:.1f}%), but 3-year real profit fell from {egp(bt['gate']['proposer_alone_profit_real'])} to {egp(bt['gate']['profit_real'])} EGP: the cap cost more in lost sales than it saved in waste. This is why each stage is judged on measured results, and why the human's edits are scored too.</li>
<li><b>Approve by exception.</b> Lines inside agreed limits go through automatically, for example an order within 30% of last week's sales and a price at or below the morning ceiling. Anything outside them waits for a human.</li>
<li><b>Run with audit.</b> Only after the measured record holds for a full season, and can be withdrawn at any time. Prices still only go down during the day and never depend on who the shopper is.</li>
</ol>
<p>In the code, the simulator calls <code>policy.decide(observation)</code> each morning. The observation holds only what a shopkeeper could know that morning. The rules, a forecasting model or an AI agent all use the same interface, and <code>ApprovalGate</code> puts a human (or a stand-in rule) between proposal and action.</p>
</section>

<section>
<h2>Data gaps</h2>
<ul>
<li>No official daily Obour or Ministry of Agriculture wholesale series could be fetched (the Obour site did not resolve). Wholesale comes from {len(bt['ratio']['matched'])} dated press quotes, 2023-2024 only.</li>
<li>WFP retail is a Cairo average, monthly. There is no Sadat City or Monufia retail series.</li>
<li>WFP did not report onion, eggplant and green beans before January 2025, or cucumber after March 2026. These months are filled.</li>
<li>No shop-for-rent listing in Sadat City was found (Dubizzle and Bayut had none; Aqarmap blocked access). Rent is an estimate from nearby towns.</li>
<li>The commercial water tariff's effective date is unconfirmed. The turnover-tax bands were not checked against the law text.</li>
<li>CPI after {bt['cpi_extrapolated_from']} is extrapolated. CAPMAS's average-retail-price bulletins (PDF, Arabic) were not parsed.</li>
<li>Retail-stage spoilage benchmarks are regional (FAO 2011) or secondary (6.7%, North Egypt). The shrink in the model is calibrated to them, not measured.</li>
<li>Shop volume, shopper behaviour and shelf life are assumptions. A real shop's first weeks of sales would replace most of them.</li>
</ul>
<p class="note">Code, data, sources and every assumption: <code>oasis-freshloop/virtual-store/</code>. Prices: WFP via HDX (CC BY-IGO). CPI: FAOSTAT (CC BY 4.0). Tariffs: EgyptERA. Wages: National Wages Council decisions as reported. Prices in EGP; USD figures use the rate implied by WFP's own conversions.</p>
</section>
"""


STANDALONE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>FreshLoop virtual store, Sadat City: results</title>
<style>
:root{--bg:#15122e;--surface:#211c45;--sand:#eee6d6;--dim:#b9b0c9;--line:rgba(238,230,214,.14);--water:#5fd4cf}
body{margin:0;background:var(--bg);color:var(--sand);font:16px/1.55 system-ui,sans-serif}
main{max-width:960px;margin:0 auto;padding:2rem 1.2rem 4rem}
h1{font-size:2rem;margin:.2rem 0 .6rem}h2{margin-top:2.6rem;border-top:1px solid var(--line);padding-top:1.2rem}
.stage,.muted,.note,figcaption{color:var(--dim)}.lede{font-size:1.15rem}
.vs-kpis{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:.8rem;margin:1.5rem 0}
.kpi{border:1px solid rgba(238,230,214,.28);border-radius:8px;padding:.8rem 1rem;background:var(--surface)}
.kpi small{display:block;color:var(--dim);font-size:.8rem}.kpi b{font-size:1.4rem}.kpi i{display:block;font-style:normal;font-size:.8rem;color:var(--water)}
figure{margin:1.2rem 0}figure img{width:100%;height:auto}figcaption{font-size:.85rem}
table{border-collapse:collapse;font-size:.85rem;font-variant-numeric:tabular-nums;margin:.6rem 0}
td,th{border-bottom:1px solid var(--line);padding:.25rem .6rem;text-align:right}td:first-child,th:first-child{text-align:left}
details{margin:.6rem 0}summary{cursor:pointer;color:var(--water)}a{color:var(--water)}
@media(max-width:720px){.vs-kpis{grid-template-columns:1fr 1fr}}
</style></head><body><main>{{BODY}}</main></body></html>
"""


SITE_CSS = """<style>
  .vs-hero { padding: clamp(2rem, 6vw, 4rem) 0 1rem; }
  .vs-kpis { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: .8rem; margin: 1rem 0 2rem; }
  .kpi { border: 1px solid var(--line-strong); border-radius: var(--radius-s); padding: .8rem 1rem; background: var(--surface); }
  .kpi small { display: block; color: var(--sand-dim); font-size: .8rem; }
  .kpi b { font-family: var(--display); font-size: var(--step-1); font-weight: 600; }
  .kpi i { display: block; font-style: normal; font-size: .8rem; color: var(--water); }
  main section { max-width: 62rem; }
  main figure { margin: 1.2rem 0; } main figure img { width: 100%; height: auto; }
  main figcaption, .note { font-size: .85rem; color: var(--sand-dim); }
  main table { border-collapse: collapse; font-size: .85rem; font-variant-numeric: tabular-nums; margin: .6rem 0; }
  main td, main th { border-bottom: 1px solid var(--line); padding: .25rem .6rem; text-align: right; }
  main td:first-child, main th:first-child { text-align: left; }
  main details { margin: .6rem 0; } main summary { cursor: pointer; color: var(--water); }
  .vs-stages li { margin-bottom: .5rem; }
  @media (max-width: 820px) { .vs-kpis { grid-template-columns: 1fr 1fr; } }
</style>"""


def build_site(summary, site_public):
    """Write products/freshloop/virtual-store/ into the site checkout (no deploy)."""
    import re
    import shutil
    src = os.path.join(site_public, "products", "freshloop", "index.html")
    with open(src, encoding="utf-8") as f:
        page = f.read()
    head, rest = page.split('<main id="main">', 1)
    foot = rest.split("</main>", 1)[1]
    title = "FreshLoop virtual store, Sadat City · Oasis Agritech"
    desc = ("A simulated vegetable shop in Sadat City, Egypt, run day by day on real "
            "Egyptian prices, tariffs and wages, with honestly scored price forecasts.")
    url = "https://oasisagritech.org/products/freshloop/virtual-store/"
    head = head.replace("FreshLoop · Oasis Agritech", title)
    head = re.sub(r'(<meta (?:name|property)="(?:description|og:description|twitter:description)" content=")[^"]*"',
                  lambda m: m.group(1) + desc + '"', head)
    head = head.replace("https://oasisagritech.org/products/freshloop/", url)
    head = re.sub(r"<style>.*?</style>", SITE_CSS, head, count=1, flags=re.S)
    head = re.sub(r'<script type="module">.*?</script>\s*', "", head, count=1, flags=re.S)
    head = head.replace('<script type="module" src="./lab.js"></script>\n', "")
    head = re.sub(r'"name":"FreshLoop · Oasis Agritech"', f'"name":"{title}"', head)
    head = re.sub(r'"description":"[^"]*"\}</script>', f'"description":"{desc}"}}</script>', head)
    head = head.replace('aria-current="page">FreshLoop</a>',
                        '>FreshLoop</a><a class="oa-here" href="/products/freshloop/virtual-store/" aria-current="page">Virtual store</a>')
    body = page_body(summary["backtest"], summary["forecast"], key_facts(summary["backtest"], summary["forecast"]),
                     chart_dir="charts")
    body = body.replace("<code>oasis-freshloop/virtual-store/</code>",
                        '<a href="https://github.com/oasisagritech/oasis-freshloop/tree/main/virtual-store">oasis-freshloop/virtual-store</a>')
    body += '\n<p><a href="/products/freshloop/">Back to FreshLoop</a></p>\n'
    out = os.path.join(site_public, "products", "freshloop", "virtual-store")
    os.makedirs(os.path.join(out, "charts"), exist_ok=True)
    with open(os.path.join(out, "index.html"), "w", encoding="utf-8", newline="\n") as f:
        f.write(head + '<main id="main">\n' + body + "\n</main>" + foot)
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    for name in os.listdir(os.path.join(here, "results", "charts")):
        shutil.copy(os.path.join(here, "results", "charts", name), os.path.join(out, "charts", name))
    return out
