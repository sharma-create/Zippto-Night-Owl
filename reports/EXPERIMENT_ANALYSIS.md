M4 — Experiment Analysis
1. Experiment Design and Assignment
The experiment evaluated the impact of free night delivery on customer ordering behaviour and unit economics.
- Experiment assignment date: 28 September 2026.
- Control group: 20,902 assigned customers.
- Treatment group: 21,098 assigned customers receiving free night delivery.
- Total assigned customers: 42,000.
- Observation period: 28 September 2026 to 22 November 2026.
- Experiment duration: 8 weeks.
- Experimental unit: Customer.
- Primary analysis approach: Intention-to-treat (ITT), retaining all assigned customers, including those with zero orders.
The experiment compared customer-level outcomes between the control and treatment groups. Outcomes included order conversion, night-order conversion, order frequency, GMV, net revenue and variable contribution margin.

The analysis used customer-level comparisons, with weekly treatment interactions examined separately to understand how the treatment response changed over time.

Experiment validation: All 15 documented experiment validation checks passed. These covered assignment uniqueness and completeness, assignment dates and groups, pre-period data validity, city balance, post-assignment order eligibility, assignment joins, rider-cost coverage, customer population completeness, weekly panel completeness and the provisional refund-adjustment assumption.
2. Randomization and Pre-period Balance
The experiment included 42,000 assigned customers, with 20,902 in the control group and 21,098 in the free-delivery treatment group.

Pre-experiment customer characteristics were compared to assess whether the groups were balanced before treatment.

Customer-level pre-period comparison:
Metric	Treatment	Control	Difference	p-value
Pre-period orders	3.408	3.414	-0.0065	0.8257
Pre-period GMV	₹1,961.78	₹1,972.91	-₹11.13	0.5337
Both comparisons were statistically insignificant, and the standardized mean differences were negligible (−0.0021 for order count and −0.0061 for GMV).

City distribution balance:

The overall city balance test produced a chi-square statistic of 2.4062 with 3 degrees of freedom and a p-value of 0.4925.

No statistically significant city distribution imbalance was detected between the treatment and control groups.

Conclusion: The measured pre-experiment order behaviour, GMV and city distribution were comparable between the two groups. These results support the credibility of the randomized comparison, although balance tests cannot rule out every possible unmeasured difference.
3. Treatment Effects and Statistical Significance
The treatment and control groups were compared using customer-level intention-to-treat (ITT) metrics. All assigned customers, including customers with zero orders, were retained in the analysis.

Treatment effect results (Treatment minus Control):
Metric	Treatment effect	95% Confidence Interval	p-value
Any-order conversion	+0.041 pp	[-0.546, +0.628] pp	0.8909
Night-order conversion	+0.353 pp	[-0.431, +1.137] pp	0.3773
Orders per assigned user	+0.129	[0.064, 0.195]	0.000115
Night orders per assigned user	+0.097	[0.067, 0.126]	<0.001
GMV per assigned user	+₹73.97	[₹35.99, ₹111.95]	0.000135
Net revenue after provisional refunds per assigned user	-₹0.11	[-₹9.07, ₹8.86]	0.9812
Variable contribution margin per assigned user	-₹7.75	[-₹13.93, -₹1.57]	0.0140
Interpretation:
1. Overall order conversion did not improve significantly under free delivery.
2. Night-order conversion also showed no statistically significant improvement.
3. Total orders and night orders per assigned user increased significantly in the treatment group.
4. GMV per assigned user increased significantly by approximately ₹73.97.
5. Net revenue after provisional refunds showed no statistically significant difference.
6. Variable contribution margin per assigned user declined significantly by approximately ₹7.75.
Conclusion: Free night delivery increased customer order frequency and GMV, but did not significantly improve conversion or net revenue. More importantly, the treatment reduced variable contribution margin per assigned customer. This indicates that increased ordering activity did not translate into improved customer-level contribution economics.

Statistical methodology note: The comparisons use customer-level outcomes, with zero-order customers retained for ITT metrics. Reported p-values and confidence intervals are unadjusted for multiple comparisons. AOV and contribution margin per order are conditional descriptive metrics among purchasers and should not be interpreted as full-population ITT effects.
4. Revenue and Contribution Margin Impact
The experiment was evaluated not only on order growth and GMV but also on revenue generation and contribution margin.

Customer-level financial comparison:
Metric	Control	Free Delivery
GMV per assigned user	₹2,272.46	₹2,346.43
Net revenue before refunds per user	₹557.14	₹557.32
Net revenue after provisional refunds per user	₹547.43	₹547.32
Variable contribution margin per user	₹362.12	₹354.37
Variable contribution margin per order (conditional)	₹89.98	₹86.98
Key financial observations:
- Free delivery increased GMV per assigned user by approximately ₹73.97.
- Net revenue before refunds was almost identical between the two groups.
- After the provisional refund adjustment, net revenue per assigned user remained practically unchanged.
- Variable contribution margin per assigned user declined by ₹7.75 in the treatment group.
- Conditional variable contribution margin per order was also lower in the treatment group by approximately ₹3.00.
The customer-level variable contribution margin difference was statistically significant (95% CI: -₹13.93 to -₹1.57; p = 0.0140).

Shared fixed night-store costs:

The experiment's customer-level variable contribution margin excludes shared fixed night-store operating costs. During the analysis period:
- Night-enabled stores: 16.
- Store-nights analysed: 896.
- Total shared fixed night-store cost: ₹20,60,800.
- Zero-order store-nights: 0.
These fixed costs are reported separately because they are shared operating costs and were not allocated between the treatment and control groups.

Conclusion: Free delivery generated higher GMV and order frequency but did not generate a corresponding increase in net revenue or variable contribution margin. The decline in contribution margin per assigned customer indicates that the additional ordering activity came with an economic cost. Shared fixed night-store costs must also be considered when assessing the overall profitability of the night-delivery operation.
5. Novelty Effect and Weekly Treatment Impact
The weekly analysis examined whether the impact of free night delivery remained consistent throughout the eight-week experiment.

Night orders per assigned user were compared between the treatment and control groups for each week.

Weekly treatment lift:
Week	Control	Free Delivery	Treatment Lift
1	0.07937	0.10840	+0.02903
2	0.07889	0.10034	+0.02145
3	0.08511	0.09536	+0.01025
4	0.07904	0.09044	+0.01140
5	0.08014	0.08830	+0.00817
6	0.08148	0.09167	+0.01019
7	0.08186	0.08797	+0.00611
8	0.08425	0.08423	-0.00002
Weekly interaction model:

A customer-clustered weekly interaction model was used to compare treatment effects across the eight weeks, using Week 1 as the reference period.
- Wald statistic: 67.2623.
- Degrees of freedom: 7.
- Joint interaction p-value: 5.27 × 10⁻¹².
- Week 8 treatment effect: approximately -0.00002 night orders per assigned user.
- Week 8 95% CI: approximately [-0.00632, 0.00627].
- Week 8 p-value: approximately 0.994.
Interpretation:

The strongest observed treatment lift occurred in Week 1, at approximately 0.029 additional night orders per assigned user. The advantage subsequently weakened and was approximately zero by Week 8.

The joint interaction test indicates that treatment effects varied significantly over time. The Week 8 absolute treatment effect was not statistically distinguishable from zero.

Conclusion: The results are consistent with a fading treatment response, potentially reflecting a novelty effect. However, the analysis does not independently establish novelty as the cause of the decline.

Statistical limitation: Weekly interaction estimates compare each week's treatment effect with Week 1. They are not individual tests of whether each week's absolute treatment effect differs from zero. Weekly comparisons are also unadjusted for multiple testing and should be interpreted with appropriate caution.
6. Delivery Fee Manipulation Check
A delivery-fee manipulation check was performed to verify whether the free-delivery treatment was correctly applied to customers in the treatment group.

Observed customer-average delivery fees:
Period	Control	Free Delivery	Difference
Night	₹25.00	₹0.00	-₹25.00
Day	₹15.00	₹15.00	₹0.00
Night delivery:
- Treatment customers with night orders: 4,542.
- Control customers with night orders: 4,426.
- Average treatment delivery fee: ₹0.
- Average control delivery fee: ₹25.
- Difference: -₹25 (p < 0.001).
Day delivery:
- Treatment customers with day orders: 18,265.
- Control customers with day orders: 18,087.
- Both groups paid an average delivery fee of ₹15.
- Difference: ₹0 (p = 1.000).
Conclusion: The manipulation check confirms that the treatment group received free night delivery while the control group continued to pay ₹25. Day delivery fees remained ₹15 in both groups. This supports the validity of the intended delivery-fee intervention.

Note: These fee comparisons are conditional on customers placing an order in the relevant period. They verify the fee implementation but do not independently establish the causal impact of free delivery.
7. Shared Fixed Store Cost Considerations
Night delivery operations incurred shared fixed store costs during the eight-week experiment. These costs were analysed separately from customer-level treatment and control outcomes because they were not directly assigned to either experiment group.

Fixed-cost reconciliation:
Metric	Value
Night-enabled stores	16
Store-nights analysed	896
Fixed cost per store-night	₹2,300
Total shared fixed store cost	₹20,60,800
Zero-order store-nights	0
The total fixed cost was calculated by summing the shared fixed store-night costs across all 896 records in the experiment cost allocation dataset.

These costs were not allocated to individual treatment or control customers. The customer-level experiment therefore measures variable contribution margin rather than fully loaded profitability.

Business implication: Although free delivery increased order frequency, the treatment did not improve variable contribution margin per assigned customer. The additional shared fixed night-store costs further affect the overall profitability of the night-delivery operation.

Conclusion: Shared fixed store costs must be included when making the final decision about the sustainability and expansion of night delivery. They should not be incorrectly attributed to one experiment group without an appropriate allocation method.
8. Limitations and Interpretation
The experiment provides useful evidence about the impact of free night delivery, but several analytical limitations must be considered when interpreting the results.

1. Provisional refund accounting

The source data does not fully specify the accounting treatment of refunded delivery fees and discount reversals. The analysis therefore applies a provisional refund adjustment equal to 22% of refunded GMV. Net revenue and contribution margin results should be interpreted subject to this assumption.

2. Shared fixed store costs

Customer-level treatment and control contribution margin comparisons exclude shared fixed night-store costs. The total fixed cost of ₹20,60,800 is reported separately across 896 store-nights. Therefore, customer-level variable contribution margin should not be interpreted as fully loaded profitability.

3. Multiple statistical comparisons

Several customer-level and weekly outcomes were tested. Reported p-values and confidence intervals are unadjusted for multiple comparisons. Individual statistical findings should therefore be interpreted with appropriate caution.

4. Conditional descriptive metrics

AOV and contribution margin per order are calculated among customers who placed orders. These conditional metrics describe purchasing behaviour but are not equivalent to full-population intention-to-treat effects.

5. Weekly treatment-effect interpretation

The weekly interaction model compares treatment effects against Week 1. A significant joint interaction indicates that treatment effects varied over time; it does not independently prove a novelty effect. The observed Week 8 treatment lift was approximately zero, but this does not establish why the effect faded.

6. Scope of the experiment

The experiment covers eight weeks, four cities and the customers included in the assignment dataset. Results may not necessarily generalise to other periods, cities or operating conditions.

Overall interpretation: The experiment demonstrates increased order frequency and GMV under free delivery, but also a statistically significant reduction in variable contribution margin per assigned customer. These findings should be considered alongside shared fixed costs and the stated accounting assumptions before making expansion decisions.
9. Final Experiment Conclusion
The eight-week randomized experiment evaluated whether offering free night delivery improved customer ordering behaviour and business economics.

The experiment passed the documented assignment and data validation checks. Pre-experiment customer behaviour and city distribution were statistically comparable between the treatment and control groups.

Key findings:
1. Free delivery did not significantly improve overall order conversion or night-order conversion.
2. Orders per assigned user and night orders per assigned user increased significantly.
3. GMV per assigned user increased by approximately ₹73.97.
4. Net revenue per assigned user did not improve significantly after the provisional refund adjustment.
5. Variable contribution margin per assigned user declined by ₹7.75, a statistically significant reduction.
6. The initial night-order lift weakened over the eight-week period and was approximately zero by Week 8.
7. Shared fixed night-store costs totalled ₹20,60,800 across 896 store-nights.
Business recommendation:

The experiment does not support permanently offering blanket free night delivery in its current form. Although the offer increased ordering activity and GMV, it did not generate a corresponding improvement in net revenue or contribution margin.

Zippto should prioritise improving night-delivery unit economics before expanding the programme. Further targeted experiments could evaluate alternative delivery-fee structures, customer segments and operational cost reductions.

Final conclusion: Free night delivery successfully stimulated additional ordering activity, but the observed increase in demand did not translate into improved contribution economics. Any future expansion should be conditional on demonstrating sustainable profitability, including shared fixed store costs.