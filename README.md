# MOVR DataHub Analytics

**Clinical data analytics framework for neuromuscular disease registries**

[![Python 3.9+](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)

**Platform Support:** ✅ Linux | ✅ Windows (WSL) | ✅ macOS

---

## Overview

MOVR DataHub Analytics is an open-source Python package for analyzing data from the [MOVR Data Hub](https://openmovr.github.io/), MDA's registry of people living with neuromuscular disease.

MDA shares the data as numbered releases. The current one is **MOVR Data Hub with USNDR Linked, Release 1.0**, with data to April 1, 2025. A researcher receives a release package processed by MDA. It holds the clinical tables, companion tables that say who to count and which visits to use, a data dictionary and a manifest. MDA lists the issues it found and the participants and records they affect. Which ones to filter, and how to build a cohort, is the researcher's call.

This package reads a release package directly and applies the counting rules in its Data Guide, so every analysis starts from the same participants and visits.

- **Release packages.** Check a package arrived intact, count participants, keep the visits to use, join any table, measure time from baseline (`movr.release`)
- **Made-up demo data.** A package with the same layout and invented values, so you can learn and test without data
- **Example notebook.** Your first analysis, from check to citation
- **Data dictionary search** across every table in your package
- **For MDA staff.** Tools that convert the raw registry exports MDA holds into Parquet, with wrangling rules and cohort tools. Researchers outside MDA never receive these exports and don't need them

---

## Quick Start

### If MDA sent you a release package

```bash
git clone https://github.com/OpenMOVR/movr-datahub-analytics.git
cd movr-datahub-analytics
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[viz,notebooks]"

movr release check data/release/<your package folder>
jupyter lab notebooks/10_release_first_analysis.ipynb
```

No data yet? Run `movr release demo data/demo_release`, or open the notebook with no package set and it uses made-up data.

The package is not on PyPI yet. Once it is, `pip install movr-datahub-analytics` will replace the clone.

### If you are MDA staff working from the raw exports

```bash
pip install -e ".[dev,viz,notebooks]"
movr setup
movr convert
movr validate
```

See **[QUICK_START.md](QUICK_START.md)** for platform-specific instructions.

## Working with a release package

```python
from movr.release import open_release

rel = open_release("data/release/<your package folder>")
rel.check()            # files match their checksums, counts match the release
rel.summary()          # participants and visits by disease
enc = rel.with_visits("encounter_maindata", columns=["wgt", "wgt.U"])
```

Start with **[notebooks/10_release_first_analysis.ipynb](notebooks/10_release_first_analysis.ipynb)** and **[docs/RELEASE_PACKAGES.md](docs/RELEASE_PACKAGES.md)**.

---
## Table of Contents

- [Overview](#overview)
- [Working with a release package](#working-with-a-release-package)
- [Quick Start](#quick-start)
- [CLI Usage](#cli-usage)
- [Project Structure](#project-structure)
- [Data Wrangling Rules](#data-wrangling-rules)
- [Working with PHI Data](#working-with-phi-data)
- [Documentation](#documentation)
- [Development](#development)
- [Roadmap](#roadmap)
- [Contributing](#contributing)
- [License](#license)
- [About This Project](#about-this-project)
- [Citation](#citation)
- [Support](#support)
- [Acknowledgments](#acknowledgments)
- [Community Engagement](#community-engagement)
---

## CLI Usage

```bash
# Check a release package MDA sent you, or write a made-up one
movr release check data/release/<your package folder>
movr release demo data/demo_release

# Interactive setup wizard (first time)
movr setup

# Import data dictionary (auto-detects or specify path)
movr import-dictionary
movr import-dictionary path/to/dictionary.xlsx

# Convert Excel to Parquet
movr convert
movr convert --clean  # Remove old parquet files first

# Validate data quality
movr validate

# Check system status
movr status

# View summary statistics
movr summary --registry datahub --metric all

# Data dictionary exploration
movr dictionary search "age"
movr dictionary search "medication" --diseases "DMD,SMA"
movr dictionary search "ambulation" --diseases "all"  # Show all disease columns
movr dictionary search "vital" --form "Encounter"
movr dictionary list-fields
movr dictionary show-field FACPATID

# Planned commands:
# movr cohorts create --name dmd_pediatric --filter "DISEASE=DMD,AGE=0-18"
# movr analyze --cohort dmd_pediatric --type descriptive --output output/report.xlsx
```

---

## Project Structure

```
movr-datahub-analytics/
├── src/movr/                   # Main package / library (The PyPI installable)
│   ├── config/                # Configuration management
│   ├── data/                  # Excel/Parquet loading (data loading)
│   ├── wrangling/             # Data cleaning & transformation
│   ├── cohorts/               # Cohort management
│   ├── analytics/             # Analysis framework (analysis tools)
│   ├── dictionary/            # Data dictionary tools
│   ├── workflows/             # Pipeline orchestration
│   ├── utils/                 # Shared utilities
│   └── cli/                   # Command-line interface
├── config/                     # Configuration files
│   ├── config.yaml            # Main configuration
│   ├── wrangling_rules.yaml   # Transformation rules
│   └── field_mappings.yaml    # Field name mappings (fallback)
├── data/                       # Data storage (gitignored)
│   ├── parquet/               # Converted Parquet files
│   ├── metadata/              # Data dictionary and metadata
│   └── .audit/                # Audit logs
├── scripts/                    # Standalone helper scripts
├── plugins/                    # Custom user plugins
├── notebooks/                  # Example Jupyter notebooks
├── tests/                      # Test suite
└── docs/                       # Documentation
```
| Location   | Purpose                                  | Part of PyPI package? |
|------------|------------------------------------------|-----------------------|
| src/movr/  | Library code (classes, functions, utils) | Yes                   |
| scripts/   | Standalone scripts that use the library  | No (and shouldn't be) |
| notebooks/ | Exploratory/example notebooks            | No (and shouldn't be) |

#### Note: For contributors building new utils/features:
1. Create code in ```src/movr/``` (e.g., ```src/movr/utils/new_helper.py```)
2. Export it in appropriate ```__init__.py```
3. Test it in ``notebooks/`` or ``scripts/``


## Core Concepts (MDA staff, raw exports)

This section is for MDA staff who hold the raw registry exports. If you received a release package, use `movr.release` above instead.

- [Core Concepts](#core-concepts-mda-staff-raw-exports)
  - [1 Excel → Parquet Pipeline](#1-excel--parquet-pipeline)
  - [2 Data Wrangling](#2-data-wrangling)
  - [3 Cohort Building](#3-cohort-building)
  - [4 Custom Transformations](#4-custom-transformations)

### 1. Excel → Parquet Pipeline

Convert Excel files to efficient Parquet format with audit logging.

**The setup wizard automatically creates your configuration:**

```yaml
# config/config.yaml (auto-generated by `movr setup`)
data_sources:
  - name: demographics
    excel_path: ../source-movr-data/Demographics_noPHI.xlsx
    sheet_mappings:
      MainData: demographics_maindata
    skip_sheets: []
  - name: encounter
    excel_path: ../source-movr-data/Encounter.xlsx
    sheet_mappings:
      MainData: encounter_maindata
    skip_sheets: []
```

**Then convert:**
```bash
movr convert
```

**What it does:**
- Reads Excel files from configured paths
- Converts sheets to Parquet format
- Stores in `data/parquet/`
- Creates audit logs in `data/.audit/`
- Preserves original Excel files (read-only)

### 2. Data Wrangling

Apply standardized cleaning rules via YAML:

```yaml
# config/wrangling_rules.yaml
rules:
  - name: "deduplicate_encounters"
    tables: ["encounter_maindata"]
    action: "drop_duplicates"
    subset: ["FACPATID", "CASE_ID", "FORM_NAME"]

  - name: "parse_dates"
    tables: ["all"]
    action: "parse_dates"
    columns: ["ADMIT_DATE", "DISCHARGE_DATE", "BIRTH_DATE"]
```

### 3. Cohort Building

```python
# Programmatic API
cohorts = CohortManager(tables)
base = cohorts.create_base_cohort()
dmd = cohorts.filter_cohort("base", "dmd", filters={"DISEASE": "DMD"})

# Or via YAML config
# config/cohort_definitions.yaml
cohorts:
  - name: "dmd_pediatric"
    source: "base"
    filters:
      DISEASE: "DMD"
      AGE: {min: 0, max: 18}
```

### 4. Custom Transformations

Create plugins for complex logic:

```python
# plugins/my_transform.py
from movr.wrangling.plugins import register_plugin

@register_plugin("my_custom_rule")
def my_transform(df, **kwargs):
    # Your custom logic
    df["NEW_FIELD"] = df["OLD_FIELD"].apply(my_function)
    return df
```

```yaml
# Reference in wrangling_rules.yaml
rules:
  - name: "apply_custom_logic"
    tables: ["encounter_maindata"]
    action: "plugin"
    plugin: "plugins.my_transform.my_custom_rule"
```

---

## Data Wrangling Rules

All data processing follows documented rules in [`docs/DATA_WRANGLING_RULES.md`](docs/DATA_WRANGLING_RULES.md):

- **Deduplication:** Table-specific unique keys
- **Data types:** String IDs, parsed dates, proper numerics
- **Missing values:** Standardized NA handling
- **Dates:** Validation, age calculations, ordering checks
- **Referential integrity:** Foreign key validation
- **Value normalization:** Text cleaning, range validation

**Strictness Modes:**
- `strict`: Raise errors on violations
- `permissive`: Flag issues, continue processing (default)
- `interactive`: Prompt user for decisions

---

## Working with PHI Data

⚠️ **PHI (Protected Health Information) is NOT included in the standard workflow by default.**

**The setup wizard automatically:**
- Skips files with `_PHI` in the name (e.g., `Demographics_PHI.xlsx`)
- Includes files with `_noPHI` in the name (e.g., `Demographics_noPHI.xlsx`)
- Skips data dictionary files

**Important: Excel files are your source of truth**
- Never edit the original Excel files in `source-movr-data/` directly
- If you need to modify data, copy the file first and work with the copy
- Keep `source-movr-data/` read-only when possible
- Back up the original files regularly

For limited datasets requiring geographic or other PHI fields (future feature):

```python
from movr.data import load_excel_with_phi

# Specify allowed PHI columns
tables = load_excel_with_phi(
    excel_path="source-movr-data/Demographics_PHI.xlsx",
    allowed_phi_columns=["ZIP_CODE", "CITY", "STATE"]
)

# Process and ensure PHI is removed before export
clean_tables = remove_phi_columns(tables, export_mode=True)
```

**Best Practices:**
- Never commit PHI files to git (already in .gitignore)
- Only load PHI when absolutely necessary
- Document PHI usage in audit logs
- Remove PHI before generating public reports

---

## Documentation

### Getting Started
- **[Development Environment Guide](docs/DEVELOPMENT_ENVIRONMENT.md)** - Understanding editable mode, venv vs conda, project structure
- **[Quick Start Guide](QUICK_START.md)** - Installation, setup, and usage examples
- **[Release Packages](docs/RELEASE_PACKAGES.md)** - Read a MOVR Data Hub release package, start here if MDA sent you data
- **[Example Notebooks](notebooks/)** - Jupyter notebook examples
  - `10_release_first_analysis.ipynb` - your first analysis of a release package, runs on made-up demo data if you have none
  - `03_exploratory_interpreter_example.ipynb` — programmatic demo of `scripts/exploratory_interpreter.py` showing how to load the helper module, create in-memory cohorts, and run `DescriptiveAnalyzer` comparisons
  - `04_exploratory_interpreter_example.ipynb` — minimal parquet-loader + interpreter example demonstrating batch cohort creation and abbreviation configs
  - See `scripts/README.md` for small helpers and CLI usage (quick, in-memory cohort creation)

### Project Planning & Tracking
- **[Feature Roadmap](docs/FEATURES.md)** - Complete feature tracking and implementation status
- **[Data Wrangling Tracker](docs/DATA_WRANGLING_TRACKER.md)** - Rule implementation status tracker
- **[Architecture Plan](docs/ARCHITECTURE_PLAN.md)** - System design and technical decisions

### Reference Documentation
- **[Data Wrangling Rules](docs/DATA_WRANGLING_RULES.md)** - Comprehensive data processing rules
- **[Data Wrangling Patterns](docs/DATA_WRANGLING_PATTERNS.md)** - Implemented patterns from summary command
- **[Best Practices](docs/BEST_PRACTICES.md)** - Standards for data handling, analysis, and code quality
- **[Contributing Guide](CONTRIBUTING.md)** - How to contribute code, propose features, and submit RFCs
- **[Proposals Directory](proposals/)** - RFC-style feature and rule proposals
  - [Proposal 001: Cohort Builder Architecture](proposals/001-cohort-builder-architecture.md) - Configuration-driven cohort building system

### API Documentation
- **[API Reference](docs/api-reference/)** - Full API documentation (planned)

---

## Development

### Running Tests

```bash
pytest
```

### Code Formatting

```bash
black src/ tests/
```

### Type Checking

```bash
mypy src/
```

### Pre-commit Hooks

```bash
pre-commit install
pre-commit run --all-files
```

---

## Roadmap

### Done
- Release package reader (`movr.release`), made-up demo package and first-analysis notebook (0.2)
- Excel to Parquet conversion, wrangling rules, cohort tools and dictionary search for MDA staff (0.1)

### Next
- First release on PyPI
- Version 1.0 of the package, with a paper for the Journal of Open Source Software. This is the priority project in OpenMOVR's Google Summer of Code 2027 application
- More tutorials on made-up data
- Cohort building on release packages (see [Proposal 001](proposals/001-cohort-builder-architecture.md))

See the [OpenMOVR GSoC page](https://openmovr.github.io/gsoc.html) for the project ideas.

---

## Contributing

We welcome contributions! Please see [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

### Quick Contribution Guide

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Make your changes
4. Add tests
5. Run tests and linters
6. Commit with clear messages
7. Push and create a Pull Request

---

## License

MIT License - see [LICENSE](LICENSE) file for details.

---

## About This Project

**MOVR DataHub Analytics** is an open-source initiative created and maintained by **Andre Daniel Paredes**.

**Creator & Architect**: Andre Daniel Paredes
**Affiliation**: Muscular Dystrophy Association (MDA)
**Project Type**: Independent open-source initiative

This project is an independent effort to advance neuromuscular disease research through better data analytics tools. While Andre is affiliated with MDA, this is a personal open-source initiative designed to benefit the broader research community and is open to collaboration with both software and scientific communities.

---

## Citation

If you use MOVR DataHub Analytics in your research, cite the software and the data release you used. `CITATION.cff` has the software citation, and `rel.citation` gives the data citation.

```bibtex
@software{movr_datahub_analytics,
  title = {MOVR DataHub Analytics: Clinical Data Analytics Framework for Neuromuscular Disease Registries},
  author = {Paredes, Andre Daniel},
  year = {2026},
  version = {0.3.0},
  url = {https://github.com/openmovr/movr-datahub-analytics},
  note = {Open-source initiative for MOVR registry data analysis}
}
```

---

## Support

- **Questions about MOVR data or access:** mdamovr@mdausa.org
- **Issues:** [GitHub Issues](https://github.com/openmovr/movr-datahub-analytics/issues)
- **Discussions:** [GitHub Discussions](https://github.com/openmovr/movr-datahub-analytics/discussions)
- **Documentation:** See the [Documentation](#documentation) section above

---

## Acknowledgments

**Project Creator & Maintainer**: Andre Daniel Paredes

**Contributors**:
- Open Source Community Contributors (see [CONTRIBUTORS.md](CONTRIBUTORS.md))

**Special Thanks**:
- Muscular Dystrophy Association (MDA) for supporting neuromuscular disease research
- MOVR (Muscular Dystrophy Outcomes and Value in Research) Data Hub community
- All contributors and collaborators from the research and open-source software communities

---

## Community Engagement

This project welcomes engagement from:
- **Research Community**: Clinical researchers, data scientists, epidemiologists working with registry data
- **Open-Source Software Community**: Developers interested in healthcare data analytics, Python libraries, and data science tools
- **Domain Experts**: Neuromuscular disease specialists, registry coordinators, data managers

We encourage cross-community collaboration between software engineers and clinical researchers to build better tools for advancing neuromuscular disease research.

---

**Built with ❤️ for better neuromuscular disease research**
