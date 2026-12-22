# ---
# jupyter:
#   jupytext:
#     formats: ipynb,py:percent
#     text_representation:
#       extension: .py
#       format_name: percent
#   kernelspec:
#     display_name: Python 3
#     language: python
#     name: python3
# ---

# %% [markdown]
# # Your first analysis of a MOVR Data Hub release
#
# This notebook walks through a MOVR Data Hub release package the way the Data Guide
# describes it, using the `movr.release` module.
#
# 1. Check the package arrived intact
# 2. Count participants
# 3. Keep the visits to use
# 4. Join the clinical data
# 5. Group by participant and measure time from baseline
#
# No data yet? The notebook builds a small made-up package with the same layout and
# runs on that. Every value in it is invented.
#
# Have a release package? Set `MOVR_RELEASE_DIR` to its folder before you start
# Jupyter, or edit the `RELEASE_DIR` line below. Keep the package inside `data/`, which
# git ignores.
#
# ```bash
# export MOVR_RELEASE_DIR="data/release/industry_multidisease_r1.0_deidentified_YYYYMMDD_HHMMSS"
# jupyter lab notebooks/10_release_first_analysis.ipynb
# ```
#
# Before you commit, clear every output (Kernel, Restart and Clear Outputs).
# Outputs can hold participant data, and the tests fail on a committed notebook that has
# them. Never put participant data in a public repository or issue.

# %%
import os
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

from movr.release import make_demo_release, open_release, suppress_small

pd.set_option("display.max_columns", 40)

RELEASE_DIR = os.environ.get("MOVR_RELEASE_DIR")  # or "data/release/<your package folder>"

if RELEASE_DIR:
    rel = open_release(RELEASE_DIR)
else:
    rel = open_release(make_demo_release(Path("data") / "demo_release"))
    print("No MOVR_RELEASE_DIR set, so this run uses made-up demo data.\n")

print(rel)
rel.info

# %% [markdown]
# ## 1. Check the package
#
# `check()` compares every file with the checksum in the manifest, then loads the
# companion tables and compares the counts with the release. Every row should pass. If
# one doesn't, ask MDA for a fresh copy before you analyze.

# %%
report = rel.check()
print(f"{report['passed'].sum()} of {len(report)} checks passed")
report[(report["check"] == "count") | ~report["passed"]]

# %% [markdown]
# ## 2. Count participants
#
# The Participants table has one row per enrollment. A participant who moved site, or who
# has earlier USNDR history, has more than one. `Count_As_Participant` = Yes marks one
# enrollment per participant, and `participants()` applies it.
#
# Report counts as participants, never as enrollments or rows.

# %%
participants = rel.participants()
print(f"{len(participants):,} participants")
rel.summary()

# %% [markdown]
# ### Issues MDA flagged
#
# MDA keeps every value as recorded. Where it found a problem, it flags the participant
# in `Data_Quality` and lists codes in `Issues`. The Issue definitions table says what each
# code means and what MDA did. Whether to leave anyone out, and how to build your cohort,
# is your call. Report what you chose.

# %%
participants["Data_Quality"].value_counts()

# %%
rel.read("companion_issue_definitions")

# %% [markdown]
# ### Choosing your participants
#
# The Data Guide gives three ways to use a release. Pass the name as `group` to any
# method.
#
# | `group` | Who | Visits |
# |---|---|---|
# | `everyone` | Every counted participant | Every visit marked `Include` = Yes |
# | `datahub_only` | MOVR Data Hub participants with no USNDR history | Theirs |
# | `without_usndr` | Every counted participant | Without the USNDR visits |

# %%
pd.DataFrame(
    {
        g: {"Participants": len(rel.participants(g)), "Visits": len(rel.visits(g))}
        for g in ("everyone", "datahub_only", "without_usndr")
    }
).T

# %% [markdown]
# ## 3. Keep the visits to use
#
# The Visits table has one row per encounter form. A few are copies, marked
# `Include` = No, and `visits()` leaves them out. Each visit carries the participant's
# `MDA_Person_ID` and `Disease`, including visits on a linked enrollment.

# %%
visits = rel.visits()
visits["year"] = pd.to_datetime(visits["Visit_Date"]).dt.year
by_year = visits.pivot_table(
    index="year", columns="Visit_Source", values="CASE_ID", aggfunc="count", fill_value=0
)
by_year

# %%
ax = by_year.plot.bar(stacked=True, figsize=(9, 4), width=0.8)
ax.set_xlabel("Visit year (shifted dates move a year either way)")
ax.set_ylabel("Visits")
ax.set_title("Visits by year and source")
ax.legend(title=None, frameon=False)
plt.tight_layout()

# %% [markdown]
# ## 4. Join the clinical data
#
# Visit tables (`encounter_*`) join on three columns together, `FACPATID`, `CASE_ID` and
# `SCHEDULED_FORM_NAME`. `CASE_ID` alone repeats. `with_visits()` does the join and keeps
# only the visits to use.
#
# `encounter_maindata` has over 600 columns, one set per disease. Read only the ones you
# need.

# %%
encounters = rel.with_visits("encounter_maindata", columns=["wgt", "wgt.U", "alsfrstl"])
encounters.head()

# %% [markdown]
# ### Check units and ranges before you average
#
# Weight is recorded in kg at some sites and lbs at others, with the unit in `wgt.U`.
# Typing errors remain in some numeric fields, so look at the range too.

# %%
encounters["wgt.U"].value_counts(dropna=False)

# %%
wgt = pd.to_numeric(encounters["wgt"], errors="coerce")
encounters["weight_kg"] = wgt.where(encounters["wgt.U"] != "lbs", wgt / 2.2046)
encounters["weight_kg"].describe()

# %% [markdown]
# Enrollment-level tables (demographics, diagnosis, log, discontinuation and
# `combo_drugs`) have no visit key. `add_person()` joins them on `FACPATID` and adds
# `MDA_Person_ID` and `Disease`.
#
# There is no age column. `add_age()` subtracts `dob` from a date. In the standard
# version both dates are shifted together, so the age is right.

# %%
first_visit = rel.timeline()
first_visit = first_visit[first_visit["years_from_baseline"] == 0].drop_duplicates(
    "MDA_Person_ID"
)
baseline_age = rel.add_age(first_visit)
baseline_age.groupby("Disease")["age_years"].describe()[["count", "50%", "min", "max"]].round(1)

# %% [markdown]
# ## 5. Group by participant and measure time from baseline
#
# `Baseline_Date` is the participant's first MOVR Data Hub visit. `timeline()` adds
# `years_from_baseline` to each visit. Earlier history, such as USNDR visits, comes out
# negative.

# %%
timeline = rel.timeline(encounters)
datahub = timeline[timeline["years_from_baseline"] >= 0]
follow_up = datahub.groupby(["Disease", "MDA_Person_ID"])["years_from_baseline"].max()
follow_up.groupby("Disease").describe()[["count", "50%", "max"]].round(1)

# %% [markdown]
# ### Example, ALSFRS-R over time in ALS
#
# `alsfrstl` is the ALSFRS-R total score (0 to 48). The median by year from baseline is
# a first look only. Clinics recorded data when people came in, so visits don't follow a
# schedule, and people who stay in follow-up longer can differ from those who don't.

# %%
als = timeline[(timeline["Disease"] == "ALS") & (timeline["years_from_baseline"] >= 0)].copy()
als["score"] = pd.to_numeric(als["alsfrstl"], errors="coerce")
als = als.dropna(subset=["score"])
als["year_bin"] = als["years_from_baseline"].astype(int)
trend = als.groupby("year_bin").agg(
    participants=("MDA_Person_ID", "nunique"), median_score=("score", "median")
)
trend = trend[trend["participants"] >= 11]  # keep only years with 11 or more participants
trend

# %%
fig, ax = plt.subplots(figsize=(7, 4))
ax.plot(trend.index, trend["median_score"], marker="o", linewidth=2)
ax.set_xlabel("Years from baseline")
ax.set_xticks(trend.index)
ax.set_ylabel("Median ALSFRS-R total")
ax.set_ylim(0, 48)
ax.set_title("ALSFRS-R by year from baseline, ALS")
ax.spines[["top", "right"]].set_visible(False)
plt.tight_layout()

# %% [markdown]
# ## Medications
#
# There are three medication tables. `encounter_medication` is what the clinic recorded
# at a visit, `log_medication` is history, and `combo_drugs` combines both with a standard
# name from RxNorm. Use `combo_drugs` to find a drug, and don't add it to the other two,
# or you will count twice.

# %%
drugs = rel.add_person("combo_drugs")
top = (
    drugs.groupby("StandardName")["MDA_Person_ID"]
    .nunique()
    .sort_values(ascending=False)
    .head(10)
    .rename("Participants")
)
suppress_small(top)

# %% [markdown]
# ## Find a field
#
# `search()` looks through the data dictionary in your package, by field name, label and
# description. The [OpenMOVR App](https://openmovr-gen1.streamlit.app) has a searchable
# version online.

# %%
rel.search("weight")[["Table", "Field_Name", "Display_Label", "Field_Type"]].head(10)

# %% [markdown]
# ## Before you share a result
#
# - Hide any count from 1 to 10 with `suppress_small()`
# - Report participants, and say which `group` you used
# - Cite the release and its version

# %%
print(rel.citation)
