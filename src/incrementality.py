from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import statsmodels.formula.api as smf

EARLY_CITIES = {"Bengaluru", "Hyderabad", "Pune", "Chennai"}
EARLY_LAUNCH = pd.Timestamp("2026-06-01")
LATE_LAUNCH = pd.Timestamp("2026-07-27")


def _find_col(df: pd.DataFrame, candidates: list[str]) -> str | None:
    lower_map = {c.lower().strip(): c for c in df.columns}
    for cand in candidates:
        key = cand.lower().strip()
        if key in lower_map:
            return lower_map[key]
    return None


def _read_csv_if_exists(path: Path) -> pd.DataFrame | None:
    return pd.read_csv(path) if path.exists() else None


def _attach_city_if_missing(df: pd.DataFrame, raw_dir: Path) -> pd.DataFrame:
    city_col = _find_col(df, ["city", "city_name", "market"])
    if city_col is not None:
        out = df.copy()
        out["city"] = out[city_col].astype(str).str.strip()
        return out

    restaurants = _read_csv_if_exists(raw_dir / "restaurants.csv")
    if restaurants is None:
        return df

    r_key = _find_col(df, ["restaurant_id", "rest_id", "merchant_id"])
    r_dim_key = _find_col(restaurants, ["restaurant_id", "rest_id", "merchant_id"])
    r_city = _find_col(restaurants, ["city", "city_name", "market"])
    if not (r_key and r_dim_key and r_city):
        return df

    mapping = (
        restaurants[[r_dim_key, r_city]]
        .dropna(subset=[r_dim_key, r_city])
        .drop_duplicates(subset=[r_dim_key])
        .rename(columns={r_dim_key: "_join_key", r_city: "city"})
    )
    mapping["_join_key"] = mapping["_join_key"].astype(str).str.strip()

    out = df.copy()
    out["_join_key"] = out[r_key].astype(str).str.strip()
    out = out.merge(mapping, on="_join_key", how="left").drop(columns=["_join_key"])
    if "city" in out.columns:
        out["city"] = out["city"].astype(str).str.strip()
    return out


def _coalesce_column(df: pd.DataFrame, target: str, default: float | int = 0.0) -> pd.DataFrame:
    out = df.copy()
    x_col = f"{target}_x"
    y_col = f"{target}_y"
    if x_col in out.columns or y_col in out.columns:
        s_y = pd.to_numeric(out[y_col], errors="coerce") if y_col in out.columns else None
        s_x = pd.to_numeric(out[x_col], errors="coerce") if x_col in out.columns else None
        if s_y is not None and s_x is not None:
            out[target] = s_y.fillna(s_x)
        elif s_y is not None:
            out[target] = s_y
        elif s_x is not None:
            out[target] = s_x
        out = out.drop(columns=[c for c in (x_col, y_col) if c in out.columns])
    if target not in out.columns:
        out[target] = default
    return out


def load_panel_inputs(raw_dir: Path) -> pd.DataFrame:
    orders_path = raw_dir / "orders.csv"
    if not orders_path.exists():
        raise FileNotFoundError(f"Missing orders file: {orders_path}")

    orders = pd.read_csv(orders_path)

    date_col = _find_col(orders, ["order_date", "date", "order_ts", "created_at", "ds"])
    if date_col is None:
        raise KeyError(f"No date column in {orders_path}: {list(orders.columns)}")
    orders["order_date"] = pd.to_datetime(orders[date_col], errors="coerce").dt.normalize()
    orders = orders.dropna(subset=["order_date"])

    # Filter to delivered rows if a status column is present
    status_col = _find_col(orders, ["status", "order_status", "delivery_status"])
    if status_col is not None:
        mask = orders[status_col].astype(str).str.lower().str.contains("deliver|complete|fulfilled")
        if mask.any():
            orders = orders.loc[mask].copy()

    orders = _attach_city_if_missing(orders, raw_dir)
    if "city" not in orders.columns or orders["city"].isna().all():
        raise KeyError(f"Could not resolve `city` in orders.csv or restaurants.csv: {list(orders.columns)}")

    orders_col = _find_col(orders, ["delivered_orders", "orders", "order_count"])
    if orders_col is not None:
        orders["delivered_orders"] = pd.to_numeric(orders[orders_col], errors="coerce").fillna(0.0)
    else:
        orders["delivered_orders"] = 1.0

    gmv_col = _find_col(
        orders,
        [
            "delivered_gmv",
            "gmv",
            "items_value_inr",
            "order_value",
            "gross_merchandise_value",
            "total_amount",
            "amount",
        ],
    )
    if gmv_col is None:
        raise KeyError(f"Could not find GMV column in orders.csv: {list(orders.columns)}")
    orders["delivered_gmv"] = pd.to_numeric(orders[gmv_col], errors="coerce").fillna(0.0)

    daily = (
        orders.groupby(["city", "order_date"], as_index=False)
        .agg(
            delivered_orders=("delivered_orders", "sum"),
            delivered_gmv=("delivered_gmv", "sum"),
        )
    )

    # Weather & festival controls from calendar.csv (or fallback columns on orders.csv)
    calendar = _read_csv_if_exists(raw_dir / "calendar.csv")
    attached_weather = False
    if calendar is not None:
        cal_date = _find_col(calendar, ["date", "order_date", "ds"])
        cal_rain = _find_col(calendar, ["rain_mm", "rainfall_mm", "precipitation_mm"])
        cal_fest = _find_col(calendar, ["is_festival", "festival", "is_holiday"])
        if cal_date is not None and (cal_rain or cal_fest):
            cal = calendar.copy()
            cal["order_date"] = pd.to_datetime(cal[cal_date], errors="coerce").dt.normalize()
            cal_city = _find_col(cal, ["city", "city_name", "market"])
            keep = ["order_date"] + ([cal_city] if cal_city else [])
            if cal_rain:
                keep.append(cal_rain)
            if cal_fest:
                keep.append(cal_fest)
            cal = cal[keep].dropna(subset=["order_date"])
            if cal_city:
                cal = cal.rename(columns={cal_city: "city"})
                cal["city"] = cal["city"].astype(str).str.strip()
                cal = cal.drop_duplicates(subset=["city", "order_date"])
                daily = daily.merge(cal, on=["city", "order_date"], how="left")
            else:
                cal = cal.drop_duplicates(subset=["order_date"])
                daily = daily.merge(cal, on="order_date", how="left")
            if cal_rain and cal_rain != "rain_mm":
                daily["rain_mm"] = daily[cal_rain]
            if cal_fest and cal_fest != "is_festival":
                daily["is_festival"] = daily[cal_fest]
            attached_weather = True

    if not attached_weather:
        rain_col = _find_col(orders, ["rain_mm", "rainfall_mm", "precipitation_mm"])
        fest_col = _find_col(orders, ["is_festival", "festival", "is_holiday"])
        agg_spec: dict[str, tuple[str, str]] = {}
        if rain_col:
            orders["_rain_num"] = pd.to_numeric(orders[rain_col], errors="coerce")
            agg_spec["rain_mm"] = ("_rain_num", "mean")
        if fest_col:
            orders["_fest_num"] = pd.to_numeric(orders[fest_col], errors="coerce")
            agg_spec["is_festival"] = ("_fest_num", "max")
        if agg_spec:
            extra = orders.groupby(["city", "order_date"], as_index=False).agg(**agg_spec)
            daily = daily.merge(extra, on=["city", "order_date"], how="left")

    daily = _coalesce_column(daily, "rain_mm", 0.0)
    daily = _coalesce_column(daily, "is_festival", 0)
    daily["rain_mm"] = pd.to_numeric(daily["rain_mm"], errors="coerce").fillna(0.0)
    daily["is_festival"] = pd.to_numeric(daily["is_festival"], errors="coerce").fillna(0).astype(int)

    # Ad spend from orders.csv or ad_clicks.csv (cost_inr + click_ts -> city via restaurants.csv)
    spend_col = _find_col(orders, ["ad_spend", "spend", "cost", "cost_inr"])
    if spend_col is not None:
        spend_daily = (
            orders.groupby(["city", "order_date"], as_index=False)[spend_col]
            .sum()
            .rename(columns={spend_col: "ad_spend"})
        )
        daily = daily.merge(spend_daily, on=["city", "order_date"], how="left")
    else:
        clicks = _read_csv_if_exists(raw_dir / "ad_clicks.csv")
        if clicks is not None:
            click_cost = _find_col(clicks, ["cost_inr", "ad_spend", "spend", "cost"])
            click_ts = _find_col(clicks, ["click_ts", "date", "order_date", "event_date", "ds"])
            if click_cost is not None and click_ts is not None:
                clicks_city = _attach_city_if_missing(clicks, raw_dir)
                if "city" in clicks_city.columns:
                    clicks_city["order_date"] = pd.to_datetime(
                        clicks_city[click_ts], errors="coerce"
                    ).dt.normalize()
                    clicks_city["ad_spend"] = pd.to_numeric(
                        clicks_city[click_cost], errors="coerce"
                    ).fillna(0.0)
                    spend_daily = (
                        clicks_city.dropna(subset=["city", "order_date"])
                        .groupby(["city", "order_date"], as_index=False)["ad_spend"]
                        .sum()
                    )
                    daily = daily.merge(spend_daily, on=["city", "order_date"], how="left")

    daily = _coalesce_column(daily, "ad_spend", 0.0)
    daily["ad_spend"] = pd.to_numeric(daily["ad_spend"], errors="coerce").fillna(0.0)
    return daily


def tag_cohorts(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out["cohort"] = np.where(out["city"].isin(EARLY_CITIES), "early", "late")
    out["launch_date"] = pd.to_datetime(
        np.where(out["cohort"] == "early", EARLY_LAUNCH, LATE_LAUNCH)
    )
    out["week"] = out["order_date"].dt.to_period("W-MON").dt.start_time
    out["post_early"] = (out["week"] >= EARLY_LAUNCH).astype(int)
    out["treated_it"] = (out["week"] >= out["launch_date"]).astype(int)
    return out


def aggregate_city_week(df: pd.DataFrame) -> pd.DataFrame:
    agg = (
        df.groupby(["city", "cohort", "launch_date", "week", "treated_it"], as_index=False)
        .agg(
            delivered_orders=("delivered_orders", "sum"),
            delivered_gmv=("delivered_gmv", "sum"),
            ad_spend=("ad_spend", "sum"),
            rain_mm=("rain_mm", "mean"),
            is_festival=("is_festival", "max"),
        )
        .sort_values(["city", "week"])
        .reset_index(drop=True)
    )
    agg["week_str"] = agg["week"].dt.strftime("%Y-%m-%d")
    return agg


def plot_parallel_trends(panel: pd.DataFrame, out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    pre = panel[panel["week"] < EARLY_LAUNCH]
    if pre.empty:
        print("[warn] No pre-launch weeks before 2026-06-01; skipping plot.")
        return

    trends = (
        pre.groupby(["week", "cohort"], as_index=False)["delivered_gmv"]
        .mean()
        .pivot(index="week", columns="cohort", values="delivered_gmv")
        .sort_index()
    )

    fig, ax = plt.subplots(figsize=(10, 5))
    for col in trends.columns:
        ax.plot(trends.index, trends[col], marker="o", label=f"{col.title()} cohort")

    ax.set_title("Pre-Launch Parallel Trends: Mean Weekly Delivered GMV")
    ax.set_xlabel("Week (Pre-2026-06-01)")
    ax.set_ylabel("Delivered GMV")
    ax.legend()
    ax.grid(True, linestyle="--", alpha=0.4)
    fig.tight_layout()
    fig.savefig(out_path, dpi=150)
    plt.close(fig)


def fit_did_and_iroas(panel: pd.DataFrame) -> dict[str, float]:
    controls = [c for c in ["rain_mm", "is_festival"] if panel[c].nunique(dropna=True) > 1]
    rhs = " + ".join(["treated_it", *controls, "C(city)", "C(week_str)"])

    gmv_model = smf.ols(f"delivered_gmv ~ {rhs}", data=panel).fit(
        cov_type="cluster", cov_kwds={"groups": panel["city"]}
    )
    coef_gmv = float(gmv_model.params["treated_it"])
    ci_low, ci_high = [float(x) for x in gmv_model.conf_int().loc["treated_it"]]

    orders_model = smf.ols(f"delivered_orders ~ {rhs}", data=panel).fit(
        cov_type="cluster", cov_kwds={"groups": panel["city"]}
    )
    coef_orders = float(orders_model.params["treated_it"])

    treated_mask = panel["treated_it"] == 1
    n_treated_cells = int(treated_mask.sum())
    treated_spend = float(panel.loc[treated_mask, "ad_spend"].sum())
    treated_gmv = float(panel.loc[treated_mask, "delivered_gmv"].sum())

    total_inc_gmv = coef_gmv * n_treated_cells
    total_inc_orders = coef_orders * n_treated_cells

    iroas = total_inc_gmv / treated_spend if treated_spend > 0 else np.nan
    iroas_ci_low = (ci_low * n_treated_cells) / treated_spend if treated_spend > 0 else np.nan
    iroas_ci_high = (ci_high * n_treated_cells) / treated_spend if treated_spend > 0 else np.nan
    naive_roas = treated_gmv / treated_spend if treated_spend > 0 else np.nan
    roas_gap = (
        float(naive_roas - iroas)
        if (np.isfinite(naive_roas) and np.isfinite(iroas))
        else np.nan
    )

    return {
        "did_gmv_per_city_week": coef_gmv,
        "did_gmv_ci95_low": ci_low,
        "did_gmv_ci95_high": ci_high,
        "did_orders_per_city_week": coef_orders,
        "incremental_gmv_total": total_inc_gmv,
        "incremental_orders_total": total_inc_orders,
        "treated_ad_spend": treated_spend,
        "iroas": float(iroas),
        "iroas_ci95_low": float(iroas_ci_low),
        "iroas_ci95_high": float(iroas_ci_high),
        "naive_roas": float(naive_roas),
        "roas_gap_naive_minus_iroas": roas_gap,
    }


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    raw_dir = root / "data" / "raw"
    panel_out = root / "data" / "city_week_panel.csv"
    plot_out = root / "docs" / "parallel_trends.png"

    daily = load_panel_inputs(raw_dir)
    tagged = tag_cohorts(daily)
    panel = aggregate_city_week(tagged)

    panel_out.parent.mkdir(parents=True, exist_ok=True)
    panel.to_csv(panel_out, index=False)

    plot_parallel_trends(panel, plot_out)
    metrics = fit_did_and_iroas(panel)

    print("=== M3 Incrementality Summary ===")
    for k, v in metrics.items():
        if isinstance(v, float) and not np.isfinite(v):
            print(f"{k}: NaN")
        elif isinstance(v, float):
            print(f"{k}: {v:,.4f}")
        else:
            print(f"{k}: {v}")
    print(f"Saved plot: {plot_out}")


if __name__ == "__main__":
    main()