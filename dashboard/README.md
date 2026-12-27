# Zippto Night Owl CFO Dashboard

## Run locally

From the project root:

```bash
# Activate the project's virtual environment first
pip install -r requirements.txt
python -m streamlit run dashboard/app.py
```

The dashboard reads the existing processed outputs under `data/processed/`.
It does not modify raw data or rerun the cleaning pipeline.

## Tabs

- Executive overview: filtered order, GMV, AOV, night-share and on-time KPIs.
- Demand & service: daypart demand and delivery performance.
- Unit economics: saved post-launch hourly/city contribution analysis.
- Experiment: assigned-user night-order lift and saved contribution outputs.
- Definitions & data: metric definitions, source files and cleaning summary.

## Important interpretation notes

- Unit-economics charts use the saved post-launch summaries and are not recalculated
  for the date-range filter.
- The refund treatment in the contribution-margin scripts is explicitly provisional.
- Experiment lift is shown as descriptive. Statistical uncertainty and causal
  interpretation must be verified before presenting it as a final experiment result.
