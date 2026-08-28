# 🍁 Canada Major Projects Intelligence & Economic Impact Platform

An interactive, end-to-end intelligence web application built in **Python** and **Streamlit** to ingest, categorize, spatially visualize, and quantify the macroeconomic impacts of Canada's major capital development projects.

---

## 🌟 Key Capabilities

1. **Open Data Ingestion & Cleaning:**
   * Ingests and standardizes data from Natural Resources Canada (NRCan) Major Projects Inventory and the Impact Assessment Agency of Canada (IAAC) Registry.
   * Handles schema normalization, coordinate verification with provincial centroid fallbacks, date ranges, and dirty CAPEX string parsing (ranges, billions, undisclosed markers).

2. **Deterministic Proponent Classification Engine:**
   * 4-tier classification hierarchy tagging project proponents as:
     * 🏛️ **Public** (Federal/Provincial/Municipal Crown Corporations, Public Utilities, Transit Agencies).
     * 🏢 **Private** (Publicly traded corporations, private operators, joint ventures).
     * 🤝 **Public-Private Partnerships (P3) & Indigenous Equity Partnerships** (First Nation development corps, P3 consortia).
   * Backed by a curated seed dictionary of 400+ Canadian entities and compiled regex heuristic rules.

3. **Quantitative Econometric Impact Modeling Engine:**
   * Grounded directly in **Statistics Canada Input-Output (I-O) National and Provincial Multipliers (Table 36-10-0013-01 / Supply-Use Tables)**.
   * Translates project CAPEX into:
     * **Direct, Indirect, and Induced GDP** ($M CAD).
     * **Direct, Indirect, and Induced Full-Time Equivalent (FTE) Job-Years**.
     * **Federal and Provincial Tax Receipts** ($M CAD).
   * Supports multi-year capital disbursement profiles: **Beta(2, 2) Construction S-Curves** and **Uniform Distributions**.

4. **Geospatial & Visual Analytics Frontend:**
   * **PyDeck Interactive Map:** 2D/3D project marker layers scaled by $\sqrt{\text{CAPEX}}$, color-coded by proponent type, with capital density hexagon grids and rich HTML tooltips.
   * **Plotly Visual Analytics:** Macroeconomic waterfalls, regional comparisons, sector allocations, ownership dynamics, and multi-year construction timelines.
   * **Data Export Center:** One-click downloads of filtered project datasets in **CSV** and **GeoJSON (GIS-ready)** formats.

---

## 📁 Repository Structure

```
Major Projects in Canada/
├── .streamlit/
│   └── config.toml                  # Streamlit theme and server settings
├── data/
│   ├── raw/                         # Raw input datasets (NRCan MPI dataset)
│   │   └── nrcan_major_projects.csv
│   ├── lookups/                     # Classification & mapping crosswalks
│   │   ├── proponent_dictionary.json# Curated Canadian entity dictionary (400+ entities)
│   │   ├── proponent_patterns.yaml  # Regex rules for Public, Private, P3/Indigenous
│   │   └── naics_ioic_crosswalk.csv # NRCan sector to StatCan IOIC/NAICS crosswalk
│   └── multipliers/                 # StatCan I-O multiplier tables
│       ├── statcan_io_multipliers_provincial.csv
│       └── statcan_io_multipliers_national.csv
├── src/
│   ├── config.py                    # Constants, provincial metadata, color palettes
│   ├── pipeline/                    # Ingestion, cleaning, and classification
│   │   ├── ingestion.py             # CSV/XLSX reader with column aliasing
│   │   ├── cleaner.py               # Schema normalization and CAPEX/date parsing
│   │   └── classifier.py            # 4-tier proponent classification engine
│   ├── models/                      # Econometric calculation engine
│   │   ├── schema.py                # Pydantic data contracts
│   │   ├── io_multipliers.py        # Multiplier loader and fallback resolver
│   │   └── economic_engine.py       # GDP, FTEs, Taxes, and S-Curve engine
│   ├── components/                  # Streamlit UI modules
│   │   ├── kpi_cards.py             # Top scorecard metrics
│   │   ├── filters.py               # Reactive sidebar controls
│   │   ├── map_deck.py              # PyDeck 3D/2D layered geospatial map
│   │   ├── charts.py                # Plotly econometric footprint charts
│   │   └── tables.py                # Searchable registry & CSV/GeoJSON export
│   └── utils/
│       ├── geo_utils.py             # Coordinate verification & centroid fallbacks
│       └── formatting.py            # Currency, jobs, and number formatting
├── tests/                           # Pytest test suite (100% pass rate)
│   ├── conftest.py
│   ├── test_cleaner.py
│   ├── test_classifier.py
│   ├── test_economic_engine.py
│   ├── test_geo_utils.py
│   └── test_integration.py
├── app.py                           # Main Streamlit dashboard application
├── pyproject.toml                   # Build config & test settings
├── requirements.txt                 # Pinned dependencies
└── README.md                        # Project documentation
```

---

## 🚀 Quickstart & Local Installation

### Prerequisites
* Python 3.11+

### Installation Steps

1. **Clone the repository:**
   ```bash
   git clone https://github.com/your-org/canada-major-projects-intelligence.git
   cd "canada-major-projects-intelligence"
   ```

2. **Create and activate a virtual environment:**
   ```bash
   python -m venv .venv
   # On Windows:
   .venv\Scripts\activate
   # On macOS/Linux:
   source .venv/bin/activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Run test suite:**
   ```bash
   pytest -v tests/
   ```

5. **Launch the Streamlit web application:**
   ```bash
   streamlit run app.py
   ```
   Open your browser at `http://localhost:8501`.

---

## 📊 Econometric Multipliers Methodology

Macroeconomic footprints are computed using the **Statistics Canada Input-Output Model Framework**:

$$\text{Total GDP} = \text{CAPEX} \times \left( M^{\text{GDP}}_{\text{Direct}}(s, p) + M^{\text{GDP}}_{\text{Indirect}}(s, p) + M^{\text{GDP}}_{\text{Induced}}(s, p) \right)$$

$$\text{Total Employment} = \text{CAPEX} \times \left( M^{\text{Jobs}}_{\text{Direct}}(s, p) + M^{\text{Jobs}}_{\text{Indirect}}(s, p) + M^{\text{Jobs}}_{\text{Induced}}(s, p) \right)$$

$$\text{Total Tax Receipts} = \text{CAPEX} \times \left( M^{\text{Tax}}_{\text{Federal}}(s, p) + M^{\text{Tax}}_{\text{Provincial}}(s, p) \right)$$

Where $s$ is the sector/IOIC classification and $p$ is the province/territory. Multi-year construction expenditures follow a $\text{Beta}(2, 2)$ S-curve:

$$w(t) = 3\left(\frac{t}{T}\right)^2 - 2\left(\frac{t}{T}\right)^3 - \left[3\left(\frac{t-1}{T}\right)^2 - 2\left(\frac{t-1}{T}\right)^3\right]$$

---

## 🔄 Automated Data Updates & Windows Scheduler

### 1. Manual / On-Demand Sync
* **From Streamlit:** Click **"🔄 Sync & Refresh Live Data"** in the sidebar.
* **From Command Line:**
  ```bash
  python scripts/update_projects_pipeline.py
  # Or on PowerShell:
  .\scripts\run_update.ps1
  ```

### 2. Set Up Automatic Recurring Updates on Windows Laptop
You can configure Windows Task Scheduler to automatically update the project inventory in the background:

```powershell
# In PowerShell (run once to set up weekly sync every Monday at 9:00 AM)
powershell -ExecutionPolicy Bypass -File .\scripts\setup_windows_scheduler.ps1

# Or customize frequency and time:
powershell -ExecutionPolicy Bypass -File .\scripts\setup_windows_scheduler.ps1 -Frequency Daily -Time "08:00AM"
```

Execution logs and JSON delta summary reports are automatically written to:
* `logs/update_pipeline.log`
* `logs/latest_update_summary.json`

To remove the scheduled task at any time:
```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\remove_windows_scheduler.ps1
```

---

## 📄 License
This project is licensed under the Apache 2.0 Open Source License.
