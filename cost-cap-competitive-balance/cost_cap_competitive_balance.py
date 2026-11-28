# %% [markdown]
# # Closing the Gap: did the F1 budget cap level the grid?
#
# **Business problem.** In 2021 Formula 1 introduced its first cost cap ($145m in 2021, $140m in 2022, $135m from 2023, plus
# inflation adjustments) "to help deliver a more competitive championship and ensure the long-term financial stability of all teams"
# (Formula1.com). Before the cap, the top teams spent multiples of that. A closer grid is the product F1 sells: more teams
# in contention means more uncertain races, more valuable sponsorship for midfield teams and higher franchise values.
# Since the cap, every team has been valued above $1bn (Sportico, 2024), and Liberty Media's F1 revenue reached $3.41bn in 2024.
#
# With a much larger cap and new car rules from 2026, it is a good moment to ask: **did the first cap era (2021–2025) actually close the gap?**
#
# **Measure.** For every race we take each team's fastest qualifying lap of the weekend and express it as a % gap to pole
# (the "supertime" used by F1 analysts). The **median team gap** per race is our measure of how spread out the field is.
#
# **Hypotheses**
# * **H0:** The median team gap to pole is the same before the cap (2014–2020) and under the cap (2021–2025).
# * **H1:** The gap is smaller under the cap.
#
# α = 0.05, one-sided. Because the calendar changed (new tracks are longer or shorter), the main test is a regression
# with a fixed effect for every circuit, so a track is only ever compared with itself.

# %%
import json
import numpy as np, pandas as pd
import matplotlib.pyplot as plt
import statsmodels.formula.api as smf
from scipy import stats
import vizstyle as vs
vs.apply()
rng = np.random.default_rng(11)

# %% [markdown]
# ## 1. Data
# [F1DB](https://github.com/f1db/f1db) (CC BY 4.0): qualifying results for every Grand Prix from 2014 (start of the
# hybrid-engine era) to 2026 round 21.

# %%
q = pd.read_csv("data/f1db-races-qualifying-results.csv")
races = pd.read_csv("data/f1db-races.csv")[["id", "year", "round", "date", "grandPrixId", "circuitId"]]
q = q[q.year >= 2014].merge(races.rename(columns={"id": "raceId"}), on=["raceId", "year", "round"])
q["best_ms"] = q[["q1Millis", "q2Millis", "q3Millis"]].min(axis=1)
team = (q.dropna(subset=["best_ms"]).groupby(["raceId", "year", "round", "date", "grandPrixId", "circuitId", "constructorId"])
          .best_ms.min().reset_index())
team["pole_ms"] = team.groupby("raceId").best_ms.transform("min")
team["gap_pct"] = 100 * (team.best_ms / team.pole_ms - 1)
print(team.shape); team.head()

# %% [markdown]
# ### Race-level measures and data checks
# * **median_gap**: median team gap to pole (%), our main measure.
# * **contenders**: number of teams within 1% of pole, a business-friendly "how many teams can fight at the front" number.
# * Races where qualifying was disrupted by rain show huge gaps (cars set times in different conditions). We flag a race as
#   *disrupted* if any team is more than 7% off pole (outside the 107% rule) and run the test with and without them.

# %%
race = team.groupby(["raceId", "year", "round", "date", "grandPrixId", "circuitId"]).agg(
    teams=("constructorId", "nunique"), median_gap=("gap_pct", "median"), max_gap=("gap_pct", "max"),
    contenders=("gap_pct", lambda g: int((g <= 1.0).sum()))).reset_index()
race["disrupted"] = race.max_gap > 7
race["era"] = np.select([race.year <= 2020, race.year <= 2025], ["Pre-cap 2014-20", "Cost cap 2021-25"], "2026 new rules")
print(race.teams.value_counts().sort_index().to_dict())
assert race.teams.between(9, 11).all()
print(race.groupby("era").agg(races=("raceId", "size"), disrupted=("disrupted", "sum")))

# %%
season = race[~race.disrupted].groupby("year").agg(median_gap=("median_gap", "mean"), contenders=("contenders", "mean")).reset_index()
fig, ax = plt.subplots(figsize=(9, 4))
col = np.where(season.year <= 2020, vs.BLUE, np.where(season.year <= 2025, vs.ORANGE, vs.GREY))
ax.bar(season.year, season.median_gap, color=col, width=0.7, edgecolor="white", linewidth=2)
for x, v in zip(season.year, season.median_gap):
    ax.text(x, v + 0.03, f"{v:.2f}%", ha="center", fontsize=8.5)
ax.set_xticks(season.year); ax.set_ylabel("Median team gap to pole (%)"); ax.set_ylim(0, 2.65)
from matplotlib.patches import Patch
ax.legend(handles=[Patch(color=vs.BLUE, label="Before cap"), Patch(color=vs.ORANGE, label="Cost cap"), Patch(color=vs.GREY, label="2026 (new rules)")], ncol=3, loc="upper right")
ax.set_title("The typical team went from ~2% off pole to ~1% off pole")
plt.savefig("figures/01_median_gap_by_season.png"); plt.show()

# %% [markdown]
# ## 2. Test 1: simple comparison (Welch t-test and permutation test)

# %%
clean = race[(~race.disrupted) & (race.year <= 2025)].copy()
pre = clean.loc[clean.year <= 2020, "median_gap"].to_numpy(); post = clean.loc[clean.year >= 2021, "median_gap"].to_numpy()
t, p2 = stats.ttest_ind(pre, post, equal_var=False); p_welch = p2 / 2 if t > 0 else 1 - p2 / 2
obs = pre.mean() - post.mean(); pool = np.concatenate([pre, post])
perm = np.array([(lambda z: z[:len(pre)].mean() - z[len(pre):].mean())(rng.permutation(pool)) for _ in range(20000)])
p_perm = (np.sum(perm >= obs) + 1) / (len(perm) + 1)
print(f"pre mean {pre.mean():.3f}%  post mean {post.mean():.3f}%  difference {obs:.3f} pts; Welch p={p_welch:.2e}; permutation p={p_perm:.5f}")

# %% [markdown]
# ## 3. Test 2 (main model): regression with circuit fixed effects
# `median_gap ~ cost_cap + circuit`. The `cost_cap` coefficient is the change in the gap *at the same track*.
# Standard errors are clustered by season, because races in one season share the same cars.
#
# **Robustness check.** 2022 brought brand-new "ground-effect" car rules, which could also compress the field. So we add
# a second regressor for the new-rules era (2022+). In 2021 the cap was in force but the cars were largely carried over from 2020,
# so the `cost_cap` coefficient is then identified mostly by 2021 vs 2014–2020. With only one such season this check is weak, and we say so.

# %%
clean["cost_cap"] = (clean.year >= 2021).astype(int); clean["new_rules"] = (clean.year >= 2022).astype(int)
ols = smf.ols("median_gap ~ cost_cap + C(circuitId)", data=clean).fit(cov_type="cluster", cov_kwds={"groups": clean.year})
b, se = ols.params["cost_cap"], ols.bse["cost_cap"]; p_fe = stats.norm.cdf(b / se)
ols2 = smf.ols("median_gap ~ cost_cap + new_rules + C(circuitId)", data=clean).fit(cov_type="cluster", cov_kwds={"groups": clean.year})
b2, se2 = ols2.params["cost_cap"], ols2.bse["cost_cap"]; p_fe2 = stats.norm.cdf(b2 / se2)
allr = race[race.year <= 2025].assign(cost_cap=lambda d: (d.year >= 2021).astype(int))
ols3 = smf.ols("median_gap ~ cost_cap + C(circuitId)", data=allr).fit(cov_type="cluster", cov_kwds={"groups": allr.year})
# Rules maturity: gaps shrink as a rule set ages (teams copy the best ideas). Chassis rule sets began in 2014, 2017 and 2022.
clean["rule_set"] = np.select([clean.year >= 2022, clean.year >= 2017], ["2022", "2017"], "2014")
clean["rule_age"] = clean.year - clean.rule_set.astype(int)
ols4 = smf.ols("median_gap ~ cost_cap + rule_age + C(rule_set) + C(circuitId)", data=clean).fit(cov_type="cluster", cov_kwds={"groups": clean.year})
b4, se4 = ols4.params["cost_cap"], ols4.bse["cost_cap"]; p_fe4 = stats.norm.cdf(b4 / se4)
fe_tbl = pd.DataFrame({"model": ["Circuit FE (main)", "+ new-rules term", "+ rule-set and rule-age terms", "Main, incl. rain-hit races"],
                       "cost_cap_coef": [b, b2, b4, ols3.params["cost_cap"]], "se": [se, se2, se4, ols3.bse["cost_cap"]],
                       "p_one_sided": [p_fe, p_fe2, p_fe4, stats.norm.cdf(ols3.params["cost_cap"] / ols3.bse["cost_cap"])]})
fe_tbl.round(4)

# %% [markdown]
# ## 4. Decision on the hypothesis

# %%
reject = (p_welch < 0.05) and (p_fe < 0.05)
print("DECISION:", "Reject H0 - under the cost cap the field is significantly closer to pole, at the same tracks." if reject else "Fail to reject H0.")
print(f"Main model: the median team is {abs(b):.2f} percentage points closer to pole (95% CI {abs(b)-1.96*se:.2f} to {abs(b)+1.96*se:.2f}).")
print(f"Robustness (+new-rules term): cost-cap coefficient {b2:.2f}, one-sided p={p_fe2:.3f}.")
print(f"Robustness (+rule-set and rule-maturity terms): cost-cap coefficient {b4:.2f}, one-sided p={p_fe4:.3f}.")
print("Note: only 12 seasons, so season-clustered standard errors are approximate; read the robustness p-values as indicative.")

# %% [markdown]
# ## 5. From model to business: what does a closer grid buy?
# A % is abstract, so we translate it twice:
# 1. **Time.** On a typical 90-second lap, how many tenths did the median team gain on pole?
# 2. **Contenders.** How many teams per race were within 1% of pole (roughly the window in which a team can fight for podiums)?
#    We model this count with a Poisson regression with circuit effects.

# %%
lap_s = 90
tenths_gained = abs(b) / 100 * lap_s * 10
pois = smf.poisson("contenders ~ cost_cap + C(circuitId)", data=clean).fit(disp=0, cov_type="cluster", cov_kwds={"groups": clean.year})
irr = np.exp(pois.params["cost_cap"])
cont = clean.groupby("cost_cap").contenders.mean()
impact = dict(gap_pre=pre.mean(), gap_post=post.mean(), tenths_gained_90s_lap=tenths_gained,
              contenders_pre=cont[0], contenders_post=cont[1], contenders_ratio=irr, contenders_p=float(pois.pvalues["cost_cap"]))
pd.Series(impact).round(3)

# %%
fig, ax = plt.subplots(figsize=(9, 4))
for y, g in race[~race.disrupted].groupby("year"):
    c = vs.BLUE if y <= 2020 else (vs.ORANGE if y <= 2025 else vs.GREY)
    ax.scatter(np.full(len(g), y) + rng.uniform(-0.25, 0.25, len(g)), g.contenders, color=c, s=14, alpha=0.6)
ax.plot(season.year, season.contenders, color=vs.INK, lw=1.5, marker="o", ms=4, label="Season average")
ax.set_xticks(season.year); ax.set_ylabel("Teams within 1% of pole"); ax.legend(loc="upper left")
ax.set_title("More teams within striking distance of pole each weekend")
plt.savefig("figures/02_contenders_per_race.png"); plt.show()

# %% [markdown]
# **Reading for the business:**
# * For **F1 / Liberty Media**, the sporting goal of the cap is being met on this measure, which supports keeping a cap
#   (and checking the same metric as the 2026 rules and the larger cap bed in).
# * For a **midfield team or investor**, being within ~1% of pole more often means more podium chances per dollar,
#   which is part of why team valuations rose: a capped sport is closer to a franchise league.
# * This analysis does **not** prove the cap *caused* the revenue growth: F1's audience also grew through *Drive to Survive*,
#   new US races and media deals over the same years.

# %% [markdown]
# ## 6. Limitations
# * **Two changes at once.** The cap (2021) and new car rules (2022) overlap, and gaps also shrink as any rule set matures. The robustness models control for both, but with 12 seasons they separate them only approximately.
* **2026 is a warning sign:** with brand-new cars the median gap jumped back to about 1.45%, showing that rule resets spread the field regardless of money.
# * **Qualifying, not races.** Qualifying pace is the cleanest pace measure but races also depend on tyres, strategy and reliability.
# * **Maturity of rules.** Gaps naturally shrink as a rule set matures (teams converge on the best ideas), which also happened in 2014–2020.
# * **2026** has new cars, an 11th team and a bigger cap ($215m, with more costs inside it), so it is shown but not tested.
#
# ## References
# * Formula1.com (2025). *Explained: What is the F1 cost cap and why has it gone up?*
# * Bell, A., Smith, J., Sabel, C. E., & Jones, K. (2016). Formula for success: Multilevel modelling of Formula One driver and constructor performance, 1950–2014. *Journal of Quantitative Analysis in Sports*, 12(2), 99–112.
# * Mastromarco, C., & Runkel, M. (2009). Rule changes and competitive balance in Formula One motor racing. *Applied Economics*, 41(23), 3003–3014.
# * Judde, C., Booth, R., & Brooks, R. (2013). Second place is first of the losers: An analysis of competitive balance in Formula One. *Journal of Sports Economics*, 14(4), 411–439.

# %%
out = dict(n_pre=int(len(pre)), n_post=int(len(post)), gap_pre=float(pre.mean()), gap_post=float(post.mean()), p_welch=float(p_welch),
           p_perm=float(p_perm), fe_coef=float(b), fe_se=float(se), fe_p=float(p_fe), fe2_coef=float(b2), fe2_p=float(p_fe2), fe4_coef=float(b4), fe4_p=float(p_fe4),
           impact={k: float(v) for k, v in impact.items()}, reject=bool(reject), disrupted=int(race.disrupted.sum()))
json.dump(out, open("results.json", "w"), indent=2)
race.to_csv("data/race_level_gaps.csv", index=False); team.to_csv("data/team_race_gaps.csv", index=False)
print(json.dumps(out, indent=1))
