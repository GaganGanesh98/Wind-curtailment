# Results pack, 17 Dec 2026: what to say for each slide

Read aloud as written, or put it in your own words. About 45 to 60 seconds per slide, 8 to 10 minutes in total.
If time is short, use slides 1, 3, 6 and 10.

## Slide 1: the results in one page

"My question is what public data can tell us about how German wind farms respond to negative electricity prices, and how wrong the estimate of available wind power can be before each conclusion breaks.

I have five results. First, the official day-ahead wind forecasts are about 10 percent too high when prices are negative. Second, my method finds the right answer on simulated data, where I know the truth. Third, on real data a clear share of the fleet switches off, but this depends on assumptions I will show. Fourth, I tried to calibrate the available-power estimate with public data, and that did not work. Fifth, my results do not firmly contradict the main published study, by Hirth.

The right-hand column says how firm each result is."

**Likely question: which result are you most sure of?** "The first one. It rests on 283 days, and the interval is far from zero."

## Slide 2: what is measured

"Curtailment means a wind farm could produce but switches off. To measure it I need two numbers: what the farms produced, which I call G, and what they could have produced, which I call H. H comes from the grid operators. It is the best public estimate, but it is not the truth.

I report ranges, not single numbers, because public data show the whole fleet and not single plants. Different plant behaviours can give the same total. The range contains every answer that fits the data and the legal rules.

B is my allowance for error in H. B equal to 0.05 means H may be about 5 percent too high or too low. I increase B until a conclusion breaks, and that tells me how robust it is."

**Likely question: is the range a confidence interval?** "No. It is the set of answers the data cannot rule out. More data of the same kind would not shrink it to one point."

## Slide 3: forecasts are too high at negative prices

"This is the starting point of the thesis. Each dot is the average of actual wind minus forecast wind. Left of the zero line means the forecast was too high.

The error grows as prices fall. Just below zero it is about 1.2 gigawatts. At minus 50 euros or lower it is about 5.7 gigawatts. Across all negative prices it is minus 10 percent, with a 95 percent interval from minus 12.0 to minus 8.2. Easter 2026 was extreme, so I removed it as a check, and the error is still minus 9.1 percent.

This is a forecast error. It is what we would expect if farms switch off, but it does not prove it alone. That is why I needed the next steps."

**Likely question: could grid interventions explain it?** "I checked that on the shorter window, from October 2025, and they did not. I have not repeated the check on the full three-year window."

## Slide 4: the method works on simulated data

"Before using real data, I tested the method where I know the right answer. With exact available power, the range contained the truth in all 1,127 test cases. With estimated available power, it was 378 of 378.

The table shows why the bias allowance matters. If available power is wrong and I ignore it, the range contains the truth only about 30 to 40 percent of the time. Once the allowance is at least as large as the true error, it is 100 percent.

This is simulated data with one constant error, so it mainly shows that the method is implemented correctly. It does not prove that the real-data assumptions are right."

**Likely question: does 100 percent mean the ranges are too wide?** "It could, so I report the width separately. With exact available power, most quantities have almost zero width, so the ranges are not wide by default."

## Slide 5: how much of the fleet switches off

"Now the real data. If H is exactly right, between 30 and 51 percent of available wind power is switched off when the price is between minus 20 and minus 5 euros. At minus 50 euros or lower, it is between 53 and 86 percent. For plants from before 2016, I can only give an upper limit of 58 percent.

The table shows how much error in H each conclusion survives. Two of them break at 0.04. At normal prices H is already about 3 percent too high, so that margin is thin. The limit on pre-2016 plants survives everything I tested, up to 0.15.

The lowest price band has only 12 days of data."

**Likely question: can you say this for each month?** "No. Month by month, none of the seven quantities can be pinned down."

## Slide 6: the main caveat

"This is the most important caveat. My first model assumed that plants react only when the day-ahead price is negative. The chart shows that the gap between H and actual output already rises before that. At 0 to 5 euros it is 0.20, compared with 0.02 above 40 euros.

One likely reason is the intraday market. In the quarter-hours I checked, the intraday price was negative 67 percent of the time, even though the day-ahead price was not.

I had fixed a decision rule in advance, and it selected a wider model that allows this reaction. In that model, the two fleet conclusions no longer hold, even if H is perfect. The two conclusions about pre-2016 plants still hold at zero bias. So the ranges on the previous slide are conditional on the first model."

**Likely question: was the rule really fixed in advance?** "It was fixed before the analysis was run, but after I had seen the pattern. So it is not a blind test, and I say that on the slide."

**Likely question: could it be an error in H instead?** "Yes, partly. I cannot rule that out with these data."

## Slide 7: calibrating the available-power estimate

"H is the weak point, so I tried to measure its error. I built models of available power that never see the price, and tested them on similar hours without curtailment.

Experiment 4 used machine learning on public inputs. It was no better than the operators' own forecast. Experiment 4b added observed weather and a physical model. That reduced the error from 0.226 to 0.173, so the first test, S1, passed.

The second test, S2, failed. It required the model's average bias to lie within plus or minus 0.02, including the whole interval. My interval runs from minus 0.001 to plus 0.049. It is also wider than the allowed band, so the test could not have passed with this much data. I should have checked that before the run. I stopped there, as planned."

**Likely question: why not loosen the limit or try another model?** "Because I had already seen the result. Changing the rule afterwards would make the test meaningless."

## Slide 8: what if we use the estimate anyway?

"This slide is exploratory. The plan said to stop, so this was done afterwards, only to see how sensitive the conclusions are.

The estimate says H is about 5 percent too high at negative prices, with an interval from about 2 to 8 percent. At 5 percent, the limit on pre-2016 plants holds. The statement that at least half the fleet switches off at very low prices holds by only 0.001, so I treat it as on the edge. The other two fail.

This estimate is not settled. Experiment 4 gave a much larger value, about 0.27. Both models failed S2, so I do not claim to know the true bias."

**Likely question: which estimate is right?** "I cannot say. Experiment 4b uses better inputs and has a smaller error, but neither passed the test that would let me rely on it."

## Slide 9: comparison with Hirth

"Hirth's 2026 paper is the closest published work. He reports two numbers for negative prices in 2026: a curtailment rate of 25 percent and a response rate of 37 percent.

His 37 percent is inside my range once I allow H to be 2 percent off. His 25 percent is below my range at the estimated bias. At the top of the bias interval it is outside by only 0.002. If I weight by available power, which is closer to his definition, it is inside there.

We also do not measure exactly the same thing. He covers onshore and offshore wind in all of Germany and subtracts grid-ordered reductions. I cover onshore wind in three grid areas, and my range still includes those reductions. So I see no firm contradiction, but this is not a validation either."

**Likely question: why is your curtailment rate higher?** "Coverage, grid-ordered reductions and the available-power estimate all differ. I have not measured how much each one contributes."

## Slide 10: limitations and what I can defend

"To summarise, I can defend four things: the forecast error, the method on simulated data, the ranges together with the point where each one breaks, and the finding that the public-data models I tested could not calibrate H.

The main limitation is that H's bias at negative prices is not known, and my two estimates disagree. The model choice also matters, there are only 12 days with very low prices, and TenneT's area is not included in results 3 to 5.

I re-ran the analysis from raw data on 15 December and found no error that changes a main result. The longest simulations were re-run only in part."

**Likely question: what is the contribution if so much is uncertain?** "I show which conclusions public data can support, and how much error in the available-power estimate each one survives. The failed calibration is part of that answer."

## Sources

Every number is on the matching slide, with its source in the footer, except the following:
- Slide 4, near-zero width: `docs/28_figure_defence_sheet.md`, figure 05. One quantity stays wide even with exact data (0.467).
- Slide 5, "up to 0.15": `artifacts/exp3_german_application/breakdown_points.csv`, row L3.
- Slide 3, grid-intervention check: `archive/docs/04_rq1_killtest_note_v3.md`, section 4.
