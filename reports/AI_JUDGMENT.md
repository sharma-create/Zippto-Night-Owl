# M7 — AI Judgment and Verification



## 1. Where AI helped



AI assisted during the Zippto Night Owl project in several areas:



- Structuring the Python data-cleaning and analysis workflow.

- Developing analytical approaches for unit economics and experiment evaluation.

- Helping interpret statistical outputs and confidence intervals.

- Improving dashboard organisation and explaining business metrics.

- Drafting technical documentation and the CFO decision memo.



AI was used as an analytical assistant. The underlying data, assumptions and calculations remained subject to independent checks.



## 2. How AI-generated work was verified



We did not accept AI-generated calculations or interpretations without validation.



Examples of verification included:



- Comparing cleaned row counts with raw-data and cleaning summaries.

- Checking duplicate removal, UTC timestamp conversion and refund linkage.

- Reconciling night-store fixed costs against the expected 896 store-nights.

- Independently checking contribution margin calculations across day and night periods.

- Reviewing experiment confidence intervals, p-values and weekly treatment effects.

- Testing dashboard outputs against saved analytical results.



## 3. Where AI was initially wrong and how it was corrected

During the novelty-effect analysis, an initial AI-generated interpretation treated the statistically significant joint treatment-by-week interaction as evidence of a novelty effect.

I independently reviewed the statistical results and identified that this conclusion was too strong. A significant joint interaction only establishes that treatment effects vary across weeks. It does not, by itself, prove a novelty effect or demonstrate a monotonically declining treatment effect.

I corrected the interpretation by examining the weekly treatment estimates, confidence intervals and p-values. The results showed that the estimated advantage weakened over the observation period and was no longer statistically distinguishable from zero in Week 8.

This correction prevented us from presenting an unsupported causal interpretation as a proven finding.


## 4. Key lesson

AI can accelerate analysis, coding and documentation, but it cannot replace validation or business judgment.
For this project, statistical conclusions were based on the underlying data, reproducible calculations and independent checks—not simply on AI-generated explanations.
