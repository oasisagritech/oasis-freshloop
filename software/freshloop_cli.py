"""Command line: run the store model, or print one order-sheet line.

    python software/freshloop_cli.py simulate --seed 7 --days 28
    python software/freshloop_cli.py simulate --decay 18 --json
    python software/freshloop_cli.py order MANGO --history 96 104 99 --carry 20 \
        --wholesale 1.10 --retail 1.60 --margin 0.35 --shrink 0.10
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from freshloop.simulate import compare  # noqa: E402
from freshloop.ordering import order_line, forecast_kg  # noqa: E402

KEYS = ("bought_kg", "fresh_kg", "markdown_kg", "diverted_kg", "waste_kg", "unmet_kg",
        "shrink_pct", "revenue", "cost", "processing_net", "profit", "profit_per_kg_bought")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("simulate", help="baseline vs FreshLoop on the same assumptions")
    s.add_argument("--seed", type=int, default=7)
    s.add_argument("--days", type=int, default=28)
    s.add_argument("--decay", type=float, default=12.0, help="freshness points lost per day")
    s.add_argument("--demand", type=float, default=100.0, help="mean kg/day")
    s.add_argument("--capacity", type=float, default=30.0, help="processing kg/day")
    s.add_argument("--json", action="store_true")
    o = sub.add_parser("order", help="one line of tomorrow's order sheet")
    o.add_argument("sku")
    o.add_argument("--history", type=float, nargs="+", required=True, help="recent daily sales, kg")
    o.add_argument("--carry", type=float, default=0.0, help="usable carryover, kg")
    o.add_argument("--weather", type=float, default=1.0)
    o.add_argument("--wholesale", type=float)
    o.add_argument("--avg30", type=float)
    o.add_argument("--retail", type=float)
    o.add_argument("--margin", type=float, default=0.35)
    o.add_argument("--shrink", type=float, default=0.10)
    o.add_argument("--capacity", type=float, default=0.0)
    o.add_argument("--nonessential", action="store_true")
    a = ap.parse_args(argv)

    if a.cmd == "simulate":
        c = compare(seed=a.seed, days=a.days, decay_per_day=a.decay, demand_kg=a.demand,
                    processing_capacity_kg=a.capacity)
        if a.json:
            print(json.dumps({k: {x: v[x] for x in KEYS} for k, v in c.items()}, indent=1))
        else:
            print(f"{'':22}{'baseline':>12}{'FreshLoop':>12}")
            for k in KEYS:
                print(f"{k:22}{c['baseline'][k]:>12.2f}{c['freshloop'][k]:>12.2f}")
            print("\nModel output under assumed inputs, not a measurement.")
    else:
        fc = forecast_kg(a.history, a.weather)
        print(json.dumps(order_line(a.sku, fc, a.carry, wholesale_price=a.wholesale,
                                    retail_target=a.retail, target_margin=a.margin,
                                    expected_shrink=a.shrink, moving_avg_30d=a.avg30,
                                    processing_capacity_kg=a.capacity,
                                    essential=not a.nonessential), indent=1))


if __name__ == "__main__":
    main()
