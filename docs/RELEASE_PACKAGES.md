# Working with a MOVR Data Hub release package

MDA shares MOVR Data Hub data as numbered releases. The current one is **MOVR Data Hub with USNDR Linked, Release 1.0**, with data to April 1, 2025. Its Data Guide, by Andre Paredes and Jessica Waits, explains who is in it and how to count. It comes with the data, or from mdamovr@mdausa.org.

This page shows how to read a release package with `movr.release`.

## How you get the data

1. Complete the [MOVR data request form](https://mdausa.tfaforms.net/389761)
2. Sign the data use agreement MDA sends you
3. MDA builds your package and delivers it to you

Most researchers receive the standard, de-identified version. Dates are shifted, and each participant's dates move by the same number of days. A limited dataset with real dates is available to academic researchers on request, under the data use agreement.

## What is in a package

```
industry_multidisease_r1.0_deidentified_YYYYMMDD_HHMMSS/
    README.txt                              release, contents, date handling
    MultiDisease_companion_tables_*.xlsx    who to count and which visits to use
    MultiDisease_data_*.xlsx                all clinical tables, one per sheet
    MultiDisease_data_dictionary_*.xlsx     every field in your package
    MultiDisease_executive_summary_*.xlsx   counts by table and disease
    MultiDisease_export_manifest_*.json     version, counts, a checksum per file
    MultiDisease_date_shift_audit_*.csv     which fields were shifted
    csv_YYYYMMDD_HHMMSS/                    the same tables as CSV, plus the companion tables
```

`movr.release` reads the CSV folder. Excel can reformat dates and IDs, so use CSV for analysis.

## Where to put it

Copy the package folder into `data/release/`. Git ignores everything in `data/`, and every CSV and Excel file anywhere in the repository. **Never commit participant data, and never paste it into an issue or pull request.**

## Five steps

```python
from movr.release import open_release

rel = open_release("data/release/industry_multidisease_r1.0_deidentified_YYYYMMDD_HHMMSS")
rel.check()                      # every file matches its checksum, counts match the release

people = rel.participants()      # 1. one row per participant (Count_As_Participant = Yes)
visits = rel.visits()            # 2. the visits to use (Include = Yes)
enc = rel.with_visits(           # 3. join a visit table on FACPATID + CASE_ID + SCHEDULED_FORM_NAME
    "encounter_maindata", columns=["wgt", "wgt.U"]
)
dx = rel.add_person("diagnosis_maindata")   # 3. enrollment tables join on FACPATID
timeline = rel.timeline(enc)     # 4 and 5. grouped by MDA_Person_ID, years from Baseline_Date
```

From the command line, `movr release check <package folder>` runs the same check and prints participants and visits by disease.

## Issues MDA flagged

MDA keeps every value as recorded. It lists the issues it found, in `Data_Quality` and `Issues` on the companion tables, with the participants and records each one affects, and the Issue definitions table explains each code. Filtering and cohort building are up to you. Say in your methods what you left out and why.

## Choosing your participants

Every method takes `group`.

| `group` | Who | Visits |
|---|---|---|
| `everyone` (default) | Every counted participant | Every visit marked `Include` = Yes |
| `datahub_only` | MOVR Data Hub participants with no USNDR history | Theirs |
| `without_usndr` | Every counted participant | Without the USNDR visits |

## No data yet

`make_demo_release()` writes a small package with the same layout, with every value made up. The example notebook uses it when no package is set, and the tests run on it.

```bash
movr release demo data/demo_release
```

## The example notebook

`notebooks/10_release_first_analysis.ipynb` walks through the five steps, the three groups, unit checks, time from baseline, medications and dictionary search.

```bash
pip install -e ".[viz,notebooks]"
export MOVR_RELEASE_DIR="data/release/<your package folder>"   # leave unset to use demo data
jupyter lab notebooks/10_release_first_analysis.ipynb
```

`notebooks/10_release_first_analysis.py` is the same notebook in percent format, paired with Jupytext, so changes are easy to review. Edit either one, then run `jupytext --sync notebooks/10_release_first_analysis.ipynb`.

Clear every output before you commit. The tests fail on a committed notebook with saved outputs, because outputs can hold participant data.

## Before you share a result

- Hide counts from 1 to 10 with `suppress_small()`
- Report participants, and say which `group` you used
- Cite the release, `print(rel.citation)`
