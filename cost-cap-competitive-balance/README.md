# Closing the Gap: did the F1 budget cap level the grid?

**Result:** under the cost cap (2021–2025) the typical team qualified **1.09%** off pole instead of **1.92%** (2014–2020),
and the number of teams within 1% of pole per race rose from **2.6 to 4.8**.

![Median gap by season](figures/01_median_gap_by_season.png)

🎬 **Video:** [cost-cap-competitive-balance.mp4](video/cost-cap-competitive-balance.mp4) · 📊 **Power BI:** [`powerbi/`](powerbi/) · 📓 **Notebook:** [cost_cap_competitive_balance.ipynb](cost_cap_competitive_balance.ipynb)

## The business problem

Formula 1 introduced its first cost cap in 2021 ($145m, then $140m in 2022 and $135m from 2023, plus inflation) to deliver "a more competitive championship"
and long-term financial stability for the teams (Formula1.com). A closer grid is the product F1 sells: more teams in contention means more uncertain races,
more valuable midfield sponsorship and higher franchise values. Since the cap every team has been valued above $1bn (Sportico, 2024) and Formula One Group
revenue reached $3.41bn in 2024 (S&P Global). With a much larger cap and new cars from 2026, it is worth checking whether the first cap era delivered its sporting goal.

## Measure

For each race, each team's fastest qualifying lap of the weekend (Q1–Q3) as a % gap to pole, the analysts' "supertime". The race-level measure is the
**median team gap**. Races where any team was more than 7% off pole (rain-affected sessions) are flagged and excluded from the main test (16 races), with a robustness run that keeps them.

## Hypotheses (α = 0.05, one-sided)

* **H0:** The median team gap to pole is the same before the cap (2014–2020) and under the cap (2021–2025).
* **H1:** The gap is smaller under the cap.

## Data

[F1DB](https://github.com/f1db/f1db) (CC BY 4.0) qualifying results, 2014 to 2026 round 21. 2026 (new rules, 11 teams, a $215m cap with wider scope) is shown but not tested.

## Results

| Test | Estimate | One-sided p |
|---|---:|---:|
| Welch t-test, 129 vs 108 dry races | 1.92% → 1.09% | < 0.001 (permutation p < 0.001) |
| **Main model:** same-track regression (circuit fixed effects, season-clustered SEs) | **-0.82 pts** (95% CI -1.10 to -0.53) | < 0.001 |
| + 2022 new-rules term | -0.64 pts | < 0.001 |
| + rule-set and rule-maturity terms | -0.27 pts | 0.019 |

**Decision: reject H0.** The field is significantly closer to pole under the cap. The honest nuance: about a third of the raw improvement survives once we allow
for rule sets maturing (teams converge as they copy the best ideas), and with only 12 seasons the clustered standard errors are approximate.

![Contenders per race](figures/02_contenders_per_race.png)

## From model impact to business impact

| | Before cap | Under cap |
|---|---:|---:|
| Median team gap to pole | 1.92% | 1.09% |
| On a 90-second lap | ≈ 1.73 s | ≈ 0.98 s |
| Teams within 1% of pole per race | 2.6 | **4.8** (×1.84, p < 0.001, Poisson with circuit effects) |

* **For F1 / Liberty Media and the FIA:** evidence that the cap's sporting goal is being met, and a metric to track through the 2026 reset (where the gap jumped back to about 1.45%).
* **For a midfield team or investor:** more weekends within striking distance of the front means more podium chances per dollar, part of why a capped sport behaves more like a franchise league.
* **Not causal for revenue:** audience growth over the same years also came from *Drive to Survive*, new US races and media deals.

## Limitations

* The cap (2021) and new car rules (2022) overlap; the robustness models separate them only approximately.
* Qualifying pace is the cleanest pace measure, but races also depend on tyres, strategy and reliability.

## References

* Formula1.com. *Explained: What is the F1 cost cap and why has it gone up?*
* Mastromarco, C., & Runkel, M. (2009). Rule changes and competitive balance in Formula One motor racing. *Applied Economics*, 41(23), 3003–3014.
* Judde, C., Booth, R., & Brooks, R. (2013). Second place is first of the losers: An analysis of competitive balance in Formula One. *Journal of Sports Economics*, 14(4), 411–439.
* Bell, A., Smith, J., Sabel, C. E., & Jones, K. (2016). Formula for success: Multilevel modelling of Formula One driver and constructor performance, 1950–2014. *Journal of Quantitative Analysis in Sports*, 12(2), 99–112.

## Repository layout

| Path | What it is |
|---|---|
| `cost_cap_competitive_balance.ipynb` | The full analysis, executed, with every output |
| `cost_cap_competitive_balance.py` | The same notebook as a plain Python script (jupytext percent format) |
| `figures/` | Charts used in this README |
| `data/` | Processed data the notebook writes (race- and team-level gaps) |
| `powerbi/` | Power BI dashboard: data tables, screenshots and a build guide |
| `video/` | A 46-second explainer film of the result |
| `results.json` | Every number quoted in this README, written by the notebook |

## Reproduce

```bash
pip install -r requirements.txt
python get_data.py   # downloads the F1DB CSV release into data/
jupyter nbconvert --to notebook --execute cost_cap_competitive_balance.ipynb --output cost_cap_competitive_balance.ipynb
```
