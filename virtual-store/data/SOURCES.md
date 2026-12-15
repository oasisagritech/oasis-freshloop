# Sources

Accessed 2026-12-15 unless noted. "Status" says how far each number can be
trusted: **official** = read on a government or regulator page; **press** = an
official decision as reported by news outlets; **listing** = property
listings; **estimate** = our assumption, with the range we test.

## Prices

| Data | Source | Coverage | Status |
|---|---|---|---|
| Retail prices, EGP/kg, monthly | World Food Programme, VAM market monitoring, "Egypt - Food Prices", Humanitarian Data Exchange, https://data.humdata.org/dataset/wfp-food-prices-for-egypt (file `wfp_food_prices_egy.csv`, HDX last modified 2026-12-06). Licence CC BY-IGO. | Tomatoes 2010-08 to 2026-10 (missing 2015-03, 2016-05, 2026-04); cucumbers 2021-01 to 2026-03; onions, eggplants, green beans 2025-01 to 2026-10. Market: "Cairo (national average)". | official (UN agency) |
| EGP/USD | Implied by WFP's `price` / `usdprice` columns, summed over all commodities each month. | 2010-2026 | derived |
| Wholesale | Dated Obour market quotes in `obour_quotes.csv`: Masrawy (1 Dec 2023) and Akhbar Al-Youm (10 Nov 2024, 3 Dec 2024), via Tridge news copies. | 3 dates, 17 quotes, 5 match WFP retail | press |
| Consumer price index, general and food, 2015 = 100 | FAOSTAT, Consumer Price Indices, bulk file `ConsumerPriceIndices_E_All_Data_(Normalized).zip`, https://bulks-faostat.fao.org/production/ (FAOSTAT redistributes the national CPI). Licence CC BY 4.0. | to June 2026 | official (UN agency) |

The Dec 2023 and Dec 2024 tomato quotes are the same range (3.5 to 6.5 EGP/kg).
Both pages give it, but it may be a copy error in one report.

## Running costs

See `costs.json` for the numbers. In short:

| Item | Source | Status |
|---|---|---|
| Electricity, commercial low voltage | EgyptERA tariff pages: https://egyptera.org/ar/Tarrif2023N.aspx (FY 2023-24), https://egyptera.org/en/Tarrif2024N.aspx (1 Jan to 31 Jul 2024), https://egyptera.org/en/TarrifAug2024.aspx (Aug 2024 to Mar 2026), https://egyptera.org/en/TarrifApril2026.aspx (from Apr 2026). Cross-checked against https://github.com/escanor-A/egypt-power-bill (secondary). | official |
| Private-sector minimum wage | National Wages Council decisions: 2,700 (Jan 2023), 3,000 (Jul 2023), 3,500 (Jan 2024), 6,000 (1 May 2024), 7,000 (1 Mar 2025), 8,500 (1 Jan 2027). Reported by Ahram Online, Bloomberg Law, Cairo Governorate, Egyptian Streets (URLs in costs.json). | press |
| Shop rent | No Sadat City shop listing found (Dubizzle, Bayut; Aqarmap blocked). Nearby listings used as a guide. Estimate EGP 9,000/month for 30 m2 in Dec 2026, tested 5,000 to 15,000. | estimate |
| Water | Commercial EGP 13/m3 plus sewage 4.5/m3 on 80% of volume, Holding Company for Water and Wastewater tables as reproduced by Assolombarda (2024 guide). Effective date not shown. | estimate |
| Transport, other overheads | Our estimates, CPI-indexed, with ranges. | estimate |
| Turnover tax | Law 6 of 2023 simplified regime, 0.4% to 1.5% of turnover by band. Law text not read. | press (unverified) |

## Spoilage benchmarks

| Figure | Source |
|---|---|
| 15% at distribution (wholesale + retail), fruits and vegetables, North Africa, West and Central Asia | Gustavsson J., Cederberg C., Sonesson U., van Otterdijk R., Meybeck A. (2011). *Global food losses and food waste: extent, causes and prevention.* FAO, Rome. Annex 4. https://www.fao.org/4/mb060e/mb060e05.pdf (read) |
| 6.7% at retailers, North Egypt (grapes context) | Ali A., Tan Y., Yang S., Xia C., Long W. (2025). *Foods* 14(13): 2351. doi:10.3390/foods14132351, citing FAO (2021) *Food Loss Analysis for Grapes Value Chains in Egypt* (not read). |

The simulator's own shrink (about 6 to 7% of kg bought) is calibrated to the
low end of this band through the arrival-cull assumption. It is not a
measurement.
