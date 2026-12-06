"""Markdown-only shelf pricing and wholesale buy ceilings.

Rule: the morning base price is the ceiling for the day. Prices only fall,
as freshness drops and closing time nears. Nothing here raises a price at
busy hours, and nothing depends on who the shopper is.

The browser lab (freshloop-sim.js) implements the same functions; a parity
test on the website checks that both give the same numbers.
"""

DIVERT_BELOW = 60      # freshness score under which a crate leaves the shelf at close
SOFT_BAND = 80         # under this, the afternoon tag applies
SOFT_DISCOUNT = 0.10
EVENING_HOUR = 18
EVENING_BAND = 76      # evening clearance applies to crates under this score
EVENING_MIN = 0.20     # discount at score 75
EVENING_MAX = 0.35     # discount at score 60


def round_price(p, step=0.05):
    """Round to the nearest price step (half up)."""
    return round(int(p / step + 0.5 + 1e-9) * step, 2)


def clamp(x, lo, hi):
    return lo if x < lo else hi if x > hi else x


def discount(freshness, hour):
    """Fraction taken off the base price. None means: off the shelf, divert."""
    if freshness < DIVERT_BELOW:
        return None
    if hour >= EVENING_HOUR and freshness < EVENING_BAND:
        t = clamp((75 - freshness) / 15, 0, 1)
        return EVENING_MIN + (EVENING_MAX - EVENING_MIN) * t
    if freshness < SOFT_BAND:
        return SOFT_DISCOUNT
    return 0.0


def shelf_price(base, freshness, hour, floor=None):
    """Shelf price for a crate. Never above base. Optional floor (e.g. unit cost)."""
    d = discount(freshness, hour)
    if d is None:
        return None
    p = base * (1 - d)
    if floor is not None and p < floor:
        p = min(base, floor)
    return min(base, round_price(p))


def buy_ceiling(retail_target, target_margin, expected_shrink):
    """Highest wholesale price per kg that still meets the target margin after shrink."""
    if not (0 <= target_margin < 1 and 0 <= expected_shrink < 1):
        raise ValueError("margin and shrink must be fractions in [0, 1)")
    return retail_target * (1 - target_margin) * (1 - expected_shrink)


def is_glut(today_price, moving_avg_30d, threshold=0.30):
    """True when today's wholesale price is at least `threshold` below the 30-day average."""
    if moving_avg_30d <= 0:
        return False
    return today_price <= moving_avg_30d * (1 - threshold)
