# Tomato Ads dataset (India AI Open, Round 2, Data Analyst Scale)

Six months (6 April to 4 October 2026), 9 cities, about 1.6 million rows. Times are IST.

| File | Grain | Notes |
|---|---|---|
| orders.csv | one row per order attempt | status: delivered, cancelled, payment_failed. Values in INR. |
| ad_clicks.csv | one row per Boost click | cost_inr is what the restaurant paid for the click |
| ad_impressions.csv | campaign x day | impressions served and viewable |
| campaigns.csv | one row per Boost campaign | start and end dates, bid, daily budget |
| restaurants.csv | one row per restaurant | city, cuisine, rating |
| sessions.csv | city x day x platform x app version | app sessions (traffic) |
| calendar.csv | city x day | rain in mm, festivals |

Boost launched in Bengaluru, Hyderabad, Pune and Chennai on 1 June 2026 and in the other five cities on 27 July 2026. Restaurants chose whether to buy it.

The data is as exported from production. Check it before you trust it.

## M2 — 15 Questions Summary

<!-- 15Q_SUMMARY_START -->
| Question | Topic | Status | Headline Output |
| --- | --- | --- | --- |
| Q01 | Totals (restaurants, campaigns, sessions, impressions, clicks, orders, gross/net GMV, spend) | OK | restaurants=1080, campaigns=411, sessions=4520144, impressions=35090638, clicks=804876, orders=811935, gross_gmv_inr=466 |
| Q02 | Active Boost restaurants (distinct restaurants with impressions or clicks) | OK | active_boost_restaurants=411 |
| Q03 | Overall CTR (clicks / impressions) | OK | clicks=804876, impressions=35090638, ctr_pct=2.2937 |
| Q04 | Click-to-order share (orders / clicks) | OK | orders=811935, clicks=804876, click_to_order_pct=100.877 |
| Q05 | Total ad spend (INR) | OK | total_spend_inr=7774394.02 |
| Q06 | Naive ROAS (gross GMV / ad spend and net GMV / ad spend) | OK | naive_roas_gross=59.9453, naive_roas_net=57.9483 |
| Q07 | Top city and top cuisine by net GMV | OK | top_city=Jaipur, top_city_net_gmv=56149534.0, top_cuisine=Pizza, top_cuisine_net_gmv=84916698.0 |
| Q08 | Post-launch AOV (avg gross_gmv_inr and net_gmv_inr on non-cancelled orders) | OK | valid_orders=766975, avg_gross_aov_inr=573.98, avg_net_aov_inr=554.85 |
| Q09 | Kolkata lowest week by net GMV | OK | iso_week=2026-W20, week_start=2026-05-11, kolkata_net_gmv_inr=1738581.0 |
| Q10 | Cancelled and payment-failed order shares | OK | total_orders=811935, cancelled_share_pct=3.95, payment_failed_share_pct=1.59 |
| Q11 | Top advertiser by spend | OK | advertiser=Che Street Food Kitchen 93, campaign_id=CMP0161, objective=orders, spend_inr=40783.67 |
| Q12 | Top 10% advertisers/restaurants spend share | OK | top_10pct_spend_share_pct=19.26 |
| Q13 | Week 21 vs. Week 20 GMV comparison | OK | w20_net_gmv=17016980.0, w21_net_gmv=16828897.0, wow_net_gmv_pct=-1.11 |
| Q14 | Distinct customer click-to-order overlap | OK | distinct_click_users=183969, distinct_order_users=186228, overlapping_users=158798, overlap_pct_of_click_users=86.32 |
| Q15 | Quick sanity check — city-level net GMV & spend summary | OK | city=Jaipur, orders=96904, net_gmv_inr=56149534.0 |
<!-- 15Q_SUMMARY_END -->

## M4 — Week-21 Root Cause Note
- **Lost INR & driver:** Chennai saw the sharpest W21 dip at **-₹45,066.75 (-2.34%)** vs. W17–W20 baseline (-₹36,614.53 orders effect, -₹8,452.22 AOV effect).
- **Weather verdict:** **No** — weather does not explain the dip (avg `rain_mm` dropped from `0.44` to `0.00` in W21).
- **Schema caveat:** `data\city_week_panel.csv` lacks `sessions`, `ctr`, `platform`, `app_version`, `cuisine`, and `payment_method`; decomposed GMV via `delivered_orders x AOV` proxy.
