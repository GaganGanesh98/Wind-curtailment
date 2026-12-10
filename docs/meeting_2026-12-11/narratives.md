# Meeting 11 Dec 2026: what to say for each slide

Read aloud as written. About one minute per slide.

## Slide 1: `1_hirth_comparison.png`

"This week I received a reply from Professor Lion Hirth about my comparison with his 2026 paper.
He clarified that his 25 percent is the curtailment rate: the share of all wind potential that
was not produced in negative-price hours. His 37 percent is the response rate: curtailment
divided by the share of generation that had an incentive to switch off.

The thick bars are my ranges with no allowance for bias in the TSO projection. The thin bars allow
the projection to be off by up to 3.5 percent. For the curtailment rate, my range is 31 to 40
percent, so his 25 percent lies below it, with or without the bias allowance. For the response
rate, my range is 38 to 50 percent. His 37 percent lies just below it without a bias allowance,
and inside it once I allow a bias of 3.5 percent.

Most of the difference comes from the curtailment rate itself. The exposure share also differs:
80.5 percent of my generation is exposed, against 68 percent in his data. These are not like for
like, because he covers onshore and offshore wind in all of Germany, hourly, and I cover onshore
wind in three of the four control areas, at fifteen minutes. He confirmed that his paper does not
split onshore from offshore. So I would describe this as close to, and partly consistent with, the
leading published estimate. It is not a validation."

## Slide 2: `2_methods_side_by_side.png`

"The reason our numbers can differ is that we measure available power, meaning what the wind
fleet could have produced, in two different ways. Professor Hirth uses ERA5 weather reanalysis
with a fleet power curve. He calibrates it only on hours where no plant had a reason to curtail:
day-ahead price above 5 euros and imbalance price above 50 euros. I use the TSOs' quality-assured
online projection. I do not calibrate it, so instead I measure its bias and carry that through as
a bias budget, and I report bounds rather than a single number.

One point connects the two methods. He does not use hours between 0 and 5 euros for calibration.
My own analysis found that the projection's gap to actual output is already about 0.2 in that
price range, well above the 0.02 at normal prices. That is why I adopted reading B, which allows
a response at low positive prices. His choice of cut-off is consistent with that finding. I am not
claiming it proves it.

His method is also the approach of my planned ERA5 experiment, 4b. This reply is a reason to
finish the ERA5 download and write the pre-registration for 4b, but not before the current results
are written up."

## Slide 3: `3_leave_one_day_out.png`

"The second new piece of work is a robustness check. One day, Easter Sunday 2026, carries about a
quarter of all forecast error in negative-price hours, so I tested whether any single day drives
the results. I recomputed the gap share for each price band with each event day left out in turn.

The blue bars are the 95 percent day-block bootstrap intervals I already had. Each grey dot is the
value with one day removed, and the cross marks Easter Sunday. No single day moves any band by
more than 0.028, and every value stays inside its interval. Removing Easter Sunday moves the
all-negative share only from 0.315 to 0.306. The jackknife standard error also agrees with the
bootstrap interval, plus or minus 0.045 against plus or minus 0.043, which supports the
uncertainty method I use throughout.

This check was decided after the results were known, so it is post-hoc and not pre-registered.
It covers the descriptive gap shares, not the identified sets themselves."

## If asked

- **Source of every number.** Slide 1: `artifacts/hirth_audit/claim_verdicts.csv`, claims H22
  to H24, variant headline, unweighted. Slide 2: Hirth's reply of 9 Dec 2026, and
  `docs/26_bias_regime_results.md`, section 1. Slide 3:
  `artifacts/posthoc_day_influence/gap_share_leave_one_day_out.csv`.
- **Hirth's paper:** arXiv 2609.10053. His email for follow-ups: hirth@hertie-school.org.
