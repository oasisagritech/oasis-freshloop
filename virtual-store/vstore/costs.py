"""Monthly running costs of the simulated shop, from data/costs.json.

Everything returns nominal EGP for one calendar month. Items marked
'estimate' in costs.json are back-cast or carried forward with the CPI
general index; official items (electricity tariff, minimum wage) use the
schedule in force that month.
"""
from datetime import date

from .data import mkey


def _from_date(s):
    return date.fromisoformat(s)


def electricity_bill(kwh, periods, d):
    """EgyptERA commercial bill for `kwh` in the month containing date d.

    The whole month is priced at the rate of the bracket the total falls in,
    plus that bracket's customer-service charge.
    """
    for p in periods:
        lo = _from_date(p["from"])
        hi = _from_date(p["to"]) if p["to"] else date(9999, 1, 1)
        if lo <= d <= hi:
            for upper, piastres, fee in p["brackets"]:
                if upper is None or kwh <= upper:
                    return kwh * piastres / 100.0 + fee
    # Before the first schedule we hold: use the earliest one.
    first = sorted(periods, key=lambda p: p["from"])[0]
    for upper, piastres, fee in first["brackets"]:
        if upper is None or kwh <= upper:
            return kwh * piastres / 100.0 + fee


def minimum_wage(schedule, d):
    w = None
    for s in sorted(schedule, key=lambda s: s["from"]):
        if _from_date(s["from"]) <= d:
            w = s["egp_month"]
    if w is None:
        w = sorted(schedule, key=lambda s: s["from"])[0]["egp_month"]
    return w


def turnover_tax_rate(annual_turnover, bands):
    for upper, rate in bands:
        if annual_turnover <= upper:
            return rate
    return bands[-1][1]


class CostModel:
    """Monthly cost lines. `overrides` lets sensitivity runs change any estimate."""

    def __init__(self, costs, cpi, **overrides):
        self.c = costs
        self.cpi = cpi
        self.o = overrides

    def _cpi_ratio(self, k, base_k):
        return self.cpi[k] / self.cpi[base_k]

    def get(self, name, default):
        return self.o.get(name, default)

    def month(self, y, m):
        """Dict of cost lines (EGP) for month y-m, excluding goods and transport."""
        k = mkey(y, m)
        d = date(y, m, 15)
        c = self.c
        out = {}
        kwh = self.get("kwh_month", c["electricity"]["consumption_kwh_month"]["value"])
        out["electricity"] = electricity_bill(kwh, c["electricity"]["periods"], d)
        staff = self.get("staff", c["wages"]["staff"]["value"])
        extra = self.get("employer_extra_share", c["wages"]["employer_extra_share"]["value"])
        out["wages"] = staff * minimum_wage(c["wages"]["minimum_wage_private_sector"], d) * (1 + extra)
        rent26 = self.get("rent_2026_12", c["rent"]["egp_month_at_2026_12"]["value"])
        out["rent"] = rent26 * self._cpi_ratio(k, mkey(2026, 12))
        w = c["water"]
        water26 = w["m3_month"] * (w["egp_per_m3_water_2026"]
                                   + w["egp_per_m3_sewage_2026"] * w["sewage_volume_share"])
        out["water"] = water26 * self._cpi_ratio(k, mkey(2026, 6))
        oth = self.get("other_2024_06", c["other_overheads"]["egp_month_at_2024_06"]["value"])
        out["other"] = oth * self._cpi_ratio(k, mkey(2024, 6))
        return out

    def transport_day(self, k):
        t = self.get("transport_2024_06", self.c["transport"]["egp_per_day_at_2024_06"]["value"])
        return t * self._cpi_ratio(k, mkey(2024, 6))

    def tax_rate(self, trailing_annual_turnover):
        t = self.c["turnover_tax"]
        return self.get("tax_rate", None) or turnover_tax_rate(trailing_annual_turnover,
                                                               t["bands_egp_per_year"])
