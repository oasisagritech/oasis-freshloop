# FreshLoop Phase 2 store trial: protocol draft (for OSF pre-registration)

**Status: draft. Not registered, no store recruited yet.**

## Question

In one neighbourhood produce store, does ordering against a forecast, markdown-only pricing and diversion of soft stock to processing reduce waste by weight, compared with the store's current practice, without reducing gross profit per kg bought?

## Hypotheses

- **H1 (primary):** shrink % by weight is lower in FreshLoop blocks than in current-practice blocks.
- **H2:** gross profit per kg bought is not lower in FreshLoop blocks (non-inferiority margin −5%).
- **H3 (exploratory):** the reduction is mostly explained by smaller orders rather than by markdowns (as the Phase 1 model predicts).

## Design

- One store, 12 weeks, six 2-week blocks: A-B-A-B-A-B.
- **A** = current practice. The owner orders and prices as usual. The ledger and scale still run, so waste is measured the same way.
- **B** = FreshLoop order sheet followed (owner may override; overrides are logged), markdown rules on ESLs, closing diversion.
- First 3 days of each block are a washout and excluded from the primary analysis (stock bought under the previous condition).

## SKUs

10–20 items chosen before the trial: high turnover and high waste, a mix of fruit, vegetables and leafy greens. The list is fixed at registration.

## Measurements

| Measure | How |
|---|---|
| kg received per lot | Platform scale at intake, lot label printed |
| kg sold fresh / markdown | Till records by SKU and price; reconciled with scale |
| kg diverted per line | Scale before juicing, drying or cutting |
| kg compost / waste | Scale before the bin |
| Freshness grade | Staff, 5-step photo scale, each morning and at 18:00, per crate |
| Wholesale price | Invoice per lot |
| Stockouts | Staff tick at 13:00, 18:00 and closing |
| Processing outputs | Bottles and pouches counted, energy from CT clamp |

All entries go into the FreshLoop ledger (append-only, hash-chained). The raw ledger is published with the paper.

## Outcomes

- **Primary:** shrink % = (WASTE + COMPOST kg) / kg received, per SKU-week.
- **Secondary:** gross profit per kg bought; sell-through %; stockout count; mean markdown depth; kg diverted and net per raw kg for each processing line.

## Analysis

- Linear mixed model: shrink ~ condition + week, random intercepts for SKU and block. Report the condition effect with 95% CI.
- H2: one-sided test against the −5% margin.
- H3: mediation-style comparison of order kg vs markdown kg between conditions (exploratory, labelled as such).
- No interim looks. Missing days are reported, not imputed.

## Sample size

Twelve weeks × 10–20 SKUs gives 120–240 SKU-weeks. The week-to-week spread of shrink in this store is unknown, so the minimum detectable effect is computed from the first A block and reported before the first B block starts. If it is larger than a 3-point drop in shrink, the trial is extended or the SKU list widened, and that change is registered.

## Ethics and data

- Store owner signs a consent and data agreement. Staff are briefed and can opt out of being named.
- No shopper personal data except opt-in loyalty IDs (random number, no name or face). No cameras pointed at shoppers.
- Food safety rules in `BLUEPRINT_V3.md` section 6 apply; no processed product is sold without the local licence.

## Stopping rules

Stop B blocks for an SKU if stockouts exceed 3 days in a week, or the owner reports customer complaints about availability.

## Publication

Data and code under open licences on Zenodo, paper in a methods or data journal (for example MethodsX or Data in Brief) through the `oasis-paper` workflow. Results are reported whatever their direction.
