Median over 20 seeds, 28 days each. Inputs are assumptions (see simulate.DEFAULTS).

| Varied input | Value | Baseline shrink % | FreshLoop shrink % | Profit change % | Unmet demand % |
|---|---|---|---|---|---|
| decay_per_day | 8 | 12.6 | 0.4 | +35 | 2.6 |
| decay_per_day | 12 | 13.9 | 0.4 | +34 | 2.4 |
| decay_per_day | 18 | 14.5 | 0.6 | +34 | 2.2 |
| elasticity | 0.5 | 13.9 | 0.4 | +32 | 2.0 |
| elasticity | 1.5 | 13.9 | 0.4 | +34 | 2.4 |
| elasticity | 2.5 | 13.9 | 0.4 | +35 | 3.0 |
| demand_swing | 0.15 | 14.4 | 0.3 | +38 | 0.3 |
| demand_swing | 0.3 | 13.9 | 0.4 | +34 | 2.4 |
| demand_swing | 0.5 | 14.6 | 0.4 | +30 | 7.5 |
| baseline_overbuy | 1.05 | 5.5 | 0.4 | +7 | 2.4 |
| baseline_overbuy | 1.2 | 13.9 | 0.4 | +34 | 2.4 |
| baseline_overbuy | 1.35 | 22.3 | 0.4 | +97 | 2.4 |
| processing_net_per_kg | 0.0 | 13.9 | 0.4 | +29 | 2.4 |
| processing_net_per_kg | 0.8 | 13.9 | 0.4 | +34 | 2.4 |
| processing_net_per_kg | 2.0 | 13.9 | 0.4 | +39 | 2.4 |

One lever at a time (defaults otherwise):

| Arm | Shrink % | Profit change vs baseline % |
|---|---|---|
| ordering only | 3.2 | +31 |
| markdown only | 13.5 | +0 |
| diversion only | 2.4 | +27 |
| all three | 0.4 | +34 |
