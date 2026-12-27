# Zippto Night Owl Analytics

**A data-driven investigation into the demand, unit economics and profitability of midnight-to-4 AM grocery delivery.**

## Executive Summary

Zippto Night Owl investigates whether a 10-minute grocery delivery service operating between midnight and 4 AM can generate sustainable contribution margin.

The project analyses approximately 340,249 raw order records across four Indian cities over a 16-week period. It evaluates data quality, customer demand, delivery economics and a randomized free-delivery experiment.

**Business recommendation:** Do not continue blanket free night delivery as a permanent policy or scale the current operating model without improving its unit economics. Prioritise targeted incentives and operational cost improvements.

## Key Findings

| Metric | Finding |
|---|---:|
| Cleaned delivered orders | 316,981 |
| Post-launch delivered orders | 173,726 |
| Night order share | 16.89% |
| Day AOV | ₹575.30 |
| Night AOV | ₹475.08 |
| Day contribution margin/order | ₹94.88 |
| Night contribution margin/order | −₹24.36 |
| Night orders analysed | 29,343 |
| Aggregate night contribution | −₹7.15 lakh |

### Experiment findings

The randomized experiment covered 42,000 assigned customers.

- Free delivery increased night orders per assigned user from 0.6501 to 0.7467, an observed lift of 14.85%.
- The night-order conversion difference was not statistically significant (p = 0.3773).
- Variable contribution margin per assigned user decreased by ₹7.75 in the free-delivery group (95% CI: −₹13.93 to −₹1.57; p = 0.014).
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

- Python
- Pandas and NumPy
- SciPy and Statsmodels
- DuckDB
- Plotly
- Streamlit
- Jupyter Notebook
- Git and GitHub

## Repository Structure

```text
Zippto-Night-Owl/
├── dashboard/
│   ├── app.py
│   └── README.md
├── data/
│   ├── raw/
│   ├── interim/
│   └── processed/
├── docs/
├── notebooks/
│   └── Zippto_Night_Owl_Analysis.ipynb
├── reports/
│   ├── AI_JUDGMENT.md
│   ├── answer_queries.md
│   ├── CFO_DECISION_MEMO.md
│   ├── DATA_QUALITY_AUDIT.md
│   ├── EXPERIMENT_ANALYSIS.md
│   └── UNIT_ECONOMICS_REPORT.md
├── sql/
│   └── business_analysis.sql
├── src/
│   └── zippto/
├── tests/
├── requirements.txt
└── README.md
```

## Setup and Reproducibility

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

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Obtain and prepare the dataset

The competition dataset is not committed to this repository.

Download it from the competition dataset source:

[Zippto Night Owl v1.1 Dataset](https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797833337810-zippto_night_owl_v1.1.zip)

Extract the dataset files into the expected `data/raw/` location before running the analysis scripts.

### 5. Run the analysis pipeline

```bash
python -m src.zippto.clean_data
python -m src.zippto.validate_cleaned
python -m src.zippto.answer_questions
python -m src.zippto.analyze_hourly_economics
python -m src.zippto.analyze_experiment_validation
python -m src.zippto.analyze_novelty_stats
```

The analysis scripts generate cleaned data and analytical outputs under `data/processed/`.

### 6. Run automated tests

```bash
python -m pytest tests -v
```

### 7. Open the Jupyter notebook

Open:

`notebooks/Zippto_Night_Owl_Analysis.ipynb`

Select the project virtual environment as the kernel.

The notebook defaults to using existing processed outputs. Set `RUN_FULL_PIPELINE = True` in its pipeline cell only when you intentionally want to rebuild the analysis from raw data.

### 8. Launch the dashboard

```bash
python -m streamlit run dashboard/app.py
```

Open the local URL displayed by Streamlit in your browser.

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
- The dashboard reads saved processed outputs and does not independently rerun the cleaning pipeline.

## Project Status

The core data-cleaning, unit-economics, business-question, experiment-analysis, SQL, dashboard, notebook, reporting and automated testing work has been completed.

Public GitHub release and dashboard deployment remain pending.

---

**Project:** Zippto Night Owl Analytics
**Repository:** [GitHub – Zippto Night Owl](https://github.com/sharma-create/Zippto-Night-Owl)
