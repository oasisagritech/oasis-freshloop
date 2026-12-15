# From rules to an AI-run shop

The shop's daily decisions are two lists: kilograms to buy per item, and a
morning shelf price per item. Markdowns during the day follow the fixed
FreshLoop rule (prices only fall, the same for every shopper), and they stay
rule-based at every stage.

## Interface

```python
class Policy:
    def decide(self, obs: Observation) -> Decision: ...
```

`Observation` holds only what a shopkeeper could know that morning: today's
wholesale and town retail prices, stock on hand with ages, the last 28 days of
sales and sell-outs. `Decision` holds `order_kg` and `base_price` per item.
The rules (`FreshLoopRules`), a forecasting model or an AI agent (for example
an LLM called with the observation as JSON and asked for JSON back) plug in the
same way. `ApprovalGate(proposer, reviewer)` puts a human, or a stand-in rule,
between the proposal and what actually happens. It logs both.

## Stages

| Stage | Who decides | Moves on when (measured, not assumed) |
|---|---|---|
| 0. Rules | FreshLoop rules on paper, shopkeeper adjusts | Four weeks of till and waste records exist |
| 1. Shadow | Shopkeeper decides as usual; the AI proposes in parallel; both are logged | Over 8 weeks, the AI's proposals would have produced less waste and no more sell-outs than what was done, judged on the logged days |
| 2. Suggest and approve | The AI's list is the default; the shopkeeper approves or edits every line | Over 8 weeks, edits are rare and the shop holds its stage-1 waste and margin |
| 3. Approve by exception | Lines inside agreed limits go through (for example an order within 30% of last week's sales, a price at or below the town price); others wait for a human | A full season (about 12 weeks) without a limit breach that cost money |
| 4. Run with audit | The AI runs the lists; a weekly human review; a one-tap return to stage 2 | Continues only while the measured record holds |

At every stage the scorecard is the same: shrink as a % of kg bought, demand
served (sell-outs), gross margin per kg, and the cost of overrides, both the
AI's and the human's. The Phase 2 study protocol (`docs/STUDY_PROTOCOL.md`)
already measures shrink by weight.

## What the backtest says about stage 2

A stand-in reviewer capped a bolder proposer (30% safety stock) at 25% above
last week's sales. It accepted the proposal unchanged on 23% of days. Shrink
barely moved (6.6% to 6.5%), but 3-year real profit fell from about 43,000 to
28,000 EGP (one seed), because the cap caused sell-outs. Caution is not free,
and the reviewer's edits need scoring as carefully as the AI's.

## Not allowed at any stage

- Raising a price during the day, or pricing by who the shopper is.
- Cameras or biometrics on shoppers.
- Ordering beyond a hard cash limit the owner sets.
- Any claim that the AI's decisions are validated until a real shop's records
  show it.
