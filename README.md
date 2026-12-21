# Tomato Ads Analytics — Incrementality & Week-21 Dip Investigation

## CFO Memo (1-Page Executive Summary)

**To:** Chief Financial Officer, Tomato  
**From:** Analytics Team (`tomato-ads-analytics`)  
**Date:** December 22, 2026  
**Subject:** Boost Ads Budget Decision — M3 Incrementality & M4 Week-21 Review  

### Bottom Line
**Do not scale Boost ad budgets on platform-reported (naive) ROAS.** Last-click reporting shows **29.88x ROAS**, but city-clustered Difference-in-Differences (DiD) estimates true **incremental ROAS (iROAS) at 1.17x** (95% CI: **0.66x–1.67x**). Because the lower confidence bound sits below **1.0x**, incremental returns are uncertain and may be margin-negative once contribution margin, discounts, and delivery costs are included.

### Verified Metrics Snapshot

| Metric | Value | Decision Meaning |
|---|---|---|
| **Naive ROAS** | **29.88x** | Overstates impact by crediting baseline organic demand |
| **DiD Incremental ROAS (M3)** | **1.17x** (95% CI: **0.66x–1.67x**) | Barely above gross revenue breakeven; wide uncertainty |
| **Incremental GMV** | **₹9,063,970.67** | Estimated lift across early-launch treated city-weeks |
| **Incremental Orders** | **15,963.99** | Estimated lift in delivered orders |
| **Treated Ad Spend** | **₹7,767,306.27** | Total spend over the treated window |
| **Chennai Week-21 Dip (M4)** | **-2.34% (-₹45,066.75)** | Orders effect: **-₹36,614.53**; AOV effect: **-₹8,452.22** |
| **Weather Signal (Chennai W21)** | **rain_mm: 0.44 → 0.00** | Dry week—weather does **not** explain the drop |

### Operational & Data Gaps
- **Week-21 Anomaly:** Chennai's dip is primarily an order-volume issue (~81% of the delta) rather than a weather shock.
- **Telemetry Blind Spot:** `city_week_panel.csv` lacks `sessions`, `ctr`, `platform`, `app_version`, `cuisine`, and `payment_method`, preventing deeper funnel and mix attribution.

### Recommended Actions
1. **Hold spend flat** across cities until campaigns clear contribution-margin hurdles.
2. **Run controlled geo-holdouts** to tighten the **0.66x–1.67x** confidence interval before Q1 scaling.
3. **Standardize on iROAS** in leadership reviews and use the live dashboard for Ads vs. Restaurant checks.
4. **Backfill funnel columns** in the warehouse/panel to diagnose future regional dips faster.

---

## Problem Statement & Key Findings
- **Problem:** Naive last-click/platform attribution overstates ad performance by crediting baseline organic demand, making it difficult to decide whether to scale or cap ad spend across cities.
- **Attribution Gap (M3):** Difference-in-Differences (DiD) estimates an **incremental ROAS of 1.17x** (95% CI: 0.66x–1.67x) versus a **naive ROAS of 29.88x**.
  - Incremental GMV: **₹9,063,970.67** | Incremental orders: **15,963.99** | Treated spend: **₹7,767,306.27**
  - **Action:** Treat naive ROAS as an upper bound only; evaluate campaign scaling against the 1.17x iROAS confidence interval rather than platform-reported returns.
- **Regional Anomaly (M4):** **Chennai Week-21** showed the sharpest delta at **-2.34%** (**-₹45,066.75** vs. baseline weeks 17–20), driven by **-₹36,614.53** orders effect and **-₹8,452.22** AOV effect. Average `rain_mm` fell from `0.44` to `0.00`, ruling out weather as the cause.
  - **Action / Gap:** Audit non-weather funnel drivers (currently missing columns: `sessions`, `ctr`, `platform`, `app_version`, `cuisine`, `payment_method`) before adjusting regional budgets.

## Artifacts & Live App
- **Live Dashboard:** [Streamlit Dashboard](https://tomato-ads-analytics-vl92c74ycdw6qbqg3cmuwn.streamlit.app/)
- **Data Dictionary:** [docs/data_dictionary.md](docs/data_dictionary.md)
- **Ambiguity Log:** [docs/ambiguity_log.md](docs/ambiguity_log.md)
- **Parallel Trends Chart:** ![Parallel Trends](docs/parallel_trends.png)
- **Week-21 Bridge Chart:** ![Week-21 Bridge](docs/week21_bridge.png)

## Local Setup & Run Instructions (Windows CMD)

### 1. Activate Virtual Environment
```cmd
venv\Scripts\activate
pip install -r requirements.txt