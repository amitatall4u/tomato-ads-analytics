# 15 Business Questions — Answers

## Q01: Totals (restaurants, campaigns, sessions, impressions, clicks, orders, gross/net GMV, spend)

| restaurants | campaigns | sessions | impressions | clicks | orders | gross_gmv_inr | net_gmv_inr | total_spend_inr |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1080 | 411 | 4520144 | 35090638 | 804876 | 811935 | 466038637.0 | 450512913.0 | 7774394.02 |

## Q02: Active Boost restaurants (distinct restaurants with impressions or clicks)

| active_boost_restaurants |
| --- |
| 411 |

## Q03: Overall CTR (clicks / impressions)

| clicks | impressions | ctr_pct |
| --- | --- | --- |
| 804876 | 35090638 | 2.2937 |

## Q04: Click-to-order share (orders / clicks)

| orders | clicks | click_to_order_pct |
| --- | --- | --- |
| 811935 | 804876 | 100.877 |

## Q05: Total ad spend (INR)

| total_spend_inr |
| --- |
| 7774394.02 |

## Q06: Naive ROAS (gross GMV / ad spend and net GMV / ad spend)

| naive_roas_gross | naive_roas_net |
| --- | --- |
| 59.9453 | 57.9483 |

## Q07: Top city and top cuisine by net GMV

| top_city | top_city_net_gmv | top_cuisine | top_cuisine_net_gmv |
| --- | --- | --- | --- |
| Jaipur | 56149534.0 | Pizza | 84916698.0 |

## Q08: Post-launch AOV (avg gross_gmv_inr and net_gmv_inr on non-cancelled orders)

| valid_orders | avg_gross_aov_inr | avg_net_aov_inr |
| --- | --- | --- |
| 766975 | 573.98 | 554.85 |

## Q09: Kolkata lowest week by net GMV

| iso_week | week_start | kolkata_net_gmv_inr |
| --- | --- | --- |
| 2026-W20 | 2026-05-11 | 1738581.0 |

## Q10: Cancelled and payment-failed order shares

| total_orders | cancelled_share_pct | payment_failed_share_pct |
| --- | --- | --- |
| 811935 | 3.95 | 1.59 |

## Q11: Top advertiser by spend

| advertiser | campaign_id | objective | spend_inr |
| --- | --- | --- | --- |
| Che Street Food Kitchen 93 | CMP0161 | orders | 40783.67 |

## Q12: Top 10% advertisers/restaurants spend share

| top_10pct_spend_share_pct |
| --- |
| 19.26 |

## Q13: Week 21 vs. Week 20 GMV comparison

| w20_net_gmv | w21_net_gmv | wow_net_gmv_pct |
| --- | --- | --- |
| 17016980.0 | 16828897.0 | -1.11 |

## Q14: Distinct customer click-to-order overlap

| distinct_click_users | distinct_order_users | overlapping_users | overlap_pct_of_click_users |
| --- | --- | --- | --- |
| 183969 | 186228 | 158798 | 86.32 |

## Q15: Quick sanity check — city-level net GMV & spend summary

| city | orders | net_gmv_inr |
| --- | --- | --- |
| Jaipur | 96904 | 56149534.0 |
| Chennai | 94279 | 51991998.0 |
| Bengaluru | 91036 | 51612560.0 |
| Pune | 87751 | 51362424.0 |
| Ahmedabad | 93005 | 50952878.0 |
| Delhi | 87920 | 49264952.0 |
| Kolkata | 87483 | 47991937.0 |
| Hyderabad | 89421 | 46353231.0 |
| Mumbai | 84136 | 44833399.0 |
