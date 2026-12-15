"""Decision rules for the virtual store, behind one swappable interface.

Each morning the simulator builds an Observation (only what a shopkeeper
could know that morning: today's wholesale and market retail prices, stock on
hand, past sales and stock-outs) and asks a Policy for a Decision (kg to buy
and a morning shelf price per item). Any object with a
`decide(obs) -> Decision` method can run the store, so a forecasting model
or an AI agent can replace the rules without touching the simulator.

ApprovalGate wraps a proposing policy with a reviewer, as in stage 1 of the
path to an AI-run store (docs/AI_STAGES.md): every proposal is logged, the
reviewer accepts or overrides it, and the agreement rate is measured.
"""
import os
import sys
from dataclasses import dataclass, field

# Reuse the published FreshLoop ordering and pricing code.
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))), "software"))
from freshloop.ordering import forecast_kg  # noqa: E402


@dataclass
class ItemObs:
    wholesale: float            # EGP/kg paid this morning (incl. nothing else)
    market_retail: float        # EGP/kg, going retail price in town this morning
    lots: list                  # [(kg, age_days)] on hand before buying
    shelf_life: int             # days before stock is unsellable
    sales_history: list         # kg sold per day, oldest first (up to 28 days)
    stockout_history: list      # bool per day, True if the item sold out


@dataclass
class Observation:
    day: object                 # datetime.date
    items: dict                 # name -> ItemObs


@dataclass
class Decision:
    order_kg: dict = field(default_factory=dict)    # name -> kg to buy now
    base_price: dict = field(default_factory=dict)  # name -> morning shelf price EGP/kg
    note: str = ""


class FreshLoopRules:
    """The FreshLoop rule set: forecast-based ordering, market-matched price.

    - Forecast: 7-day moving average of sales (freshloop.ordering.forecast_kg),
      raised by `stockout_bump` if the item sold out in the last 2 days
      (sales understate demand on those days).
    - Order: forecast * (1 + safety) minus stock that will still be sellable
      tomorrow.
    - Price: the town's going retail price times `price_vs_market`. Markdowns
      for aging stock are applied by the simulator with freshloop.pricing,
      so prices only ever fall from this morning ceiling.
    """

    name = "freshloop_rules"

    def __init__(self, safety=0.10, stockout_bump=0.15, price_vs_market=1.0, window=7,
                 opening_kg=20.0):
        self.opening_kg = opening_kg   # first-day guess per item, before any sales
        self.safety = safety
        self.stockout_bump = stockout_bump
        self.price_vs_market = price_vs_market
        self.window = window

    def decide(self, obs):
        dec = Decision()
        for name, it in obs.items.items():
            if it.sales_history:
                f = forecast_kg(it.sales_history, window=self.window)
                if any(it.stockout_history[-2:]):
                    f *= 1 + self.stockout_bump
            else:
                f = self.opening_kg
            usable = sum(kg for kg, age in it.lots if age + 1 < it.shelf_life)
            dec.order_kg[name] = max(0.0, f * (1 + self.safety) - usable)
            dec.base_price[name] = it.market_retail * self.price_vs_market
        return dec


class FixedOrderShop:
    """A plain comparison shop: buys the same kg every day, no markdowns.

    `daily_kg` per item is set from the demand model's average (a shopkeeper
    who knows his usual volume but does not adjust to sales or stock).
    """

    name = "fixed_order"
    markdowns = False

    def __init__(self, daily_kg, price_vs_market=1.0):
        self.daily_kg = daily_kg
        self.price_vs_market = price_vs_market

    def decide(self, obs):
        dec = Decision()
        for name, it in obs.items.items():
            dec.order_kg[name] = self.daily_kg.get(name, 0.0)
            dec.base_price[name] = it.market_retail * self.price_vs_market
        return dec


class ApprovalGate:
    """Stage-1 wrapper: a proposer suggests, a reviewer approves or overrides.

    reviewer(obs, proposal) -> Decision (the one actually used). The gate keeps
    a log so agreement and the cost of overrides can be measured. In the
    simulation the reviewer is a rule (`LimitReviewer`); in a real shop it is
    the shopkeeper tapping approve on a phone.
    """

    def __init__(self, proposer, reviewer):
        self.proposer = proposer
        self.reviewer = reviewer
        self.log = []
        self.name = f"gate({getattr(proposer, 'name', 'proposer')})"

    def decide(self, obs):
        prop = self.proposer.decide(obs)
        final = self.reviewer(obs, prop)
        agreed = all(abs(final.order_kg[k] - prop.order_kg.get(k, 0)) < 1e-6
                     and abs(final.base_price[k] - prop.base_price.get(k, 0)) < 1e-6
                     for k in final.order_kg)
        self.log.append({"day": obs.day.isoformat(), "agreed": agreed,
                         "proposal": prop.order_kg, "final": final.order_kg})
        return final

    def agreement_rate(self):
        return sum(e["agreed"] for e in self.log) / len(self.log) if self.log else None


class LimitReviewer:
    """A rule standing in for the human: reject orders that jump more than
    `max_jump` above the 7-day average sales, and prices above the market."""

    def __init__(self, max_jump=0.5):
        self.max_jump = max_jump

    def __call__(self, obs, prop):
        final = Decision(note="reviewed")
        for name, it in obs.items.items():
            avg = (sum(it.sales_history[-7:]) / len(it.sales_history[-7:])
                   if it.sales_history else prop.order_kg.get(name, 0))
            cap = avg * (1 + self.max_jump) if it.sales_history else float("inf")
            final.order_kg[name] = min(prop.order_kg.get(name, 0.0), cap)
            final.base_price[name] = min(prop.base_price.get(name, it.market_retail),
                                         it.market_retail)
        return final
