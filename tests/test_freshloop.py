import os
import sqlite3
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "software"))

from freshloop.pricing import shelf_price, buy_ceiling, is_glut, discount, round_price  # noqa: E402
from freshloop.ordering import order_line, usable_carryover, forecast_kg  # noqa: E402
from freshloop.ledger import Ledger  # noqa: E402
from freshloop.simulate import run, compare, Rng  # noqa: E402


# --- pricing: the blueprint's mango example, markdown-only ---

def test_mango_example():
    assert shelf_price(1.60, 92, 9) == 1.60          # morning, prime
    assert shelf_price(1.60, 75, 14) == 1.45         # afternoon, ripening: -10%
    assert shelf_price(1.60, 68, 19) == 1.15         # evening clearance
    assert shelf_price(1.60, 55, 19) is None         # off the shelf, divert


def test_price_never_rises_above_base():
    for f in range(60, 101):
        for h in range(7, 22):
            assert shelf_price(2.00, f, h) <= 2.00


def test_price_never_rises_as_freshness_falls():
    for h in (9, 14, 19):
        prices = [shelf_price(1.60, f, h) for f in range(100, 59, -1)]
        assert all(a >= b for a, b in zip(prices, prices[1:]))


def test_evening_discount_band():
    assert discount(75, 19) == pytest.approx(0.20)
    assert discount(60, 19) == pytest.approx(0.35)
    assert discount(80, 19) == 0.0


def test_floor_caps_at_base():
    assert shelf_price(1.60, 60, 19, floor=1.20) == 1.20
    assert shelf_price(1.00, 60, 19, floor=5.00) == 1.00


def test_round_price():
    assert round_price(1.44) == 1.45
    assert round_price(1.168) == 1.15


def test_buy_ceiling():
    assert buy_ceiling(1.60, 0.35, 0.10) == pytest.approx(0.936)
    with pytest.raises(ValueError):
        buy_ceiling(1.60, 1.2, 0.1)


def test_glut():
    assert is_glut(0.70, 1.00)
    assert not is_glut(0.71, 1.00)
    assert not is_glut(0.5, 0)


# --- ordering ---

def test_carryover_drops_crates_that_will_be_too_soft():
    lots = [{"kg": 10, "freshness": 80}, {"kg": 5, "freshness": 65}]
    assert usable_carryover(lots, decay_per_day=12) == 10


def test_forecast_moving_average():
    assert forecast_kg([10, 20, 30]) == 20
    assert forecast_kg([100] * 10, weather_factor=1.3) == pytest.approx(130)
    with pytest.raises(ValueError):
        forecast_kg([])


def test_order_line_default_safety_is_15_percent():
    # Blueprint v3, the paper and simulate.py all state 15%.
    assert order_line("MANGO", forecast=100, carryover=20)["fresh_kg"] == pytest.approx(95.0)


def test_order_line_flags():
    line = order_line("MANGO", forecast=100, carryover=20, wholesale_price=1.10,
                      retail_target=1.60, target_margin=0.35, expected_shrink=0.10,
                      essential=False)
    assert "over_ceiling" in line["flags"]
    assert line["fresh_kg"] == pytest.approx(47.5)
    glut = order_line("MANGO", 100, 0, wholesale_price=0.60, moving_avg_30d=1.0,
                      processing_capacity_kg=30)
    assert "glut" in glut["flags"] and glut["processing_kg"] == 30


# --- ledger ---

def _demo_ledger(path=":memory:"):
    lg = Ledger(path)
    lg.receive("LOT-001-STR", "2026-12-06T04:30Z", "STRAWBERRY", 20.0, 2.00, supplier="market")
    lg.move("LOT-001-STR", "2026-12-06T12:00Z", "FRESH", 12.0, revenue=12 * 3.20)
    lg.move("LOT-001-STR", "2026-12-06T19:00Z", "MARKDOWN", 4.0, revenue=4 * 2.40)
    lg.move("LOT-001-STR", "2026-12-07T08:30Z", "JUICE", 3.0, revenue=9.00, extra_cost=2.10)
    lg.move("LOT-001-STR", "2026-12-07T08:40Z", "COMPOST", 1.0)
    return lg


def test_ledger_mass_balance_and_pnl():
    lg = _demo_ledger()
    assert lg.balance("LOT-001-STR") == {"received_kg": 20.0, "out_kg": 20.0, "open_kg": 0.0}
    pnl = lg.channel_pnl()
    assert pnl["FRESH"]["net"] == pytest.approx(12 * 3.20 - 24)
    assert pnl["JUICE"]["net"] == pytest.approx(9.00 - 6.00 - 2.10)
    assert lg.shrink() == pytest.approx(1 / 20)
    with pytest.raises(ValueError):
        lg.move("LOT-001-STR", "2026-12-07T09:00Z", "FRESH", 1.0)   # more out than in
    with pytest.raises(ValueError):
        lg.move("LOT-001-STR", "2026-12-07T09:00Z", "GIFT", 0.0)


def test_ledger_is_append_only_and_chained(tmp_path):
    path = str(tmp_path / "ledger.sqlite")
    lg = _demo_ledger(path)
    assert lg.verify() == 5
    with pytest.raises(sqlite3.DatabaseError):
        lg.db.execute("UPDATE moves SET kg = 1 WHERE seq = 1")
    with pytest.raises(sqlite3.DatabaseError):
        lg.db.execute("DELETE FROM lots")
    lg.db.close()
    again = Ledger(path)                     # reopen and keep chaining
    again.receive("LOT-002-MAN", "2026-12-07T04:30Z", "MANGO", 10.0, 1.00)
    assert again.verify() == 6
    # tamper by rebuilding the file without the triggers
    again.db.executescript("DROP TRIGGER moves_no_update; UPDATE moves SET kg = 11 WHERE seq = 1;")
    with pytest.raises(ValueError):
        again.verify()


# --- simulator ---

def test_rng_is_park_miller():
    r = Rng(1)
    assert r.next() == 48271 / 2147483647


def test_simulation_is_deterministic():
    a, b = run(seed=3), run(seed=3)
    assert a == b


def test_mass_balance_in_simulation():
    for kw in ({}, {"ordering": False, "markdown": False, "diversion": False}):
        r = run(**kw)
        out = r["fresh_kg"] + r["markdown_kg"] + r["diverted_kg"] + r["waste_kg"] + r["on_hand_kg"]
        assert out == pytest.approx(r["bought_kg"], abs=1e-3)


def test_freshloop_cuts_waste_under_default_assumptions():
    c = compare()
    assert c["freshloop"]["shrink_pct"] < c["baseline"]["shrink_pct"]
    assert c["freshloop"]["profit"] > c["baseline"]["profit"]


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-q", "-p", "no:cacheprovider"]))
