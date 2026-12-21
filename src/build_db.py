from pathlib import Path
import duckdb
import pandas as pd

RAW = Path("data/raw")
DB_PATH = Path("warehouse/tomato.duckdb")

CITY_MAP = {
    "Bangalore": "Bengaluru",
    "Bombay": "Mumbai",
    "Calcutta": "Kolkata",
    "New Delhi": "Delhi",
}


def norm_city(s: pd.Series) -> pd.Series:
    return s.astype(str).str.strip().replace(CITY_MAP)


def main() -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(DB_PATH))

    restaurants = pd.read_csv(RAW / "restaurants.csv")
    restaurants["city"] = norm_city(restaurants["city"])

    calendar = pd.read_csv(RAW / "calendar.csv")
    calendar["city"] = norm_city(calendar["city"])
    calendar["date"] = pd.to_datetime(calendar["date"]).dt.date

    sessions = pd.read_csv(RAW / "sessions.csv")
    sessions["city"] = norm_city(sessions["city"])
    sessions["date"] = pd.to_datetime(sessions["date"]).dt.date

    campaigns = pd.read_csv(RAW / "campaigns.csv")
    campaigns["start_date"] = pd.to_datetime(campaigns["start_date"]).dt.date
    campaigns["end_date"] = pd.to_datetime(campaigns["end_date"]).dt.date

    impressions = pd.read_csv(RAW / "ad_impressions.csv")
    impressions["date"] = pd.to_datetime(impressions["date"]).dt.date

    clicks = pd.read_csv(RAW / "ad_clicks.csv")
    clicks["click_ts"] = pd.to_datetime(clicks["click_ts"])
    clicks["click_date"] = clicks["click_ts"].dt.date

    orders = pd.read_csv(RAW / "orders.csv")
    orders = orders.sort_values("order_ts").drop_duplicates(subset=["order_id"], keep="last")
    orders["city"] = norm_city(orders["city"])
    orders["order_ts"] = pd.to_datetime(orders["order_ts"])
    orders["order_date"] = orders["order_ts"].dt.date
    orders["gross_gmv_inr"] = orders["items_value_inr"].fillna(0)
    orders["net_gmv_inr"] = (
        orders["items_value_inr"].fillna(0) - orders["discount_inr"].fillna(0)
    ).clip(lower=0)

    tables = [
        ("dim_restaurants", restaurants),
        ("dim_calendar", calendar),
        ("dim_campaigns", campaigns),
        ("fct_sessions", sessions),
        ("fct_impressions", impressions),
        ("fct_clicks", clicks),
        ("fct_orders", orders),
    ]
    for name, df in tables:
        con.register("tmp_df", df)
        con.execute(f"CREATE OR REPLACE TABLE {name} AS SELECT * FROM tmp_df")

    checks = {
        "orders_pk_unique": "SELECT COUNT(*) - COUNT(DISTINCT order_id) FROM fct_orders",
        "clicks_pk_unique": "SELECT COUNT(*) - COUNT(DISTINCT click_id) FROM fct_clicks",
        "restaurants_pk_unique": "SELECT COUNT(*) - COUNT(DISTINCT restaurant_id) FROM dim_restaurants",
        "orders_null_id": "SELECT COUNT(*) FROM fct_orders WHERE order_id IS NULL OR restaurant_id IS NULL",
        "orders_fk_restaurant": (
            "SELECT COUNT(*) FROM fct_orders o "
            "LEFT JOIN dim_restaurants r USING (restaurant_id) "
            "WHERE r.restaurant_id IS NULL"
        ),
        "clicks_fk_campaign": (
            "SELECT COUNT(*) FROM fct_clicks c "
            "LEFT JOIN dim_campaigns p USING (campaign_id) "
            "WHERE p.campaign_id IS NULL"
        ),
    }
    for label, q in checks.items():
        bad = con.execute(q).fetchone()[0]
        status = "PASS" if bad == 0 else f"FAIL ({bad})"
        print(f"[TEST] {label}: {status}")
        if bad != 0:
            raise RuntimeError(f"Failed test: {label}")

    con.close()


if __name__ == "__main__":
    main()