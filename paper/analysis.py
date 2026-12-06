"""Phase 1 results for the FreshLoop methods paper. Every number in the manuscript's results
section comes from this script, run on the store model in software/freshloop/simulate.py.

These are SIMULATION results on assumed inputs, and the text this script writes says so.
No store data exists yet; Phase 2 results will come from a separate script on ledger exports.

    python paper/analysis.py            # write paper/results/*.csv and results.md
    python paper/analysis.py --fill     # also replace {{RESULTS}} in paper/manuscript.md
"""
import argparse
import csv
import os
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "software"))
from freshloop.simulate import DEFAULTS, run  # noqa: E402

SEEDS = list(range(1, 51))
ARMS = {
    "baseline": dict(ordering=False, markdown=False, diversion=False),
    "ordering": dict(ordering=True, markdown=False, diversion=False),
    "markdown": dict(ordering=False, markdown=True, diversion=False),
    "diversion": dict(ordering=False, markdown=False, diversion=True),
    "all": dict(ordering=True, markdown=True, diversion=True),
}
SWEEPS = [
    ("baseline_overbuy", (1.05, 1.20, 1.35)),
    ("decay_per_day", (8, 12, 18)),
    ("demand_swing", (0.15, 0.30, 0.50)),
    ("elasticity", (0.5, 1.5, 2.5)),
    ("processing_net_per_kg", (0.0, 0.8, 2.0)),
    ("handling_loss", (0.0, 0.02, 0.05)),
    ("bargain_share", (0.0, 0.25, 0.5)),
]
MARKER = "{{RESULTS}}"


def q(values):
    """Median and 10th-90th percentile range."""
    v = sorted(values)
    def pct(p):
        k = (len(v) - 1) * p
        lo, hi = int(k), min(int(k) + 1, len(v) - 1)
        return v[lo] + (v[hi] - v[lo]) * (k - lo)
    return statistics.median(v), pct(0.10), pct(0.90)


def unmet_pct(r):
    served = r["fresh_kg"] + r["markdown_kg"]
    return 100 * r["unmet_kg"] / (served + r["unmet_kg"]) if served + r["unmet_kg"] else 0.0


def arm_table(**kw):
    rows = []
    base = {s: run(seed=s, **kw, **ARMS["baseline"]) for s in SEEDS}
    for name, flags in ARMS.items():
        res = {s: run(seed=s, **kw, **flags) for s in SEEDS}
        lift = [100 * (res[s]["profit"] - base[s]["profit"]) / base[s]["profit"] for s in SEEDS]
        rows.append({
            "arm": name,
            "shrink_pct": q([res[s]["shrink_pct"] for s in SEEDS]),
            "profit_change_pct": q(lift),
            "unmet_pct": q([unmet_pct(res[s]) for s in SEEDS]),
            "bought_kg": q([res[s]["bought_kg"] for s in SEEDS]),
        })
    return rows


def fmt(t, d=1):
    m, lo, hi = t
    return f"{m:.{d}f} ({lo:.{d}f} to {hi:.{d}f})"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--fill", action="store_true")
    a = ap.parse_args(argv)
    out = HERE / "results"
    out.mkdir(exist_ok=True)

    arms = arm_table()
    with open(out / "arms.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["arm", "shrink_median", "shrink_p10", "shrink_p90", "profit_change_median",
                    "profit_change_p10", "profit_change_p90", "unmet_median", "unmet_p10", "unmet_p90"])
        for r in arms:
            w.writerow([r["arm"], *[round(x, 3) for x in r["shrink_pct"]],
                        *[round(x, 3) for x in r["profit_change_pct"]], *[round(x, 3) for x in r["unmet_pct"]]])

    sweep_rows = []
    for key, values in SWEEPS:
        for v in values:
            rows = {r["arm"]: r for r in arm_table(**{key: v})}
            sweep_rows.append((key, v, rows["baseline"]["shrink_pct"], rows["all"]["shrink_pct"],
                               rows["all"]["profit_change_pct"], rows["all"]["unmet_pct"]))
    with open(out / "sweep.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["input", "value", "baseline_shrink_median", "freshloop_shrink_median",
                    "profit_change_median", "unmet_median"])
        for key, v, b, fl, lift, un in sweep_rows:
            w.writerow([key, v, round(b[0], 3), round(fl[0], 3), round(lift[0], 3), round(un[0], 3)])

    names = {"baseline": "Baseline", "ordering": "Ordering only", "markdown": "Markdown only",
             "diversion": "Diversion only", "all": "All three"}
    md = [f"*Simulation results on assumed inputs (Table 1), {len(SEEDS)} seeds of {DEFAULTS['days']} days each. "
          "Median, with the 10th to 90th percentile range in brackets. These are not store measurements.*", "",
          "**Table 2.** Waste, profit and unmet demand by lever.", "",
          "| Arm | Waste, % of kg bought | Profit change vs baseline, % | Demand not met, % |",
          "|---|---|---|---|"]
    for r in arms:
        lift = "—" if r["arm"] == "baseline" else fmt(r["profit_change_pct"], 0)
        md.append(f"| {names[r['arm']]} | {fmt(r['shrink_pct'])} | {lift} | {fmt(r['unmet_pct'])} |")
    md += ["", "**Table 3.** Sensitivity of the full system (all three levers) to one input at a time; "
           "other inputs at their defaults. Medians.", "",
           "| Input | Value | Baseline waste % | FreshLoop waste % | Profit change % | Demand not met % |",
           "|---|---|---|---|---|---|"]
    for key, v, b, fl, lift, un in sweep_rows:
        md.append(f"| `{key}` | {v} | {b[0]:.1f} | {fl[0]:.1f} | {lift[0]:+.0f} | {un[0]:.1f} |")
    text = "\n".join(md) + "\n"
    (out / "results.md").write_text(text, encoding="utf-8")
    print(text)

    if a.fill:
        ms = HERE / "manuscript.md"
        body = ms.read_text(encoding="utf-8")
        if body.count(MARKER) != 1:
            sys.exit(f"manuscript.md must contain {MARKER} exactly once")
        ms.write_text(body.replace(MARKER, text.rstrip("\n")), encoding="utf-8")
        print("filled", ms)


if __name__ == "__main__":
    main()
