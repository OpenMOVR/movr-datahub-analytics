# Changelog

Versions of MOVR DataHub Analytics. Each one says what changed.

## 0.3.0, 2026-12-22

- The README leads with release packages, the data researchers receive from MDA. The raw-export tools are marked for MDA staff.
- The example notebook shows the issues MDA flagged, and leaves the choice of what to filter to the researcher.
- Python 3.10 or newer. Python 3.9 reached end of life and GitHub no longer provides it.
- CI passes. The code is formatted with black, lint is fixed, and a test for a script that was never committed is removed.
- `CITATION.cff`, this changelog, and a workflow that publishes to PyPI from a version tag.
- The MDA MOVR team (mdamovr@mdausa.org) is listed as maintainer.
- Local assistant files are ignored, and a check fails any commit that credits an AI assistant.

## 0.2.0, 2026-12-22

- `movr.release` reads a MOVR Data Hub release package and applies the Data Guide's counting rules.
- `make_demo_release()` writes a made-up package with the same layout.
- `notebooks/10_release_first_analysis.ipynb`, your first analysis.
- `movr release check` and `movr release demo`.

## 0.1.0, 2025-11-23

- First version. Excel to Parquet conversion, wrangling rules, cohort tools, descriptive statistics and dictionary search for the raw registry exports.
