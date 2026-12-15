"""Day-by-day backtest of a small vegetable shop in Sadat City.

Prices are real (WFP monthly retail, Cairo average, interpolated to days;
wholesale = retail x the Obour-matched ratio). Demand, shelf life and handling
loss are stated assumptions (ASSUMPTIONS below) because no sales data exist
for a Sadat shop. Results are model output on real prices, not a forecast of
what a real shop would earn.
"""
import math
import os
import random
import sys
from datetime import date, timedelta

from .costs import CostModel
from .data import (ITEMS, daily_from_monthly, extend_index, implied_fx, load_costs,
                   load_cpi, load_wfp, mkey, month_of, wholesale_ratio)
from .policy import FixedOrderShop, FreshLoopRules, Observation, ItemObs

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))), "software"))
from freshloop.pricing import discount  # noqa: E402

START = date(2023, 11, 1)
END = date(2026, 10, 31)

# Stated assumptions (not measured). Each one is varied in the sensitivity runs.
ASSUMPTIONS = {
    "base_kg_day": 160.0,            # all five vegetables, at the average real price
    "share": {"tomato": 0.40, "onion": 0.20, "cucumber": 0.15,
              "eggplant": 0.12, "green_beans": 0.13},
    "shelf_life": {"tomato": 5, "cucumber": 4, "onion": 21, "eggplant": 5, "green_beans": 3},
    "handling_loss": {"tomato": 0.02, "cucumber": 0.02, "onion": 0.005,
                      "eggplant": 0.015, "green_beans": 0.025},
    # Share of each purchase sorted out on arrival (bruised in transport, culls).
    # Set so the rules shop's total shrink sits at the low end of the published
    # 6.7%-15% band (data/costs.json, spoilage_benchmarks). Calibrated, not measured.
    "arrival_cull": {"tomato": 0.08, "cucumber": 0.05, "onion": 0.03,
                     "eggplant": 0.05, "green_beans": 0.07},
    "elasticity_own": 0.4,           # total kg vs real market price
    "elasticity_vs_market": 1.5,     # switching to other shops if dearer than town
    "elasticity_markdown": 1.5,      # extra kg taken when a crate is marked down
    "weekday": [0.95, 0.95, 0.95, 0.95, 1.20, 1.10, 0.90],  # Mon..Sun (Fri/Sat busier)
    "noise_sd": 0.20,                # log-normal day-to-day demand noise
    "evening_share": 0.30,           # share of the day's shoppers after 18:00
}


def monthly_prices(wfp, cpi_food, commodity, k0, k1):
    """Monthly retail EGP/kg for k0..k1, with gaps filled and flagged.

    Missing months are imputed as CPI-food x the item's average real level x
    its month-of-year factor (from the months that were observed). Returns
    ({k: price}, set_of_imputed_keys).
    """
    obs = {k: v[0] for k, v in wfp.get(commodity, {}).items()}
    rel = {k: math.log(p) - math.log(cpi_food[k]) for k, p in obs.items() if k in cpi_food}
    mean_rel = sum(rel.values()) / len(rel)
    season = {}
    for m in range(12):
        xs = [r - mean_rel for k, r in rel.items() if k % 12 == m]
        season[m] = sum(xs) / len(xs) if xs else 0.0
    out, imputed = {}, set()
    for k in range(k0 - 1, k1 + 2):
        if k in obs:
            out[k] = obs[k]
        else:
            out[k] = math.exp(math.log(cpi_food[k]) + mean_rel + season[k % 12])
            if k0 <= k <= k1:
                imputed.add(k)
    return out, imputed


class Market:
    """Daily prices, FX and CPI for the backtest window."""

    def __init__(self, start=START, end=END, ratio=None, local_premium=0.10,
                 retail_factor=0.95):
        """ratio: Obour wholesale / Cairo retail (default: median of matched quotes).
        local_premium: extra paid at the Sadat/Menouf yards over Obour (estimate).
        retail_factor: Sadat going retail price / Cairo average (estimate)."""
        self.local_premium = local_premium
        self.retail_factor = retail_factor
        wfp = load_wfp()
        self.wfp = wfp
        k0, k1 = month_of(start), month_of(end)
        cpi, self.cpi_extrapolated_from = extend_index(load_cpi(), max(k1 + 14, mkey(2027, 12)))
        cpi_food, _ = extend_index(load_cpi(item="Consumer Prices, Food Indices (2015 = 100)"),
                                   max(k1 + 14, mkey(2027, 12)))
        self.cpi, self.cpi_food = cpi, cpi_food
        self.matched, med, lo, hi = wholesale_ratio(wfp)
        self.ratio = ratio if ratio is not None else med
        self.ratio_range = (lo, hi)
        self.fx = implied_fx(wfp)
        self.retail, self.imputed, self.monthly = {}, {}, {}
        for name, com in ITEMS.items():
            mp, imp = monthly_prices(wfp, cpi_food, com, k0, k1)
            self.monthly[name] = mp
            self.imputed[name] = imp
            self.retail[name] = daily_from_monthly(mp, start, end)   # Cairo average
        # Average real price per item over the window, for the own-price effect.
        self.mean_real = {}
        for name in ITEMS:
            xs = [p / self.cpi[month_of(d)] for d, p in self.retail[name].items()]
            self.mean_real[name] = sum(xs) / len(xs)

    def wholesale(self, name, d):
        """EGP/kg the shop pays at the local yard."""
        return self.retail[name][d] * self.ratio * (1 + self.local_premium)

    def town_retail(self, name, d):
        """Going retail price in Sadat City (Cairo average x retail_factor)."""
        return self.retail[name][d] * self.retail_factor


def run(policy=None, market=None, seed=0, start=START, end=END, a=None,
        cost_overrides=None, markdowns=None, record_days=False):
    """Run the shop from start to end. Returns a result dict with monthly P&L."""
    a = dict(ASSUMPTIONS, **(a or {}))
    market = market or Market(start, end)
    policy = policy or FreshLoopRules()
    if markdowns is None:
        markdowns = getattr(policy, "markdowns", True)
    costs = CostModel(load_costs(), market.cpi, **(cost_overrides or {}))
    rng = random.Random(seed)
    lots = {n: [] for n in ITEMS}            # [kg, age]
    hist = {n: [] for n in ITEMS}
    souts = {n: [] for n in ITEMS}
    months = {}
    days = []
    trailing_rev = []                        # last 365 days revenue
    d = start
    while d <= end:
        k = month_of(d)
        mo = months.setdefault(k, {"revenue": 0.0, "cogs_bought": 0.0, "kg_bought": 0.0,
                                   "kg_sold": 0.0, "kg_waste": 0.0, "waste_cost": 0.0,
                                   "kg_demand": 0.0, "transport": 0.0, "tax": 0.0,
                                   "revenue_imputed": 0.0})
        obs = Observation(day=d, items={
            n: ItemObs(wholesale=market.wholesale(n, d), market_retail=market.town_retail(n, d),
                       lots=[(kg, age) for kg, age in lots[n]],
                       shelf_life=a["shelf_life"][n], sales_history=hist[n][-28:],
                       stockout_history=souts[n][-28:]) for n in ITEMS})
        dec = policy.decide(obs)
        day_rev = 0.0
        rec = {"day": d.isoformat()}
        for n in ITEMS:
            w = market.wholesale(n, d)
            buy = max(0.0, dec.order_kg.get(n, 0.0))
            if buy > 0:
                cull = buy * a["arrival_cull"][n]
                mo["kg_waste"] += cull
                mo["waste_cost"] += cull * w
                lots[n].append([buy - cull, 0])
                mo["cogs_bought"] += buy * w
                mo["kg_bought"] += buy
            ref = market.town_retail(n, d)
            base = dec.base_price.get(n, ref)
            real = ref / market.cpi[k]
            mult = (a["weekday"][d.weekday()]
                    * (real / market.mean_real[n]) ** (-a["elasticity_own"])
                    * (base / ref) ** (-a["elasticity_vs_market"])
                    * math.exp(rng.gauss(0, a["noise_sd"]) - a["noise_sd"] ** 2 / 2))
            demand = a["base_kg_day"] * a["share"][n] * mult
            mo["kg_demand"] += demand
            sold_day = 0.0
            for period, hour, share in (("day", 12, 1 - a["evening_share"]),
                                        ("evening", 19, a["evening_share"])):
                want = demand * share
                lots[n].sort(key=lambda l: -l[1])         # oldest first on the display
                for lot in lots[n]:
                    if want <= 1e-9 or lot[0] <= 1e-9:
                        continue
                    life = a["shelf_life"][n]
                    fresh = 100 - 40 * lot[1] / life
                    disc = discount(fresh, hour) if markdowns else 0.0
                    if disc is None:
                        continue                          # off the shelf
                    price = base * (1 - disc)
                    boost = (1 - disc) ** (-a["elasticity_markdown"]) if disc else 1.0
                    take = min(lot[0], want * boost)
                    lot[0] -= take
                    want -= take / boost
                    rev = take * price
                    mo["revenue"] += rev
                    if month_of(d) in market.imputed[n]:
                        mo["revenue_imputed"] += rev
                    day_rev += rev
                    sold_day += take
            mo["kg_sold"] += sold_day
            hist[n].append(sold_day)
            remaining = sum(l[0] for l in lots[n])
            souts[n].append(remaining < 0.5 and demand > sold_day + 0.5)
            # Overnight: handling loss, ageing, discard what is past shelf life.
            new = []
            for kg, age in lots[n]:
                lost = kg * a["handling_loss"][n]
                kg -= lost
                age += 1
                waste = lost
                if age >= a["shelf_life"][n] or 100 - 40 * age / a["shelf_life"][n] < 60:
                    waste += kg
                    kg = 0
                mo["kg_waste"] += waste
                mo["waste_cost"] += waste * w
                if kg > 1e-6:
                    new.append([kg, age])
            lots[n] = new
            if record_days:
                rec[n] = {"price": round(base, 2), "wholesale": round(w, 2),
                          "sold": round(sold_day, 1), "demand": round(demand, 1)}
        tr = costs.transport_day(k)
        mo["transport"] += tr
        trailing_rev.append(day_rev)
        trailing_rev = trailing_rev[-365:]
        annual = sum(trailing_rev) * 365 / len(trailing_rev)
        mo["tax"] += day_rev * costs.tax_rate(annual)
        if record_days:
            days.append(rec)
        d += timedelta(days=1)

    # Monthly fixed costs and totals.
    out = []
    for k in sorted(months):
        mo = months[k]
        fixed = costs.month(k // 12, k % 12 + 1)
        # Part months at the window edges: pro-rate fixed costs by days run.
        mo.update({f"cost_{x}": v for x, v in fixed.items()})
        opex = sum(fixed.values()) + mo["transport"] + mo["tax"]
        mo["opex"] = opex
        mo["gross_margin"] = mo["revenue"] - mo["cogs_bought"]
        mo["profit"] = mo["gross_margin"] - opex
        mo["month"] = k
        mo["cpi"] = market.cpi[k]
        mo["fx"] = market.fx.get(k)
        out.append(mo)
    return {"months": out, "days": days, "policy": getattr(policy, "name", "policy"),
            "ratio": market.ratio, "seed": seed}


def summarise(res, market, real_base_k=None):
    """Totals in nominal EGP, real EGP (prices of the last month) and USD."""
    ms = res["months"]
    base_k = real_base_k or ms[-1]["month"]
    base_cpi = market.cpi[base_k]
    tot = {"revenue": 0, "cogs": 0, "opex": 0, "profit": 0, "profit_real": 0,
           "profit_usd": 0, "kg_bought": 0, "kg_sold": 0, "kg_waste": 0, "kg_demand": 0,
           "revenue_imputed": 0}
    for m in ms:
        tot["revenue"] += m["revenue"]
        tot["cogs"] += m["cogs_bought"]
        tot["opex"] += m["opex"]
        tot["profit"] += m["profit"]
        tot["profit_real"] += m["profit"] * base_cpi / m["cpi"]
        tot["profit_usd"] += m["profit"] / m["fx"] if m["fx"] else 0
        for x in ("kg_bought", "kg_sold", "kg_waste", "kg_demand", "revenue_imputed"):
            tot[x] += m[x]
    tot["shrink_pct"] = 100 * tot["kg_waste"] / tot["kg_bought"] if tot["kg_bought"] else 0
    tot["fill_pct"] = 100 * tot["kg_sold"] / tot["kg_demand"] if tot["kg_demand"] else 0
    tot["gross_margin_pct"] = 100 * (tot["revenue"] - tot["cogs"]) / tot["revenue"]
    tot["imputed_revenue_pct"] = 100 * tot["revenue_imputed"] / tot["revenue"]
    tot["real_base"] = base_k
    return tot


def fixed_shop_for(a=None):
    a = dict(ASSUMPTIONS, **(a or {}))
    return FixedOrderShop({n: a["base_kg_day"] * s for n, s in a["share"].items()})
