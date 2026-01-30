# Summary Command Architecture

**Quick access to key registry statistics**

The `movr summary` command provides instant access to commonly-needed summary statistics without writing code.

---

## Usage

```bash
# Show all metrics for MOVR DataHub (default)
movr summary

# Show specific metric
movr summary --metric enrollment
movr summary --metric recruitment
movr summary --metric encounters
movr summary --metric rates
movr summary --metric visits

# Show for different registry
movr summary --registry usndr
movr summary --registry all

# Filter by disease
movr summary --disease DMD
movr summary --disease SMA
movr summary --disease ALS

# Combine options
movr summary --registry datahub --metric enrollment
movr summary --disease DMD --metric visits --registry datahub
movr summary --disease SMA --registry all
```

---

## Available Options

### Registry Selection

| Flag | Description |
|------|-------------|
| `--registry datahub` | MOVR DataHub only (default) |
| `--registry usndr` | USNDR only |
| `--registry all` | All registries combined |

### Disease Filtering

| Flag | Description |
|------|-------------|
| `--disease DMD` | Filter to Duchenne Muscular Dystrophy only |
| `--disease SMA` | Filter to Spinal Muscular Atrophy only |
| `--disease ALS` | Filter to Amyotrophic Lateral Sclerosis only |
| `--disease LGMD` | Filter to Limb-Girdle Muscular Dystrophy only |
| `--disease BMD` | Filter to Becker Muscular Dystrophy only |
| `--disease FSHD` | Filter to Facioscapulohumeral Muscular Dystrophy only |
| `--disease Pompe` | Filter to Pompe Disease only |
| (none) | All diseases (default) |

### Metric Selection

| Flag | Metrics Shown |
|------|---------------|
| `--metric enrollment` | Participants enrolled by disease |
| `--metric recruitment` | Annual recruitment by disease |
| `--metric encounters` | **ALL** encounters (enrolled + non-enrolled, includes first encounters) |
| `--metric rates` | Avg encounters per participant by disease (overall and per year) |
| `--metric visits` | **Subsequent visits only** for enrolled patients (excludes initial enrollment encounter) |
| `--metric all` | All metrics (default) |

---

## Output Sections

### 1. Enrollment by Disease

Shows total unique participants enrolled by disease.

**Example Output:**
```
Enrollment by Disease
┌─────────────┬──────────────┐
│ Disease     │ Participants │
├─────────────┼──────────────┤
│ DMD         │        1,234 │
│ SMA         │          567 │
│ LGMD        │          890 │
│             │              │
│ TOTAL       │        2,691 │
└─────────────┴──────────────┘
```

### 2. Annual Recruitment by Disease

Shows new participant enrollments per year by disease.

**Example Output:**
```
Annual Recruitment by Disease
┌─────────────┬──────┬──────┬──────┐
│ Disease     │ 2022 │ 2023 │ 2024 │
├─────────────┼──────┼──────┼──────┤
│ DMD         │  400 │  450 │  384 │
│ SMA         │  180 │  200 │  187 │
│ LGMD        │  290 │  320 │  280 │
└─────────────┴──────┴──────┴──────┘
```

### 3. Encounter Summary

Shows total encounters overall and by year, then by disease and year.

**Example Output:**
```
Encounter Summary
Total Encounters: 15,432

Encounters by Year:
┌──────┬────────────┐
│ Year │ Encounters │
├──────┼────────────┤
│ 2022 │      4,500 │
│ 2023 │      5,200 │
│ 2024 │      5,732 │
└──────┴────────────┘

Encounters by Disease and Year:
┌─────────────┬──────┬──────┬──────┐
│ Disease     │ 2022 │ 2023 │ 2024 │
├─────────────┼──────┼──────┼──────┤
│ DMD         │ 2,000│ 2,300│ 2,500│
│ SMA         │ 1,200│ 1,400│ 1,532│
│ LGMD        │ 1,300│ 1,500│ 1,700│
└─────────────┴──────┴──────┴──────┘
```

### 4. Average Encounters per Participant

Shows average number of encounters per participant by disease, both overall and per year.

**Example Output:**
```
Average Encounters per Participant by Disease
┌─────────────┬──────────────────────────────┐
│ Disease     │ Avg Encounters/Participant   │
├─────────────┼──────────────────────────────┤
│ DMD         │                         4.52 │
│ SMA         │                         3.81 │
│ LGMD        │                         4.12 │
└─────────────┴──────────────────────────────┘

Average Encounters per Participant by Disease and Year:
┌─────────────┬──────┬──────┬──────┐
│ Disease     │ 2022 │ 2023 │ 2024 │
├─────────────┼──────┼──────┼──────┤
│ DMD         │ 1.45 │ 1.52 │ 1.55 │
│ SMA         │ 1.20 │ 1.28 │ 1.33 │
│ LGMD        │ 1.35 │ 1.40 │ 1.37 │
└─────────────┴──────┴──────┴──────┘
```

### 5. Subsequent Visits (Enrolled Patients)

**Operational Data Entry Tracking**

Shows **subsequent visit counts** for enrolled patients (those with all required forms: demographics, diagnosis, and encounter). This tracks follow-up data entry activity by hospital teams, **excluding the initial enrollment encounter**.

**Key Differences Between Metrics:**
- **Encounters** (`--metric encounters`): ALL encounter forms in the system (enrolled + non-enrolled patients, includes first encounters)
- **Visits** (`--metric visits`): ONLY subsequent encounters for enrolled patients (excludes first encounter at enrollment)

**What counts as a subsequent visit:**
- Initial enrollment encounter: Does NOT count (enrollment is tracked separately)
- Each follow-up encounter form: +1 visit
- Only counts if patient has demographics_maindata, diagnosis_maindata, AND encounter_maindata (enrolled)
- First encounter per patient (chronologically) is automatically excluded

**Use Case:**
Track ongoing data collection efforts. The initial enrollment is already tracked in enrollment metrics, so this focuses on subsequent data entry success after enrollment.

**Example Output:**
```
Subsequent Visits (Enrolled Patients)
Subsequent encounter forms after initial enrollment (excludes first encounter)

Total Enrolled Patients: 2,691
Total Subsequent Visits: 9,654
Average Subsequent Visits per Enrolled Patient: 3.59

Subsequent Visits by Year:
┌──────┬───────────────────┐
│ Year │ Subsequent Visits │
├──────┼───────────────────┤
│ 2022 │             2,800 │
│ 2023 │             3,400 │
│ 2024 │             3,454 │
└──────┴───────────────────┘

Subsequent Visits by Disease:
┌─────────────┬───────────────────┐
│ Disease     │ Subsequent Visits │
├─────────────┼───────────────────┤
│ DMD         │             4,347 │
│ SMA         │             1,615 │
│ LGMD        │             2,758 │
└─────────────┴───────────────────┘

Subsequent Visits by Registry:
┌─────────────┬───────────────────┐
│ Registry    │ Subsequent Visits │
├─────────────┼───────────────────┤
│ DataHub     │             6,809 │
│ USNDR       │             2,845 │
└─────────────┴───────────────────┘

Subsequent Visits by Disease and Year:
┌─────────────┬──────┬──────┬──────┐
│ Disease     │ 2022 │ 2023 │ 2024 │
├─────────────┼──────┼──────┼──────┤
│ DMD         │ 1,400│ 1,600│ 1,347│
│ SMA         │   650│   520│   445│
│ LGMD        │   750│ 1,280│ 1,662│
└─────────────┴──────┴──────┴──────┘
```

**Use Case:**
Track ongoing follow-up data collection. Shows operational success in capturing subsequent visits after initial enrollment, which is critical for longitudinal data quality.

---

## Architecture

### Design Decisions

1. **CLI-based**: Quick terminal access without opening Python/Jupyter
2. **Static metrics**: Common statistics that are frequently needed
3. **Registry filtering**: Support for multi-registry environments (MOVR DataHub, USNDR, or all)
4. **Disease filtering**: Filter reports to specific diseases (DMD, SMA, ALS, LGMD, BMD, FSHD, Pompe)
5. **Flexible output**: Choose all metrics or specific ones

### Data Requirements

**Required tables:**
- `demographics_maindata`: For participant enrollment and disease info
- `encounter_maindata`: For encounter counts and dates

**Optional columns:**
- `REGISTRY`: For multi-registry filtering (defaults to all data if missing)
- `ENROLLMENT_DATE`: For recruitment analysis (tries alternatives)
- `ENCOUNTER_DATE`: For temporal analysis (tries alternatives)

### Alternative Column Names

The command automatically tries alternative column names:

| Standard | Alternatives |
|----------|-------------|
| `ENROLLMENT_DATE` | `ENROLL_DATE`, `CONSENT_DATE`, `FIRST_VISIT_DATE` |
| `ENCOUNTER_DATE` | `VISIT_DATE`, `CASE_DATE`, `DATE` |

---

## Implementation Details

### Class: `SummaryReporter`

**Location**: `src/movr/cli/commands/summary.py`

**Key Methods:**
- `load_data()`: Load demographics and encounter tables
- `filter_by_registry()`: Apply registry filter (DataHub/USNDR/all)
- `filter_by_disease()`: Apply disease filter (DMD/SMA/ALS/etc.)
- `get_enrollment_by_disease()`: Count unique participants per disease
- `get_annual_recruitment()`: Count new enrollments per year per disease
- `get_encounter_summary()`: Count total encounters overall and by year
- `get_encounters_by_disease_year()`: Count encounters by disease and year
- `get_avg_encounters_per_participant_disease()`: Calculate average encounters per participant by disease
- `get_avg_encounters_per_participant_disease_year()`: Calculate average by disease and year
- `get_enrolled_patients()`: Get list of patients with all required forms (enrolled patients)
- `get_enrolled_encounters_summary()`: Count encounters for enrolled patients only with multiple breakdowns

**Note:** All methods respect both registry and disease filters when specified.

### Error Handling

- Gracefully handles missing columns (tries alternatives)
- Shows warning if data not available
- Suggests running `movr convert` if tables missing

---

## Common Use Cases

### 1. Quick Overview Before Meeting

```bash
movr summary
```

Get all key metrics in one shot for presentations or discussions.

### 2. Check Specific Metric

```bash
movr summary --metric enrollment
```

Quick check of current enrollment numbers by disease.

### 3. Annual Report Data

```bash
movr summary --metric recruitment
```

Get yearly recruitment trends for annual reports.

### 4. Monitor Data Collection

```bash
movr summary --metric encounters
```

Check encounter collection patterns and completeness.

### 5. Multi-Registry Comparison

```bash
movr summary --registry datahub > datahub_summary.txt
movr summary --registry usndr > usndr_summary.txt
```

Generate separate summaries for comparison.

### 6. Track Operational Data Entry

```bash
movr summary --metric visits
```

Track how many encounter forms have been successfully entered for enrolled patients. Perfect for reporting to operations teams about data collection progress.

### 7. Disease-Specific Reports

```bash
# DMD enrollment and visits only
movr summary --disease DMD --metric visits

# SMA annual recruitment trends
movr summary --disease SMA --metric recruitment

# ALS encounter patterns
movr summary --disease ALS --metric encounters
```

Filter all metrics to a specific disease for disease-specific reporting and analysis.

---

## Future Enhancements

Potential additions (not yet implemented):

- **Export formats**: `--output json`, `--output csv`, `--output excel`
- **Date ranges**: `--start-date`, `--end-date`
- **Site-level stats**: Breakdown by site/center
- **Longitudinal metrics**: Follow-up time, retention rates
- **Comparison mode**: Compare two time periods
- **Visualization**: `--plot` flag to generate charts

---

## Related Commands

- `movr validate`: Data quality checks
- `movr status`: Configuration and file status
- `movr convert`: Excel to Parquet conversion

---

## Examples

### Example 1: Daily Check

```bash
# Quick morning check
movr summary --metric enrollment

# Output shows current enrollment counts
```

### Example 2: Monthly Report

```bash
# Generate full summary for monthly report
movr summary > monthly_summary_2024_11.txt

# Email or share the text file
```

### Example 3: Targeted Analysis

```bash
# Just check encounter patterns
movr summary --metric encounters

# Just check recruitment trends
movr summary --metric recruitment
```

---

**Last Updated**: 2025-11-20
**Created By**: Andre Daniel Paredes
**Maintained By**: Andre Daniel Paredes
