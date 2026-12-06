Median over 20 seeds, 28 days each. Inputs are assumptions (see simulate.DEFAULTS).

| Varied input | Value | Baseline shrink % | FreshLoop shrink % | Profit change % | Unmet demand % |
|---|---|---|---|---|---|
| decay_per_day | 8 | 10.0 | 0.4 | +38 | 2.0 |
| decay_per_day | 12 | 12.3 | 0.4 | +36 | 2.0 |
| decay_per_day | 18 | 13.3 | 0.4 | +35 | 2.3 |
| elasticity | 0.5 | 12.3 | 0.4 | +35 | 2.0 |
| elasticity | 1.5 | 12.3 | 0.4 | +36 | 2.0 |
| elasticity | 2.5 | 12.3 | 0.4 | +38 | 2.1 |
| demand_swing | 0.15 | 12.8 | 0.3 | +41 | 0.1 |
| demand_swing | 0.3 | 12.3 | 0.4 | +36 | 2.0 |
| demand_swing | 0.5 | 11.9 | 0.4 | +26 | 7.7 |
| baseline_overbuy | 1.05 | 2.9 | 0.4 | +4 | 2.0 |
| baseline_overbuy | 1.2 | 12.3 | 0.4 | +36 | 2.0 |
| baseline_overbuy | 1.35 | 20.8 | 0.4 | +101 | 2.0 |
| processing_net_per_kg | 0.0 | 12.3 | 0.4 | +36 | 2.0 |
| processing_net_per_kg | 0.8 | 12.3 | 0.4 | +36 | 2.0 |
| processing_net_per_kg | 2.0 | 12.3 | 0.4 | +36 | 2.0 |
| bargain_share | 0.0 | 13.9 | 0.4 | +34 | 3.0 |
| bargain_share | 0.25 | 12.3 | 0.4 | +36 | 2.0 |
| bargain_share | 0.5 | 10.8 | 0.4 | +38 | 1.9 |

One lever at a time (defaults otherwise):

| Arm | Shrink % | Profit change vs baseline % |
|---|---|---|
| ordering only | 0.4 | +39 |
| markdown only | 5.4 | +9 |
| diversion only | 2.1 | +26 |
| all three | 0.4 | +36 |
