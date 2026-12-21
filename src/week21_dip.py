import argparse
import glob
import os
import sys
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

# ==========================================
# 1. CONFIGURATION (Matched to city_week_panel.csv)
# ==========================================
DEFAULT_DATA_PATH = os.path.join("data", "city_week_panel.csv")
OUTPUT_CHART = os.path.join("docs", "week21_bridge.png")

COL_WEEK = "week"
COL_WEEK_STR = "week_str"
COL_CITY = "city"
COL_ORDERS = "delivered_orders"
COL_GMV = "delivered_gmv"
COL_AD_SPEND = "ad_spend"
COL_SESSIONS = "sessions"         # optional (not present in city_week_panel.csv)
COL_AD_TRAFFIC = "ad_traffic"     # optional
COL_CTR = "ctr"                   # optional

TARGET_WEEK = 21
BASELINE_WEEKS = list(range(17, 21))  # prior 4 weeks (17..20)

CITY_ALIASES = {
    "bombay": "Mumbai",
    "calcutta": "Kolkata",
    "bangalore": "Bengaluru",
    "new delhi": "Delhi",
}

SLICE_COLS = [
    "platform",
    "app_version",
    "cuisine",
    "payment_method",
    "rain_mm",
    "is_festival",
    "cohort",
    "treated_it",
]


def resolve_data_path(cli_path: str | None) -> str:
    if cli_path:
        if not os.path.exists(cli_path):
            raise FileNotFoundError(f"Provided --data path does not exist: {cli_path}")
        return cli_path

    if os.path.exists(DEFAULT_DATA_PATH):
        return DEFAULT_DATA_PATH

    candidates = (
        sorted(glob.glob(os.path.join("data", "*.csv")))
        + sorted(glob.glob(os.path.join("data", "*.parquet")))
        + sorted(glob.glob("*.csv"))
        + sorted(glob.glob("*.parquet"))
    )
    if candidates:
        print(f"[Info] Default path missing; auto-selected: {candidates[0]}")
        return candidates[0]

    raise FileNotFoundError("No .csv or .parquet dataset found in data/ or project root.")


def load_dataset(path: str) -> pd.DataFrame:
    ext = os.path.splitext(path)[1].lower()
    if ext == ".parquet":
        df = pd.read_parquet(path)
    elif ext == ".csv":
        df = pd.read_csv(path)
    else:
        raise ValueError(f"Unsupported file extension '{ext}' for {path}")

    df = df.rename(columns={c: c.strip().lower() for c in df.columns})
    return df


def canonicalize_cities(series: pd.Series) -> pd.Series:
    cleaned = series.astype(str).str.strip()
    return cleaned.map(lambda val: CITY_ALIASES.get(val.lower(), val))


def extract_week_numbers(df: pd.DataFrame) -> pd.Series:
    # 1. Parse ISO calendar week first so dates like 2026-05-19 map to W21 (not day-of-month)
    parsed_dt = pd.to_datetime(df[COL_WEEK], errors="coerce")
    if parsed_dt.notna().any():
        iso_weeks = parsed_dt.dt.isocalendar().week.astype("Int64")
        if parsed_dt.isna().any():
            fallback_num = pd.to_numeric(df[COL_WEEK], errors="coerce").astype("Int64")
            iso_weeks = iso_weeks.fillna(fallback_num)
        return iso_weeks

    # 2. Fallback to numeric week column
    numeric = pd.to_numeric(df[COL_WEEK], errors="coerce")
    if numeric.notna().any():
        return numeric.astype("Int64")

    # 3. Fallback to week_str / string patterns (e.g., W21, 2026-W21)
    sources = [df[COL_WEEK].astype(str)]
    if COL_WEEK_STR in df.columns:
        sources.insert(0, df[COL_WEEK_STR].astype(str))

    for src in sources:
        extracted = src.str.extract(r"(?:^|[-_\s])W(\d{1,2})$", expand=False)
        parsed = pd.to_numeric(extracted, errors="coerce")
        if parsed.notna().any():
            return parsed.astype("Int64")

    return numeric.astype("Int64")


def summarize_metrics(frame: pd.DataFrame, divide_by: float = 1.0) -> pd.Series:
    has_sessions = COL_SESSIONS in frame.columns
    sessions = frame[COL_SESSIONS].sum() / divide_by if has_sessions else np.nan
    orders = frame[COL_ORDERS].sum() / divide_by if COL_ORDERS in frame.columns else 0.0
    gmv = frame[COL_GMV].sum() / divide_by if COL_GMV in frame.columns else 0.0
    aov = (gmv / orders) if orders > 0 else 0.0
    cvr = (orders / sessions) if (has_sessions and sessions and sessions > 0) else np.nan

    out = {
        "Sessions": sessions,
        "Orders": orders,
        "GMV": gmv,
        "CVR": cvr,
        "AOV": aov,
    }
    if COL_AD_SPEND in frame.columns:
        out["Ad_Spend"] = frame[COL_AD_SPEND].sum() / divide_by
    if COL_AD_TRAFFIC in frame.columns:
        out["Ad_Traffic"] = frame[COL_AD_TRAFFIC].sum() / divide_by
    if COL_CTR in frame.columns:
        out["CTR"] = frame[COL_CTR].mean()
    return pd.Series(out)


def main() -> None:
    parser = argparse.ArgumentParser(description="Week-21 GMV dip root-cause analysis.")
    parser.add_argument("--data", type=str, default=None, help="Path to input CSV or Parquet file.")
    parser.add_argument("--out", type=str, default=OUTPUT_CHART, help="Output path for bridge PNG.")
    parser.add_argument("--target-week", type=int, default=TARGET_WEEK, help="Target week number (default: 21).")
    args = parser.parse_args()

    data_path = resolve_data_path(args.data)
    df = load_dataset(data_path)

    required = [COL_WEEK, COL_CITY, COL_ORDERS, COL_GMV]
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise KeyError(f"Missing required columns {missing}. Available: {list(df.columns)}")

    df[COL_CITY] = canonicalize_cities(df[COL_CITY])
    df["_week_num"] = extract_week_numbers(df)

    # Audit table grain before filtering
    grain_counts = df.groupby([COL_CITY, "_week_num"], dropna=False).size()
    print(
        f"[Grain Check] Cities: {df[COL_CITY].nunique()} | "
        f"Max rows per (city, week): {grain_counts.max() if len(grain_counts) else 0}"
    )

    has_sessions = COL_SESSIONS in df.columns
    if not has_sessions:
        print(
            "[Note] 'sessions' is not in this dataset; decomposing GMV via "
            "delivered_orders x (delivered_gmv / delivered_orders) instead of Sessions x CVR x AOV."
        )

    available_weeks = sorted(df["_week_num"].dropna().unique().astype(int))
    if not available_weeks:
        raise ValueError(f"Could not parse any numeric weeks from '{COL_WEEK}' or '{COL_WEEK_STR}'.")

    print(f"[Info] Available ISO week numbers: {available_weeks}")

    target_wk = args.target_week if args.target_week in available_weeks else available_weeks[-1]
    base_wks = [w for w in BASELINE_WEEKS if w in available_weeks and w < target_wk]
    if not base_wks:
        base_wks = [w for w in available_weeks if w < target_wk][-4:]

    if not base_wks:
        raise ValueError(f"No prior baseline weeks found before target_wk={target_wk}.")

    print(f"[Info] Using target_wk={target_wk}, baseline_wks={base_wks}")

    df["period"] = np.where(
        df["_week_num"] == target_wk,
        "Week_21",
        np.where(df["_week_num"].isin(base_wks), "Baseline", "Other"),
    )
    df = df[df["period"].isin(["Baseline", "Week_21"])].copy()

    n_base_weeks = max(df.loc[df["period"] == "Baseline", "_week_num"].nunique(), 1)

    # ==========================================
    # 2. CITY-LEVEL GMV & AD SPEND SUMMARY
    # ==========================================
    city_rows = []
    for city, g in df.groupby(COL_CITY, dropna=False):
        base = summarize_metrics(g[g["period"] == "Baseline"], divide_by=n_base_weeks)
        w21 = summarize_metrics(g[g["period"] == "Week_21"], divide_by=1.0)
        gmv_diff = w21["GMV"] - base["GMV"]
        gmv_pct = (gmv_diff / base["GMV"] * 100) if base["GMV"] > 0 else 0.0

        row = {
            "city": city,
            "base_GMV": base["GMV"],
            "w21_GMV": w21["GMV"],
            "GMV_diff": gmv_diff,
            "GMV_pct": gmv_pct,
            "base_Orders": base["Orders"],
            "w21_Orders": w21["Orders"],
            "base_AOV": base["AOV"],
            "w21_AOV": w21["AOV"],
        }
        if "Ad_Spend" in base:
            row["base_Ad_Spend"] = base["Ad_Spend"]
            row["w21_Ad_Spend"] = w21["Ad_Spend"]
            row["Ad_Spend_%"] = (
                ((w21["Ad_Spend"] - base["Ad_Spend"]) / base["Ad_Spend"] * 100)
                if base["Ad_Spend"] > 0 else np.nan
            )
        if has_sessions:
            row["base_Sessions"] = base["Sessions"]
            row["w21_Sessions"] = w21["Sessions"]
            row["base_CVR"] = base["CVR"]
            row["w21_CVR"] = w21["CVR"]
        city_rows.append(row)

    city_summary = pd.DataFrame(city_rows).sort_values("GMV_pct")
    print(f"\n=== CITY-LEVEL WEEK {target_wk} VS BASELINE (PER-WEEK AVG) ===")
    print(city_summary.to_string(index=False))

    worst_row = city_summary.iloc[0]
    worst_city = worst_row["city"]
    print(
        f"\n>>> Sharpest Week-{target_wk} delta: {worst_city} "
        f"({worst_row['GMV_pct']:.2f}%, {worst_row['GMV_diff']:,.0f} INR)"
    )

    # ==========================================
    # 3. DIMENSION BREAKDOWNS FOR WORST CITY
    # ==========================================
    wc = df[df[COL_CITY] == worst_city].copy()
    print(f"\n=== DIMENSION BREAKDOWNS FOR {worst_city} ===")
    for col in SLICE_COLS:
        if col not in wc.columns:
            print(f"Skipping '{col}' (not found in dataset)")
            continue

        if col == "rain_mm":
            temp = wc.copy()
            temp["rain_bucket"] = pd.cut(
                pd.to_numeric(temp["rain_mm"], errors="coerce").fillna(0.0),
                bins=[-0.1, 0, 10, 30, 10000],
                labels=["No Rain (0mm)", "Light (0-10mm)", "Moderate (10-30mm)", "Heavy (>30mm)"],
            )
            grp_col = "rain_bucket"
        else:
            temp = wc
            grp_col = col

        rows = []
        for val, g in temp.groupby(grp_col, observed=False, dropna=False):
            b = summarize_metrics(g[g["period"] == "Baseline"], divide_by=n_base_weeks)
            w = summarize_metrics(g[g["period"] == "Week_21"], divide_by=1.0)
            diff = w["GMV"] - b["GMV"]
            pct = (diff / b["GMV"] * 100) if b["GMV"] > 0 else np.nan
            rows.append({
                col: val,
                "Base_GMV": round(b["GMV"], 0),
                "W21_GMV": round(w["GMV"], 0),
                "Delta_INR": round(diff, 0),
                "Delta_%": round(pct, 2) if pd.notna(pct) else np.nan,
                "Base_Orders": round(b["Orders"], 1),
                "W21_Orders": round(w["Orders"], 1),
            })
        dim_df = pd.DataFrame(rows).sort_values("Delta_INR")
        print(f"\n--- By {col} ---")
        print(dim_df.to_string(index=False))

    if "rain_mm" in wc.columns:
        rain_series = pd.to_numeric(wc["rain_mm"], errors="coerce")
        print(
            f"\n[Weather Check] Avg rain_mm — Baseline: {rain_series[wc['period'] == 'Baseline'].mean():.2f} "
            f"| Week {target_wk}: {rain_series[wc['period'] == 'Week_21'].mean():.2f}"
        )

    # ==========================================
    # 4. GMV BRIDGE (DECOMPOSITION + WATERFALL)
    # ==========================================
    base_wc = summarize_metrics(wc[wc["period"] == "Baseline"], divide_by=n_base_weeks)
    w21_wc = summarize_metrics(wc[wc["period"] == "Week_21"], divide_by=1.0)

    G0, G1 = base_wc["GMV"], w21_wc["GMV"]
    O0, O1 = base_wc["Orders"], w21_wc["Orders"]
    A0, A1 = base_wc["AOV"], w21_wc["AOV"]

    if has_sessions and pd.notna(base_wc["CVR"]) and pd.notna(w21_wc["CVR"]):
        S0, S1 = base_wc["Sessions"], w21_wc["Sessions"]
        C0, C1 = base_wc["CVR"], w21_wc["CVR"]
        eff_1 = (S1 - S0) * C0 * A0
        eff_2 = S1 * (C1 - C0) * A0
        eff_3 = S1 * C1 * (A1 - A0)
        bridge_labels = ["Baseline\nGMV", "Sessions\nEffect", "CVR\nEffect", "AOV\nEffect", f"Week {target_wk}\nGMV"]
    else:
        eff_1 = (O1 - O0) * A0
        eff_2 = O1 * (A1 - A0)
        eff_3 = G1 - (G0 + eff_1 + eff_2)
        bridge_labels = ["Baseline\nGMV", "Orders\nEffect", "AOV\nEffect", "Residual", f"Week {target_wk}\nGMV"]

    net_delta = G1 - G0
    lost_inr = max(0.0, G0 - G1)

    print("\n=== GMV BRIDGE SUMMARY (INR) ===")
    print(f"Baseline GMV (per wk): {G0:>14,.2f}")
    print(f"  {bridge_labels[1].replace(chr(10), ' '):<20} {eff_1:>14,.2f}")
    print(f"  {bridge_labels[2].replace(chr(10), ' '):<20} {eff_2:>14,.2f}")
    print(f"  {bridge_labels[3].replace(chr(10), ' '):<20} {eff_3:>14,.2f}")
    print(f"Week {target_wk} GMV:           {G1:>14,.2f}")
    print(f"Net GMV Delta:         {net_delta:>14,.2f}")
    print(f"Lost INR (if dip):     {lost_inr:>14,.2f}")

    step1 = G0 + eff_1
    step2 = step1 + eff_2
    step3 = step2 + eff_3

    effects = [eff_1, eff_2, eff_3]
    steps = [step1, step2, step3]

    bottoms = [0.0] + [min(prev, cur) for prev, cur in zip([G0, step1, step2], steps)] + [0.0]
    heights = [G0] + [abs(e) for e in effects] + [G1]
    values = [G0] + effects + [G1]
    colors = ["#4C78A8"] + ["#54A24B" if e >= 0 else "#E45756" for e in effects] + ["#4C78A8"]

    out_dir = os.path.dirname(args.out)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)

    fig, ax = plt.subplots(figsize=(9.5, 5.8))
    ax.bar(bridge_labels, heights, bottom=bottoms, color=colors, width=0.58, edgecolor="white")

    connectors = [(0, G0), (1, step1), (2, step2), (3, step3)]
    for idx, y_val in connectors:
        ax.plot([idx + 0.29, idx + 0.71], [y_val, y_val], color="#666666", linestyle=":", linewidth=1.2)

    top_ref = max(G0, step1, step2, step3, G1, 1.0)
    for i, (b, h, val) in enumerate(zip(bottoms, heights, values)):
        y_pos = b + h + (top_ref * 0.015)
        txt = f"₹{val:,.0f}" if i in (0, 4) else f"{val:+,.0f}"
        ax.text(i, y_pos, txt, ha="center", va="bottom", fontsize=9.5, fontweight="bold")

    ax.set_title(
        f"Week {target_wk} GMV Bridge — {worst_city} (Net Delta: ₹{net_delta:+,.0f})",
        fontsize=13,
        fontweight="bold",
        pad=15,
    )
    ax.set_ylabel("GMV (INR)")
    ax.set_ylim(0, top_ref * 1.18)
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    plt.tight_layout()
    plt.savefig(args.out, dpi=150)
    print(f"\nSaved bridge chart to: {args.out}")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"[Error] {exc}", file=sys.stderr)
        sys.exit(1)