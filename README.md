# Zippto Night Owl Analytics

**A data-driven investigation into the demand, unit economics and profitability of midnight-to-4 AM grocery delivery.**

## Public Competition Demo

The public Streamlit dashboard uses an aggregated deployment dataset. It does not require or publish raw order-level, customer-level, rider-level or store-level transaction records.

- Dashboard entry point: `dashboard/public_app.py`
- Public data directory: `data/dashboard_public/`
- Dashboard dependencies: `dashboard/requirements.txt`
- Live demo: Add the Streamlit Community Cloud URL here after deployment.

Demand and service metrics support date-range and city filters. Unit-economics and experiment summaries are saved full-period outputs and are not recalculated for the selected date range.

## Executive Summary

Zippto Night Owl investigates whether a 10-minute grocery delivery service operating between midnight and 4 AM can generate sustainable contribution margin. The project analyses approximately 340,249 raw order records across four Indian cities over a 16-week period. It evaluates data quality, customer demand, delivery economics and a randomized free-delivery experiment.

**Business recommendation:** Do not continue blanket free night delivery as a permanent policy or scale the current operating model without improving its unit economics. Prioritise targeted incentives and operational cost improvements.

## Key Findings

| Metric | Finding |
|---|---:|
| Cleaned delivered orders | 316,981 |
| Post-launch delivered orders | 173,726 |
| Night order share | 16.89% |
| Day AOV | â‚¹575.30 |
| Night AOV | â‚¹475.08 |
| Day contribution margin/order | â‚¹94.88 |
| Night contribution margin/order | âˆ’â‚¹24.36 |
| Night orders analysed | 29,343 |
| Aggregate night contribution | âˆ’â‚¹7.15 lakh |

### Experiment findings

The randomized experiment covered 42,000 assigned customers.

- Free delivery increased night orders per assigned user from 0.6501 to 0.7467, an observed lift of 14.85%.
- The night-order conversion difference was not statistically significant (p = 0.3773).
- Variable contribution margin per assigned user decreased by â‚¹7.75 in the free-delivery group (95% CI: âˆ’â‚¹13.93 to âˆ’â‚¹1.57; p = 0.014).
- The estimated treatment advantage was no longer statistically distinguishable from zero in Week 8.

These results distinguish increased order frequency from demonstrated profitable incremental demand.

## Project Scope

1. **Data quality:** Duplicate detection, test-order removal, city normalization, timestamp standardization and refund linkage.
2. **Unit economics:** Contribution margin by hour band, city and operating period.
3. **Business questions:** Reproducible answers to the 12 competition questions.
4. **Experiment analysis:** Randomization balance, customer-level outcomes, confidence intervals, significance and weekly effects.
5. **Dashboard:** Interactive Streamlit dashboard for demand, service performance, economics and experiment results.
6. **CFO decision:** Management recommendation, evidence and limitations.
7. **AI judgment:** Documentation of AI assistance, independent validation and a corrected interpretation.

## Technology Stack

Python, Pandas, NumPy, SciPy, Statsmodels, DuckDB, Plotly, Streamlit, Jupyter Notebook, Git and GitHub.

## Repository Structure

```text
Zippto-Night-Owl/
â”œâ”€â”€ dashboard/
â”‚   â”œâ”€â”€ app.py
â”‚   â”œâ”€â”€ public_app.py
â”‚   â””â”€â”€ requirements.txt
â”œâ”€â”€ data/
â”‚   â”œâ”€â”€ raw/                 # Private / locally supplied source data
â”‚   â”œâ”€â”€ interim/
â”‚   â”œâ”€â”€ processed/           # Private / locally generated analysis data
â”‚   â””â”€â”€ dashboard_public/    # Aggregated public demo data only
â”œâ”€â”€ docs/
â”œâ”€â”€ notebooks/
â”œâ”€â”€ reports/
â”œâ”€â”€ sql/
â”œâ”€â”€ src/
â”‚   â””â”€â”€ zippto/
â”œâ”€â”€ tests/
â”œâ”€â”€ requirements.txt
â””â”€â”€ README.md
```

## Run the Public Dashboard Locally

The public dashboard can run without downloading the original competition dataset, provided the committed `data/dashboard_public/` files are present.

### 1. Clone the repository

```bash
git clone https://github.com/sharma-create/Zippto-Night-Owl.git
cd Zippto-Night-Owl
```

### 2. Create and activate a virtual environment

Windows PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

### 3. Install dashboard dependencies

```bash
pip install -r dashboard/requirements.txt
```

### 4. Launch the public dashboard

```bash
python -m streamlit run dashboard/public_app.py
```

## Deploy to Streamlit Community Cloud

1. Push the repository to GitHub.
2. Open [Streamlit Community Cloud](https://share.streamlit.io/).
3. Create a new app and select this repository and the `main` branch.
4. Set the main file path to `dashboard/public_app.py`.
5. Configure `dashboard/requirements.txt` as the dependency file if the deployment interface supports a custom dependency path. Otherwise, use the root `requirements.txt` or adjust the deployment setup to the current Streamlit interface.
6. Deploy the app and add its public URL to the Public Competition Demo section above.

The deployed app must use only `data/dashboard_public/`. Do not upload or commit the original raw or processed transaction files.

## Rebuild the Analytical Dataset Locally

The full analysis pipeline requires the original competition dataset, which is not committed to this repository.

Download it from the competition dataset source:

[Zippto Night Owl v1.1 Dataset](https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797833337810-zippto_night_owl_v1.1.zip)

Extract the dataset files into the expected `data/raw/` location before running the analysis scripts.

Install the full project dependencies:

```bash
pip install -r requirements.txt
```

Run the analysis pipeline:

```bash
python -m src.zippto.clean_data
python -m src.zippto.validate_cleaned
python -m src.zippto.answer_questions
python -m src.zippto.analyze_hourly_economics
python -m src.zippto.analyze_experiment_validation
python -m src.zippto.analyze_novelty_stats
```

Generate the public dashboard package from local processed data:

```bash
python -m src.zippto.create_public_dashboard_data
```

The generator writes aggregated files to `data/dashboard_public/` and checks order-count, GMV and net-GMV reconciliation, plus disallowed identifier columns in public CSV files.

## Automated Tests

```bash
python -m pytest tests -v
```

## Jupyter Notebook

Open `notebooks/Zippto_Night_Owl_Analysis.ipynb` and select the project virtual environment as the kernel.

The notebook defaults to using existing processed outputs. Set `RUN_FULL_PIPELINE = True` in its pipeline cell only when you intentionally want to rebuild the analysis from raw data.

## Reports and Analytical Resources

| Resource | Description |
|---|---|
| [Data Quality Audit](reports/DATA_QUALITY_AUDIT.md) | Cleaning decisions, affected records and validation |
| [Unit Economics](reports/UNIT_ECONOMICS_REPORT.md) | Contribution margin by hour band and city |
| [Business Questions](reports/answer_queries.md) | Answers and reproducible analytical logic |
| [Experiment Analysis](reports/EXPERIMENT_ANALYSIS.md) | Experiment design, statistical results and limitations |
| [CFO Decision Memo](reports/CFO_DECISION_MEMO.md) | Business recommendation and management actions |
| [AI Judgment](reports/AI_JUDGMENT.md) | AI assistance, verification and correction |
| [SQL Analysis](sql/business_analysis.sql) | SQL-based business analysis |
| [Jupyter Notebook](notebooks/Zippto_Night_Owl_Analysis.ipynb) | Reproducible analytical walkthrough |

## Important Methodological Notes

- Night delivery is defined as orders placed from 00:00 through 03:59 IST.
- The Night Owl launch date is 28 September 2026.
- The post-launch analysis period ends on 22 November 2026.
- Refund treatment in contribution calculations is provisional because the source cost sheet does not fully specify refund accounting.
- Shared fixed night-store costs are reported separately from experiment-arm variable contribution margin.
- Weekly treatment comparisons are unadjusted for multiple testing.
- Public dashboard demand and service metrics are calculated from date Ã— city Ã— daypart aggregates.
- Unit-economics and experiment summaries are saved full-period outputs and are not recalculated by the dashboard date filter.
- The dashboard reads saved outputs and does not independently rerun the cleaning pipeline.

## Public Data and Privacy

The public deployment package contains aggregated demand, service, unit-economics and experiment outputs. The demand dataset is aggregated at date Ã— city Ã— daypart level. It does not contain order IDs, customer IDs, rider IDs, store IDs, promo codes or individual transaction timestamps.

The original `data/raw/` and `data/processed/` datasets are excluded from Git. Keep them local and do not upload them to the public repository or Streamlit deployment.

The aggregate package is designed for public demonstration and is not a substitute for the private source data used in the reproducible analysis.

## Project Status

The core data-cleaning, unit-economics, business-question, experiment-analysis, SQL, dashboard, notebook, reporting and automated testing work has been completed.

The public aggregated dashboard is prepared for Streamlit Community Cloud deployment. Add the live demo URL after deployment.

---

**Project:** Zippto Night Owl Analytics
**Repository:** [GitHub â€“ Zippto Night Owl](https://github.com/sharma-create/Zippto-Night-Owl)
