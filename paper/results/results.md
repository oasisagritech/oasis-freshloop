*Simulation results on assumed inputs (Table 1), 50 seeds of 28 days each. Median, with the 10th to 90th percentile range in brackets. These are not store measurements.*

**Table 2.** Waste, profit and unmet demand by lever.

| Arm | Waste, % of kg bought | Profit change vs baseline, % | Demand not met, % |
|---|---|---|---|
| Baseline | 13.1 (9.6 to 15.5) | — | 0.0 (0.0 to 0.2) |
| Ordering only | 0.4 (0.3 to 0.7) | 41 (26 to 53) | 2.0 (1.1 to 4.0) |
| Markdown only | 5.9 (3.3 to 8.2) | 10 (7 to 11) | 0.0 (0.0 to 0.2) |
| Diversion only | 2.2 (1.6 to 2.7) | 27 (17 to 36) | 0.0 (0.0 to 0.2) |
| All three | 0.4 (0.3 to 0.4) | 38 (24 to 51) | 2.1 (1.2 to 4.0) |

**Table 3.** Sensitivity of the full system (all three levers) to one input at a time; other inputs at their defaults. Medians.

| Input | Value | Baseline waste % | FreshLoop waste % | Profit change % | Demand not met % |
|---|---|---|---|---|---|
| `baseline_overbuy` | 1.05 | 3.3 | 0.4 | +4 | 2.1 |
| `baseline_overbuy` | 1.2 | 13.1 | 0.4 | +38 | 2.1 |
| `baseline_overbuy` | 1.35 | 21.6 | 0.4 | +115 | 2.1 |
| `decay_per_day` | 8 | 10.8 | 0.4 | +40 | 2.1 |
| `decay_per_day` | 12 | 13.1 | 0.4 | +38 | 2.1 |
| `decay_per_day` | 18 | 14.2 | 0.4 | +37 | 2.3 |
| `demand_swing` | 0.15 | 13.3 | 0.3 | +43 | 0.1 |
| `demand_swing` | 0.3 | 13.1 | 0.4 | +38 | 2.1 |
| `demand_swing` | 0.5 | 13.2 | 0.4 | +28 | 7.7 |
| `elasticity` | 0.5 | 13.1 | 0.4 | +37 | 2.0 |
| `elasticity` | 1.5 | 13.1 | 0.4 | +38 | 2.1 |
| `elasticity` | 2.5 | 13.1 | 0.4 | +40 | 2.1 |
| `processing_net_per_kg` | 0.0 | 13.1 | 0.4 | +38 | 2.1 |
| `processing_net_per_kg` | 0.8 | 13.1 | 0.4 | +38 | 2.1 |
| `processing_net_per_kg` | 2.0 | 13.1 | 0.4 | +38 | 2.1 |
| `handling_loss` | 0.0 | 13.0 | 0.0 | +39 | 2.1 |
| `handling_loss` | 0.02 | 13.1 | 0.4 | +38 | 2.1 |
| `handling_loss` | 0.05 | 13.3 | 0.9 | +37 | 2.0 |
| `bargain_share` | 0.0 | 14.7 | 0.4 | +35 | 3.1 |
| `bargain_share` | 0.25 | 13.1 | 0.4 | +38 | 2.1 |
| `bargain_share` | 0.5 | 11.6 | 0.4 | +40 | 1.9 |
