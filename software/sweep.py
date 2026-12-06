"""Sensitivity sweep for the Phase 1 write-up: how much of the modelled gain survives
when the assumptions move? Prints a Markdown table. Model output, not measurement.

    python software/sweep.py > docs/sweep.md
"""
import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from freshloop.simulate import compare, run  # noqa: E402

SEEDS = range(1, 21)


def summarise(**kw):
    rows = [compare(seed=s, **kw) for s in SEEDS]
    def med(arm, key):
        return statistics.median(r[arm][key] for r in rows)
    def lift():
        return statistics.median(100 * (r["freshloop"]["profit"] - r["baseline"]["profit"]) / r["baseline"]["profit"]
                                 for r in rows)
    return (med("baseline", "shrink_pct"), med("freshloop", "shrink_pct"), lift(),
            statistics.median(100 * r["freshloop"]["unmet_kg"] / (r["freshloop"]["unmet_kg"] + r["freshloop"]["fresh_kg"] + r["freshloop"]["markdown_kg"]) for r in rows))


def arms():
    out = []
    for name, kw in [("ordering only", dict(ordering=True, markdown=False, diversion=False)),
                     ("markdown only", dict(ordering=False, markdown=True, diversion=False)),
                     ("diversion only", dict(ordering=False, markdown=False, diversion=True)),
                     ("all three", dict(ordering=True, markdown=True, diversion=True))]:
        base = [run(seed=s, ordering=False, markdown=False, diversion=False) for s in SEEDS]
        arm = [run(seed=s, **kw) for s in SEEDS]
        out.append((name, statistics.median(a["shrink_pct"] for a in arm),
                    statistics.median(100 * (a["profit"] - b["profit"]) / b["profit"] for a, b in zip(arm, base))))
    return out


def main():
    print("Median over 20 seeds, 28 days each. Inputs are assumptions (see simulate.DEFAULTS).\n")
    print("| Varied input | Value | Baseline shrink % | FreshLoop shrink % | Profit change % | Unmet demand % |")
    print("|---|---|---|---|---|---|")
    for key, values in [("decay_per_day", (8, 12, 18)), ("elasticity", (0.5, 1.5, 2.5)),
                        ("demand_swing", (0.15, 0.30, 0.50)), ("baseline_overbuy", (1.05, 1.20, 1.35)),
                        ("processing_net_per_kg", (0.0, 0.80, 2.00)), ("bargain_share", (0.0, 0.25, 0.5))]:
        for v in values:
            b, f, lift, unmet = summarise(**{key: v})
            print(f"| {key} | {v} | {b:.1f} | {f:.1f} | {lift:+.0f} | {unmet:.1f} |")
    print("\nOne lever at a time (defaults otherwise):\n")
    print("| Arm | Shrink % | Profit change vs baseline % |")
    print("|---|---|---|")
    for name, s, lift in arms():
        print(f"| {name} | {s:.1f} | {lift:+.0f} |")


if __name__ == "__main__":
    main()
