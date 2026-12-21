# Data Dictionary - tomato-ads-analytics

| Column | Primary Table(s) | Type (DuckDB) | Definition & Grain Notes |
| --- | --- | --- | --- |
| restaurant_id | fct_orders, dim_restaurants (and join keys) | VARCHAR / BIGINT | Unique restaurant identifier; required for same-restaurant attribution and joins. |
| status | fct_orders | VARCHAR | Order lifecycle state (e.g., delivered, cancelled, refunded, pending). Locked to delivered for GMV/CVR. |
| items_value_inr | fct_orders | DOUBLE / DECIMAL | Gross merchandise value of items before discounts and fees (INR). |
| discount_inr | fct_orders | DOUBLE / DECIMAL | Promo/discount amount subtracted from items_value_inr to get net GMV (INR). |
| impressions | fct_impressions | BIGINT | Total ad impressions served; denominator for CTR. |
| viewable_impressions | fct_impressions | BIGINT | Viewable impressions subset; documented separately, never blended into CTR. |
| clicks | fct_clicks | BIGINT | Recorded ad clicks; numerator for CTR and denominator for 7-day post-click CVR. |
| cost_inr | fct_clicks / campaign spend table | DOUBLE / DECIMAL | Ad spend in INR; denominator for Naive ROAS and treated spend for iROAS. |
