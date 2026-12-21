# Data Dictionary - tomato-ads-analytics

## Tables & Grain

| Table | Grain (1 row =) | Primary Key | Foreign Keys | Notes |
| :--- | :--- | :--- | :--- | :--- |
| `dim_restaurants` | One restaurant | `restaurant_id` | *(confirm from DESCRIBE)* | Referenced in column notes; verify presence in DuckDB |
| `dim_campaigns` | One ad campaign | `campaign_id` | `restaurant_id` | Confirmed columns: `start_date`, `end_date`, `cpc_bid_inr`, `daily_budget_inr`, `objective` |
| `fct_impressions` | One ad impression | *(confirm from DESCRIBE)* | *(confirm from DESCRIBE)* | Referenced for `impressions` and `viewable_impressions` |
| `fct_clicks` | One ad click | `click_id` | `restaurant_id`, `customer_id`, `campaign_id` | Confirmed columns: `click_ts`, `cost_inr`, `platform`, `click_date` |
| `fct_orders` | One order | *(confirm from DESCRIBE)* | *(confirm from DESCRIBE)* | Referenced for `status`, `items_value_inr`, `discount_inr` |
| *(any remaining `SHOW TABLES` entries)* | *(1 row meaning)* | *(PK)* | *(FKs)* | Add every table returned by `SHOW TABLES` |

## Column Definitions

| Column | Primary Table(s) | Type (DuckDB) | Definition & Grain Notes |
| :--- | :--- | :--- | :--- |
| `restaurant_id` | `fct_orders`, `dim_restaurants`, `fct_clicks`, `dim_campaigns` | `VARCHAR` / `BIGINT` (verify join type match) | Unique restaurant identifier; required for same-restaurant attribution and joins. |
| `status` | `fct_orders` | `VARCHAR` | Order lifecycle state (e.g., delivered, cancelled, refunded, pending). Locked to delivered for GMV/CVR. |
| `items_value_inr` | `fct_orders` | `DOUBLE` / `DECIMAL` | Gross merchandise value of items before discounts and fees (INR). |
| `discount_inr` | `fct_orders` | `DOUBLE` / `DECIMAL` | Promo/discount amount subtracted from `items_value_inr` to get net GMV (INR). |
| `impressions` | `fct_impressions` | `BIGINT` | Total ad impressions served; denominator for CTR. |
| `viewable_impressions` | `fct_impressions` | `BIGINT` | Viewable impressions subset; documented separately, never blended into CTR. |
| `clicks` | `fct_clicks` | `BIGINT` | Recorded ad clicks; numerator for CTR and denominator for 7-day post-click CVR. |
| `cost_inr` | `fct_clicks` / campaign spend table | `DOUBLE` / `DECIMAL` | Ad spend in INR; denominator for Naive ROAS and treated spend for iROAS. |

## City-Alias Rules

- **Normalization:** *(Verify in `src/build_db.py` / `sql/` — e.g., trim whitespace, lowercase, remove punctuation/state suffixes.)*
- **Canonical mapping:** *(List exact `alias -> canonical_city` rules from `src/build_db.py` / `sql/`, or note the exact file and line number where the mapping lives.)*
- **Fallback / Unmapped:** *(Document exact handling for `NULL`, empty strings, and unseen city values—e.g., map to `unknown` and record in `docs/ambiguity_log.md`.)*