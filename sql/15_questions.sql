-- Q01: Totals (restaurants, campaigns, sessions, impressions, clicks, orders, gross/net GMV, spend)
SELECT
    (SELECT COUNT(*) FROM dim_restaurants) AS restaurants,
    (SELECT COUNT(*) FROM dim_campaigns) AS campaigns,
    (SELECT COALESCE(SUM(sessions), 0) FROM fct_sessions) AS sessions,
    (SELECT COALESCE(SUM(impressions), 0) FROM fct_impressions) AS impressions,
    (SELECT COUNT(*) FROM fct_clicks) AS clicks,
    (SELECT COUNT(*) FROM fct_orders) AS orders,
    (SELECT ROUND(COALESCE(SUM(gross_gmv_inr), 0), 2) FROM fct_orders) AS gross_gmv_inr,
    (SELECT ROUND(COALESCE(SUM(net_gmv_inr), 0), 2) FROM fct_orders) AS net_gmv_inr,
    (SELECT ROUND(COALESCE(SUM(cost_inr), 0), 2) FROM fct_clicks) AS total_spend_inr;

-- Q02: Active Boost restaurants (distinct restaurants with impressions or clicks)
SELECT COUNT(DISTINCT restaurant_id) AS active_boost_restaurants
FROM (
    SELECT cam.restaurant_id
    FROM fct_impressions imp
    JOIN dim_campaigns cam USING (campaign_id)
    WHERE cam.restaurant_id IS NOT NULL
    UNION
    SELECT clk.restaurant_id
    FROM fct_clicks clk
    WHERE clk.restaurant_id IS NOT NULL
) active_rest;

-- Q03: Overall CTR (clicks / impressions)
SELECT
    (SELECT COUNT(*) FROM fct_clicks) AS clicks,
    (SELECT COALESCE(SUM(impressions), 0) FROM fct_impressions) AS impressions,
    ROUND(
        100.0 * (SELECT COUNT(*) FROM fct_clicks) / NULLIF((SELECT SUM(impressions) FROM fct_impressions), 0),
        4
    ) AS ctr_pct;

-- Q04: Click-to-order share (orders / clicks)
SELECT
    (SELECT COUNT(*) FROM fct_orders) AS orders,
    (SELECT COUNT(*) FROM fct_clicks) AS clicks,
    ROUND(
        100.0 * (SELECT COUNT(*) FROM fct_orders) / NULLIF((SELECT COUNT(*) FROM fct_clicks), 0),
        4
    ) AS click_to_order_pct;

-- Q05: Total ad spend (INR)
SELECT ROUND(COALESCE(SUM(cost_inr), 0), 2) AS total_spend_inr
FROM fct_clicks;

-- Q06: Naive ROAS (gross GMV / ad spend and net GMV / ad spend)
SELECT
    ROUND((SELECT COALESCE(SUM(gross_gmv_inr), 0) FROM fct_orders) / NULLIF((SELECT SUM(cost_inr) FROM fct_clicks), 0), 4) AS naive_roas_gross,
    ROUND((SELECT COALESCE(SUM(net_gmv_inr), 0) FROM fct_orders) / NULLIF((SELECT SUM(cost_inr) FROM fct_clicks), 0), 4) AS naive_roas_net;

-- Q07: Top city and top cuisine by net GMV
WITH city_gmv AS (
    SELECT r.city, SUM(o.net_gmv_inr) AS net_gmv_inr
    FROM fct_orders o
    JOIN dim_restaurants r USING (restaurant_id)
    GROUP BY 1
    ORDER BY 2 DESC
    LIMIT 1
),
cuisine_gmv AS (
    SELECT r.cuisine, SUM(o.net_gmv_inr) AS net_gmv_inr
    FROM fct_orders o
    JOIN dim_restaurants r USING (restaurant_id)
    GROUP BY 1
    ORDER BY 2 DESC
    LIMIT 1
)
SELECT
    (SELECT city FROM city_gmv) AS top_city,
    ROUND((SELECT net_gmv_inr FROM city_gmv), 2) AS top_city_net_gmv,
    (SELECT cuisine FROM cuisine_gmv) AS top_cuisine,
    ROUND((SELECT net_gmv_inr FROM cuisine_gmv), 2) AS top_cuisine_net_gmv;

-- Q08: Post-launch AOV (avg gross_gmv_inr and net_gmv_inr on non-cancelled orders)
SELECT
    COUNT(*) AS valid_orders,
    ROUND(AVG(gross_gmv_inr), 2) AS avg_gross_aov_inr,
    ROUND(AVG(net_gmv_inr), 2) AS avg_net_aov_inr
FROM fct_orders
WHERE COALESCE(UPPER(status), '') NOT IN ('CANCELLED', 'CANCELED', 'FAILED', 'PAYMENT_FAILED');

-- Q09: Kolkata lowest week by net GMV
WITH weekly_kolkata AS (
    SELECT
        STRFTIME(CAST(COALESCE(o.order_date, CAST(o.order_ts AS DATE)) AS DATE), '%G-W%V') AS iso_week,
        CAST(DATE_TRUNC('week', CAST(COALESCE(o.order_date, CAST(o.order_ts AS DATE)) AS DATE)) AS DATE) AS week_start,
        SUM(o.net_gmv_inr) AS kolkata_net_gmv_inr
    FROM fct_orders o
    JOIN dim_restaurants r USING (restaurant_id)
    WHERE r.city = 'Kolkata'
    GROUP BY 1, 2
)
SELECT
    iso_week,
    week_start,
    ROUND(kolkata_net_gmv_inr, 2) AS kolkata_net_gmv_inr
FROM weekly_kolkata
ORDER BY kolkata_net_gmv_inr ASC
LIMIT 1;

-- Q10: Cancelled and payment-failed order shares
SELECT
    COUNT(*) AS total_orders,
    ROUND(100.0 * SUM(CASE WHEN UPPER(COALESCE(status, '')) LIKE '%CANCEL%' THEN 1 ELSE 0 END) / NULLIF(COUNT(*), 0), 2) AS cancelled_share_pct,
    ROUND(100.0 * SUM(CASE WHEN UPPER(COALESCE(status, '')) LIKE '%FAIL%' OR UPPER(COALESCE(status, '')) LIKE '%PAYMENT%' THEN 1 ELSE 0 END) / NULLIF(COUNT(*), 0), 2) AS payment_failed_share_pct
FROM fct_orders;

-- Q11: Top advertiser by spend
SELECT
    COALESCE(r.name, CAST(cam.restaurant_id AS VARCHAR), CAST(c.campaign_id AS VARCHAR)) AS advertiser,
    c.campaign_id,
    cam.objective,
    ROUND(SUM(c.cost_inr), 2) AS spend_inr
FROM fct_clicks c
LEFT JOIN dim_campaigns cam USING (campaign_id)
LEFT JOIN dim_restaurants r ON r.restaurant_id = COALESCE(cam.restaurant_id, c.restaurant_id)
GROUP BY 1, 2, 3
ORDER BY spend_inr DESC
LIMIT 1;

-- Q12: Top 10% advertisers/restaurants spend share
WITH spend_by_entity AS (
    SELECT
        restaurant_id,
        SUM(cost_inr) AS spend_inr,
        PERCENT_RANK() OVER (ORDER BY SUM(cost_inr)) AS prnk
    FROM fct_clicks
    GROUP BY 1
)
SELECT
    ROUND(100.0 * SUM(CASE WHEN prnk >= 0.90 THEN spend_inr ELSE 0 END) / NULLIF(SUM(spend_inr), 0), 2) AS top_10pct_spend_share_pct
FROM spend_by_entity;

-- Q13: Week 21 vs. Week 20 GMV comparison
WITH weekly AS (
    SELECT
        CAST(STRFTIME(CAST(COALESCE(order_date, CAST(order_ts AS DATE)) AS DATE), '%V') AS INTEGER) AS week_num,
        SUM(gross_gmv_inr) AS gross_gmv,
        SUM(net_gmv_inr) AS net_gmv
    FROM fct_orders
    GROUP BY 1
)
SELECT
    MAX(CASE WHEN week_num = 20 THEN ROUND(net_gmv, 2) END) AS w20_net_gmv,
    MAX(CASE WHEN week_num = 21 THEN ROUND(net_gmv, 2) END) AS w21_net_gmv,
    ROUND(
        100.0 * (
            MAX(CASE WHEN week_num = 21 THEN net_gmv END) - MAX(CASE WHEN week_num = 20 THEN net_gmv END)
        ) / NULLIF(MAX(CASE WHEN week_num = 20 THEN net_gmv END), 0),
        2
    ) AS wow_net_gmv_pct
FROM weekly;

-- Q14: Distinct customer click-to-order overlap
WITH click_users AS (
    SELECT DISTINCT customer_id FROM fct_clicks WHERE customer_id IS NOT NULL
),
order_users AS (
    SELECT DISTINCT customer_id FROM fct_orders WHERE customer_id IS NOT NULL
)
SELECT
    (SELECT COUNT(*) FROM click_users) AS distinct_click_users,
    (SELECT COUNT(*) FROM order_users) AS distinct_order_users,
    (SELECT COUNT(*) FROM click_users JOIN order_users USING (customer_id)) AS overlapping_users,
    ROUND(
        100.0 * (SELECT COUNT(*) FROM click_users JOIN order_users USING (customer_id))
        / NULLIF((SELECT COUNT(*) FROM click_users), 0),
        2
    ) AS overlap_pct_of_click_users;

-- Q15: Quick sanity check — city-level net GMV & spend summary
SELECT
    r.city,
    COUNT(DISTINCT o.order_id) AS orders,
    ROUND(SUM(o.net_gmv_inr), 2) AS net_gmv_inr
FROM fct_orders o
JOIN dim_restaurants r USING (restaurant_id)
GROUP BY 1
ORDER BY 3 DESC;