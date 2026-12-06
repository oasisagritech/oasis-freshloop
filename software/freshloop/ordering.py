"""Nightly order sheet: fresh demand minus usable carryover, plus an optional processing buy."""
from .pricing import buy_ceiling, is_glut, DIVERT_BELOW


def usable_carryover(lots, decay_per_day, keep_above=DIVERT_BELOW):
    """kg of current stock still above `keep_above` tomorrow morning.

    lots: iterable of dicts with 'kg' and 'freshness' (score now).
    """
    return sum(l["kg"] for l in lots if l["freshness"] - decay_per_day >= keep_above)


def forecast_kg(history_kg, weather_factor=1.0, window=7):
    """Plain moving average of recent daily sales, scaled by a weather factor.

    Deliberately simple: the study tests whether ordering against a forecast
    beats a fixed order, not whether a clever model beats a simple one.
    """
    recent = list(history_kg)[-window:]
    if not recent:
        raise ValueError("need at least one day of sales history")
    return sum(recent) / len(recent) * weather_factor


def order_line(sku, forecast, carryover, safety=0.05, wholesale_price=None,
               retail_target=None, target_margin=None, expected_shrink=None,
               moving_avg_30d=None, processing_capacity_kg=0.0, essential=True,
               over_ceiling_cut=0.5):
    """One line of the order sheet. Returns a dict the buyer can read at the market."""
    fresh = max(0.0, forecast * (1 + safety) - carryover)
    line = {"sku": sku, "fresh_kg": round(fresh, 2), "processing_kg": 0.0,
            "ceiling": None, "flags": []}
    if retail_target is not None:
        ceil = buy_ceiling(retail_target, target_margin, expected_shrink)
        line["ceiling"] = round(ceil, 3)
        if wholesale_price is not None and wholesale_price > ceil:
            line["flags"].append("over_ceiling")
            if not essential:
                line["fresh_kg"] = round(fresh * (1 - over_ceiling_cut), 2)
    if (wholesale_price is not None and moving_avg_30d is not None
            and processing_capacity_kg > 0 and is_glut(wholesale_price, moving_avg_30d)):
        line["flags"].append("glut")
        line["processing_kg"] = round(processing_capacity_kg, 2)
    return line
