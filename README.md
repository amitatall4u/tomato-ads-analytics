# Tomato Ads Analytics — Incrementality & Week-21 Dip Investigation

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
```

### 2. Run Analysis Pipeline
```cmd
python src\build_db.py
python src\incrementality.py
python src\week21_dip.py
```
**Outputs written:**
- `warehouse\tomato.duckdb` — Local DuckDB star schema
- `data\city_week_panel.csv` — Aggregated city × week panel
- `docs\parallel_trends.png` — M3 parallel trends chart
- `docs\week21_bridge.png` — M4 Chennai Week-21 bridge chart

### 3. Run FastAPI & Streamlit
```cmd
# Terminal 1: Read-only FastAPI server ([http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs))
uvicorn src.api:app --reload --port 8000

# Terminal 2: Streamlit dashboard
streamlit run app\dashboard.py
```

## Repository Structure (Key Files)
- `src/build_db.py` — Builds `warehouse/tomato.duckdb` with city normalization (`CITY_MAP`) and data quality checks.
- `src/incrementality.py` — Computes M3 DiD iROAS (**1.17x**, 95% CI: 0.66x–1.67x) vs. naive ROAS (**29.88x**) and exports `docs/parallel_trends.png`.
- `src/week21_dip.py` — Computes M4 Chennai Week-21 decomposition (**-2.34%** / **-₹45,066.75**) and exports `docs/week21_bridge.png`.
- `src/api.py` — FastAPI server exposing `/health` and read-only `POST /api/ask`.
- `app/dashboard.py` — Streamlit UI for exploring M3, M4, and restaurant views.
- `docs/` — `data_dictionary.md`, `ambiguity_log.md`, `parallel_trends.png`, and `week21_bridge.png`.