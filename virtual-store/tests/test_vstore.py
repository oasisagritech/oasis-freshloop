"""Checks for the virtual store. Run: python -m pytest -q virtual-store/tests"""
import math
import os
import sys
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from vstore.costs import electricity_bill, minimum_wage  # noqa: E402
from vstore.data import (daily_from_monthly, implied_fx, load_costs, load_wfp, mkey,  # noqa: E402
                         wholesale_ratio)
from vstore.forecast import f_snaive, fill_gaps, interval_from_errors, rolling_eval  # noqa: E402
from vstore.policy import ApprovalGate, Decision, FreshLoopRules, LimitReviewer  # noqa: E402
from vstore.sim import Market, run, summarise  # noqa: E402

COSTS = load_costs()


def test_electricity_flat_bracket_april_2026():
    p = COSTS["electricity"]["periods"]
    # 250 kWh sits in 0-250 at 216 pt + 15 fee; 251 jumps to 264 pt + 20 fee.
    assert math.isclose(electricity_bill(250, p, date(2026, 5, 1)), 250 * 2.16 + 15)
    assert math.isclose(electricity_bill(251, p, date(2026, 5, 1)), 251 * 2.64 + 20)
    # August 2024 schedule, over 1000 kWh.
    assert math.isclose(electricity_bill(1200, p, date(2025, 1, 1)), 1200 * 2.33 + 40)


def test_minimum_wage_steps():
    s = COSTS["wages"]["minimum_wage_private_sector"]
    assert minimum_wage(s, date(2024, 4, 30)) == 3500
    assert minimum_wage(s, date(2024, 5, 1)) == 6000
    assert minimum_wage(s, date(2025, 3, 1)) == 7000


def test_fx_shows_march_2024_float():
    fx = implied_fx(load_wfp())
    assert 29 < fx[mkey(2024, 2)] < 32
    assert 45 < fx[mkey(2024, 4)] < 52


def test_wholesale_ratio_from_quotes():
    matched, med, lo, hi = wholesale_ratio(load_wfp())
    assert len(matched) >= 3
    assert 0.3 < lo <= med <= hi < 0.8


def test_daily_interpolation_hits_mid_month_values():
    s = {mkey(2024, 1): 10.0, mkey(2024, 2): 20.0}
    d = daily_from_monthly(s, date(2024, 1, 1), date(2024, 2, 28))
    assert math.isclose(d[date(2024, 1, 15)], 10.0)
    assert math.isclose(d[date(2024, 2, 15)], 20.0)
    assert 10 < d[date(2024, 1, 31)] < 20


def test_policy_sees_no_future():
    """The observation passed to the policy holds no price after the current day."""
    seen = []

    class Spy(FreshLoopRules):
        def decide(self, obs):
            seen.append(obs)
            return super().decide(obs)

    mk = Market(start=date(2024, 1, 1), end=date(2024, 1, 20))
    run(Spy(), mk, start=date(2024, 1, 1), end=date(2024, 1, 20))
    assert all(len(o.items["tomato"].sales_history) <= i for i, o in enumerate(seen))
    assert seen[3].items["tomato"].market_retail == mk.town_retail("tomato", date(2024, 1, 4))


def test_mass_balance():
    mk = Market(start=date(2024, 1, 1), end=date(2024, 3, 31))
    r = run(FreshLoopRules(), mk, start=date(2024, 1, 1), end=date(2024, 3, 31), seed=3)
    s = summarise(r, mk)
    # bought = sold + wasted + still on hand (on hand is small and non-negative)
    on_hand = s["kg_bought"] - s["kg_sold"] - s["kg_waste"]
    assert -1e-6 <= on_hand < 0.05 * s["kg_bought"]


def test_rules_waste_less_than_fixed_order():
    from vstore.sim import fixed_shop_for
    mk = Market(start=date(2024, 1, 1), end=date(2024, 6, 30))
    a = summarise(run(FreshLoopRules(), mk, start=date(2024, 1, 1), end=date(2024, 6, 30)), mk)
    b = summarise(run(fixed_shop_for(), mk, start=date(2024, 1, 1), end=date(2024, 6, 30)), mk)
    assert a["shrink_pct"] < b["shrink_pct"]


def test_gate_caps_orders_and_logs():
    gate = ApprovalGate(FreshLoopRules(safety=1.0), LimitReviewer(max_jump=0.1))
    mk = Market(start=date(2024, 1, 1), end=date(2024, 1, 31))
    run(gate, mk, start=date(2024, 1, 1), end=date(2024, 1, 31))
    assert len(gate.log) == 31
    assert gate.agreement_rate() < 1.0


def test_seasonal_naive_and_intervals():
    y = [float(i % 12) for i in range(36)]
    import numpy as np
    fc = f_snaive(np.array(y), None, None, 12)
    assert list(fc) == y[24:36]
    assert interval_from_errors([0.0] * 10, 0.8) is None
    lo, hi = interval_from_errors([i / 100 for i in range(-50, 51)], 0.8)
    assert lo < 0 < hi


def test_rolling_eval_uses_only_past():
    series = {mkey(2010, 1) + i: 10 + (i % 12) for i in range(120)}
    cpi = {k: 100.0 for k in range(mkey(2009, 1), mkey(2021, 1))}
    rows = rolling_eval(series, cpi, mkey(2016, 1), mkey(2016, 3), H=3)
    assert rows and all(r["target"] > r["origin"] for r in rows)
    # A perfectly seasonal series is forecast exactly by seasonal naive.
    assert all(abs(r["err"]) < 1e-9 for r in rows if r["model"] == "seasonal_naive")


def test_fill_gaps_marks_missing():
    ks, y, obs = fill_gaps({mkey(2020, 1): 10.0, mkey(2020, 3): 40.0}, mkey(2020, 1), mkey(2020, 3))
    assert list(obs) == [True, False, True]
    assert math.isclose(math.exp(y[1]), 20.0)
