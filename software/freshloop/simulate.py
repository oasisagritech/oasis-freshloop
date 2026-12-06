"""A small, deterministic store model for one SKU.

It compares a baseline store (fixed over-order, one price all day, discard
what rots) with FreshLoop switched on piece by piece (ordering, markdown,
diversion). Every number in DEFAULTS is an ASSUMPTION for exploring the
idea, not a measurement. The Phase 2 store trial replaces them with data.

The browser lab runs the same model (freshloop-sim.js); a parity test checks
that both return the same totals for the same inputs and seed.
"""
from .pricing import shelf_price, DIVERT_BELOW

DEFAULTS = {
    "days": 28,
    "seed": 7,
    "base_price": 1.60,          # $/kg morning price
    "cost": 1.00,                # $/kg mean wholesale price
    "cost_swing": 0.25,          # wholesale price varies +/- this fraction day to day
    "demand_kg": 100.0,          # mean daily demand at base price for prime stock
    "demand_swing": 0.30,        # daily demand varies +/- this fraction
    "decay_per_day": 12.0,       # freshness points lost per day on the shelf
    "start_freshness": 95.0,
    "elasticity": 1.5,           # % more demand per % price cut (assumption)
    "baseline_overbuy": 1.20,    # baseline orders 20% above mean demand
    "safety": 0.15,              # FreshLoop safety stock on top of forecast
    "stockout_bump": 0.15,       # a sold-out day is logged as this much above sales (demand was censored)
    "rot_below": 50.0,           # stock under this score is thrown out
    "handling_loss": 0.02,       # share of stock on hand crushed or spoiled each night, any score
    "processing_capacity_kg": 30.0,  # kg/day the juicer and dryer can take
    "processing_net_per_kg": 0.80,   # $ per raw kg after bottles, energy, labour (raw cost excluded)
    "ordering": True, "markdown": True, "diversion": True,
}

WINDOWS = ((9, 0.00, 0.45), (14, 0.40, 0.35), (19, 0.75, 0.20))  # (hour, day offset, share of demand)


class Rng:
    """Park-Miller minimal standard generator. Exact in Python and in JavaScript."""
    def __init__(self, seed):
        self.x = seed % 2147483647 or 1

    def next(self):
        self.x = (self.x * 48271) % 2147483647
        return self.x / 2147483647

    def swing(self, frac):
        return 1 + frac * (2 * self.next() - 1)


def acceptance(freshness):
    """Share of shoppers willing to take stock at this score, at full price."""
    if freshness >= 70:
        return 1.0
    if freshness <= 50:
        return 0.0
    return (freshness - 50) / 20


def run(**overrides):
    p = dict(DEFAULTS, **overrides)
    rng = Rng(int(p["seed"]))
    lots = []   # each: {"age": days, "kg": kg, "cost": $/kg}
    t = {k: 0.0 for k in ("bought_kg", "cost", "fresh_kg", "markdown_kg", "revenue",
                          "diverted_kg", "processing_net", "waste_kg", "unmet_kg")}
    history = []
    days = []
    for day in range(int(p["days"])):
        cost = p["cost"] * rng.swing(p["cost_swing"])
        demand = p["demand_kg"] * rng.swing(p["demand_swing"])
        # order at the market this morning
        if p["ordering"]:
            fc = sum(history[-7:]) / len(history[-7:]) if history else p["demand_kg"]
            carry = sum(l["kg"] for l in lots
                        if p["start_freshness"] - p["decay_per_day"] * l["age"] >= DIVERT_BELOW)
            qty = max(0.0, fc * (1 + p["safety"]) - carry)
        else:
            qty = p["demand_kg"] * p["baseline_overbuy"]
        if qty > 0:
            lots.append({"age": 0, "kg": qty, "cost": cost})
            t["bought_kg"] += qty
            t["cost"] += qty * cost
        sold_today = 0.0
        for hour, offset, share in WINDOWS:
            left = demand * share     # base-equivalent demand in this window
            for lot in sorted(lots, key=lambda l: l["age"]):
                if left <= 1e-9 or lot["kg"] <= 1e-9:
                    continue
                f = p["start_freshness"] - p["decay_per_day"] * (lot["age"] + offset)
                if p["markdown"]:
                    price = shelf_price(p["base_price"], f, hour)
                    if price is None:
                        if p["diversion"]:
                            continue          # already pulled for processing
                        price = shelf_price(p["base_price"], DIVERT_BELOW, 21)  # deepest clearance
                else:
                    price = p["base_price"]
                factor = acceptance(f) * (price / p["base_price"]) ** (-p["elasticity"])
                if factor <= 0:
                    continue
                sold = min(lot["kg"], left * factor)
                left -= sold / factor
                lot["kg"] -= sold
                sold_today += sold
                t["revenue"] += sold * price
                if price < p["base_price"] - 1e-9:
                    t["markdown_kg"] += sold
                else:
                    t["fresh_kg"] += sold
            t["unmet_kg"] += max(0.0, left)
        stocked_out = left > 1e-6 and all(l["kg"] <= 1e-9 for l in lots)
        history.append(sold_today * (1 + p["stockout_bump"]) if stocked_out else sold_today)
        # close: divert or discard
        cap = p["processing_capacity_kg"]
        diverted = wasted = 0.0
        for lot in lots:
            f_next = p["start_freshness"] - p["decay_per_day"] * (lot["age"] + 1)
            if lot["kg"] <= 1e-9:
                continue
            crushed = lot["kg"] * p["handling_loss"]
            wasted += crushed
            lot["kg"] -= crushed
            if p["diversion"] and f_next < DIVERT_BELOW:
                take = min(lot["kg"], cap - diverted)
                diverted += take
                lot["kg"] -= take
            if f_next < p["rot_below"] or (p["diversion"] and f_next < DIVERT_BELOW):
                wasted += lot["kg"]
                lot["kg"] = 0.0
        t["diverted_kg"] += diverted
        t["processing_net"] += diverted * p["processing_net_per_kg"]
        t["waste_kg"] += wasted
        lots = [dict(l, age=l["age"] + 1) for l in lots if l["kg"] > 1e-9]
        days.append({"day": day + 1, "sold_kg": round(sold_today, 3),
                     "diverted_kg": round(diverted, 3), "waste_kg": round(wasted, 3)})
    on_hand = sum(l["kg"] for l in lots)
    profit = t["revenue"] + t["processing_net"] - t["cost"]
    out = {k: round(v, 4) for k, v in t.items()}
    out.update({
        "on_hand_kg": round(on_hand, 4),
        "shrink_pct": round(100 * t["waste_kg"] / t["bought_kg"], 3) if t["bought_kg"] else 0.0,
        "profit": round(profit, 4),
        "profit_per_kg_bought": round(profit / t["bought_kg"], 4) if t["bought_kg"] else 0.0,
        "days": days,
    })
    return out


def compare(**overrides):
    """Baseline vs FreshLoop on the same seed and assumptions."""
    base = run(**dict(overrides, ordering=False, markdown=False, diversion=False))
    fl = run(**dict(overrides, ordering=True, markdown=True, diversion=True))
    return {"baseline": base, "freshloop": fl}
