"""Load the real Egyptian market data the virtual store runs on.

Sources (snapshots in data/raw, see data/SOURCES.md):
- WFP VAM retail food prices for Egypt, via HDX (CC BY-IGO): monthly retail
  EGP/kg, "Cairo (national average)" market, plus WFP's USD price.
- FAOSTAT Consumer Price Indices (CC BY 4.0): Egypt general and food CPI,
  2015 = 100, monthly (FAOSTAT redistributes the national series).
- Dated Obour wholesale quotes from press reports (data/obour_quotes.csv).

Months are integers: year * 12 + (month - 1). Helpers convert both ways.
"""
import csv
import json
import math
import os
from datetime import date, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, "data")
RAW = os.path.join(DATA, "raw")

MONTHS = ["January", "February", "March", "April", "May", "June", "July",
          "August", "September", "October", "November", "December"]

# The five vegetables the shop sells, with the WFP commodity name.
ITEMS = {
    "tomato": "Tomatoes",
    "cucumber": "Cucumbers (medium sized)",
    "onion": "Onions",
    "eggplant": "Eggplants",
    "green_beans": "Beans (green)",
}


def mkey(y, m):
    return y * 12 + (m - 1)


def mstr(k):
    return f"{k // 12:04d}-{k % 12 + 1:02d}"


def parse_month(s):
    return mkey(int(s[:4]), int(s[5:7]))


def month_of(d):
    return mkey(d.year, d.month)


def load_wfp(path=None):
    """Return {commodity: {month_key: (egp_per_kg, usd_per_kg)}}.

    Prefers the 'Cairo (national average)' market and falls back to
    'National Average' (older rows carry the same figure under both names).
    """
    path = path or os.path.join(RAW, "wfp_food_prices_egy.csv")
    out, rank = {}, {}
    pref = {"Cairo (national average)": 0, "National Average": 1}
    with open(path, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["date"].startswith("#") or r["pricetype"] != "Retail":
                continue
            if r["market"] not in pref:
                continue
            k = parse_month(r["date"])
            c = r["commodity"]
            p = pref[r["market"]]
            if rank.get((c, k), 9) <= p:
                continue
            rank[(c, k)] = p
            out.setdefault(c, {})[k] = (float(r["price"]), float(r["usdprice"]))
    return out


def implied_fx(wfp):
    """EGP per USD by month, implied by WFP's own conversion.

    Uses the ratio of summed EGP prices to summed USD prices across every
    commodity that month, which limits the effect of WFP rounding USD prices
    to 2 decimals.
    """
    num, den = {}, {}
    for series in wfp.values():
        for k, (egp, usd) in series.items():
            if usd > 0:
                num[k] = num.get(k, 0) + egp
                den[k] = den.get(k, 0) + usd
    return {k: num[k] / den[k] for k in num}


def load_cpi(path=None, item="Consumer Prices, General Indices (2015 = 100)"):
    path = path or os.path.join(RAW, "faostat_cpi_egypt.csv")
    out = {}
    with open(path, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["Item"] != item or r["Months"] not in MONTHS:
                continue
            out[mkey(int(r["Year"]), MONTHS.index(r["Months"]) + 1)] = float(r["Value"])
    return out


def extend_index(idx, until, window=6):
    """Extend a monthly index past its last value at the trailing mean
    log-growth of the last `window` months. Returns (extended, first_extrapolated_key)."""
    ks = sorted(idx)
    last = ks[-1]
    g = (math.log(idx[last]) - math.log(idx[last - window])) / window
    out = dict(idx)
    for k in range(last + 1, until + 1):
        out[k] = out[k - 1] * math.exp(g)
    return out, last + 1


def load_costs():
    with open(os.path.join(DATA, "costs.json"), encoding="utf-8") as f:
        return json.load(f)


def load_obour():
    rows = []
    with open(os.path.join(DATA, "obour_quotes.csv"), encoding="utf-8") as f:
        for r in csv.DictReader(f):
            r["date"] = date.fromisoformat(r["date"])
            r["mid"] = (float(r["min_egp_kg"]) + float(r["max_egp_kg"])) / 2
            rows.append(r)
    return rows


def daily_from_monthly(series, start, end):
    """Log-linear interpolation of a mid-month series to daily values.

    series: {month_key: value}; values are placed on the 15th. Days before the
    first or after the last point are held flat. Missing months are bridged by
    the interpolation (and reported by `coverage`).
    """
    pts = sorted((date(k // 12, k % 12 + 1, 15), math.log(v)) for k, v in series.items())
    out = {}
    d = start
    j = 0
    while d <= end:
        while j + 1 < len(pts) and pts[j + 1][0] <= d:
            j += 1
        if d <= pts[0][0]:
            v = pts[0][1]
        elif j + 1 >= len(pts):
            v = pts[-1][1]
        else:
            (d0, v0), (d1, v1) = pts[j], pts[j + 1]
            t = (d - d0).days / (d1 - d0).days
            v = v0 + t * (v1 - v0)
        out[d] = math.exp(v)
        d += timedelta(days=1)
    return out


def wholesale_ratio(wfp, quotes=None):
    """Wholesale / retail ratio from dated Obour quotes matched to WFP retail.

    For each quote, WFP retail is interpolated (log-linear) to the quote date.
    Only commodities with a WFP retail value within 31 days either side count.
    Returns (list of matched dicts, median ratio, min, max).
    """
    quotes = quotes if quotes is not None else load_obour()
    matched = []
    for q in quotes:
        series = wfp.get(q["commodity"])
        if not series:
            continue
        k = month_of(q["date"])
        near = {kk: v[0] for kk, v in series.items() if abs(kk - k) <= 1}
        if len(near) < 2:
            continue
        retail = daily_from_monthly(near, q["date"], q["date"])[q["date"]]
        matched.append({"date": q["date"].isoformat(), "commodity": q["commodity"],
                        "wholesale_mid": q["mid"], "retail": round(retail, 2),
                        "ratio": round(q["mid"] / retail, 3), "source": q["source_url"]})
    rs = sorted(m["ratio"] for m in matched)
    n = len(rs)
    med = (rs[n // 2] if n % 2 else (rs[n // 2 - 1] + rs[n // 2]) / 2) if n else None
    return matched, med, (rs[0] if rs else None), (rs[-1] if rs else None)
