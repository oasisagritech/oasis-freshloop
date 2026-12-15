# Data gaps that could not be filled (2026-12-15)

1. **Daily wholesale prices.** No official Obour or Ministry of Agriculture
   daily series could be fetched (obourmarket.org.eg did not resolve). We use
   17 press quotes from 3 dates in 2023-2024. Five match WFP retail, and the
   wholesale-to-retail ratio rests on those five.
2. **Local prices.** WFP retail is a Cairo average. There is no Sadat City or
   Monufia retail series, and no series for the local wholesale yards a Sadat
   shop would use. Both relationships (local retail = 95% of Cairo; local yard
   = Obour + 10%) are assumptions.
3. **Missing retail months.** WFP did not report onion, eggplant and green
   beans before January 2025, cucumber after March 2026, or tomato in April
   2026. These months are filled from the food CPI; 23% of simulated revenue
   rests on filled months.
4. **Daily price movement.** WFP is monthly, so the shop sees smooth daily
   prices and none of the real day-to-day swings.
5. **Sadat City shop rents.** No shop-for-rent listing in Sadat City could be
   found (Aqarmap blocked access; Dubizzle and Bayut had none). Rent is an
   estimate from Tanta, Mahalla and Cairo listings.
6. **Water tariff date** and **turnover-tax bands** were not confirmed against
   primary texts.
7. **CPI after June 2026** is extrapolated at the trailing 6-month rate.
8. **CAPMAS average retail price bulletins** (Arabic PDF) were not parsed. They
   could replace the filled months in item 3.
9. **Retail spoilage in Egypt.** The only retail-stage figure for Egypt (6.7%)
   is a secondary citation from a grape study. The FAO 2011 figure (15%) is
   regional and covers wholesale too. Shrink in the model is calibrated, not
   measured.
10. **Demand.** No sales data for any Sadat shop. Volume, the weekly pattern,
    price response and noise are assumptions. A real shop's first four weeks
    of till records would replace most of them.
11. **Electricity use** of the shop (450 kWh/month) is an estimate. One month
    of a real meter reading would fix it.
