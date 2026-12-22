"""
Write a small made-up release package with the same layout as a real one.

Every value is invented. Use it to learn the workflow, run the example notebook and
test code before you have data, and in CI, where real data must never go.
"""

from __future__ import annotations

import hashlib
import json
from datetime import date, timedelta
from pathlib import Path
from typing import Union

import numpy as np
import pandas as pd

STAMP = "20990101_000000"
DISEASES = {"DMD": 30, "SMA": 22, "ALS": 45, "LGMD": 12, "BMD": 11, "FSHD": 11, "Pompe": 6}
DRUGS = ["Prednisone", "Deflazacort", "Riluzole", "Edaravone", "Lisinopril", "Vitamin D"]


def _md5(path: Path) -> str:
    return hashlib.md5(path.read_bytes()).hexdigest()


def _day(d: date) -> str:
    return d.isoformat()


def make_demo_release(out_dir: Union[str, Path], seed: int = 7) -> Path:
    """Create a made-up package in ``out_dir`` and return its folder.

    >>> from movr.release import make_demo_release, open_release
    >>> rel = open_release(make_demo_release("data/demo_release"))  # doctest: +SKIP
    """
    rng = np.random.default_rng(seed)
    pkg = Path(out_dir) / f"demo_multidisease_r1.0_{STAMP}"
    csv = pkg / f"csv_{STAMP}"
    csv.mkdir(parents=True, exist_ok=True)

    parts, visits, enc, meds, demo, diag = [], [], [], [], [], []
    n = 0
    for disease, count in DISEASES.items():
        for _ in range(count):
            n += 1
            person = hashlib.sha1(f"demo-person-{n}".encode()).hexdigest()[:16]
            site = f"DEMO{1 + n % 5:02d}"
            fac = f"{site}-{n:03d}"
            dob = date(1945, 1, 1) + timedelta(days=int(rng.integers(0, 365 * 60)))
            baseline = date(2019, 1, 15) + timedelta(days=int(rng.integers(0, 365 * 4)))
            history = "No"
            enrollments = [(fac, "Yes", 0)]
            # Every fifth participant has an earlier USNDR enrollment linked to them
            if n % 5 == 0 and disease in ("DMD", "SMA", "ALS", "BMD"):
                history = "Yes, from a linked USNDR enrollment"
                enrollments.append(
                    (f"{site}-U{n:03d}", "No, earlier USNDR enrollment of the same person", -1)
                )
            for efac, counted, era in enrollments:
                parts.append(
                    {
                        "FACPATID": efac,
                        "Count_As_Participant": counted,
                        "MDA_Person_ID": person,
                        "Disease": disease,
                        "Site": site,
                        "Baseline_Date": _day(baseline),
                        "Enrollment_Date_As_Recorded": _day(baseline),
                        "USNDR_History": history,
                        "Site_Back_Entered_History": "No",
                        "Visits_Included": 0,
                        "Data_Quality": "No issues",
                        "Issues": "",
                        "In_2025_2026_Cohort": "Yes" if era == 0 else "No",
                    }
                )
                demo.append(
                    {
                        "CASE_ID": "1",
                        "PATIENT_DISPLAY_ID": str(n),
                        "SCHEDULED_FORM_NAME": "Demographics",
                        "FACILITY_DISPLAY_ID": site,
                        "FACPATID": efac,
                        "dstype": disease,
                        "gender": rng.choice(["Male", "Female"]),
                        "dob": _day(dob),
                    }
                )
                diag.append(
                    {
                        "CASE_ID": "1",
                        "PATIENT_DISPLAY_ID": str(n),
                        "SCHEDULED_FORM_NAME": f"{disease} Diagnosis",
                        "FACILITY_DISPLAY_ID": site,
                        "FACPATID": efac,
                        "dstype": disease,
                    }
                )
                if era == -1:
                    dates = [baseline - timedelta(days=int(d)) for d in (2900, 2500)]
                    source = "USNDR"
                else:
                    k = int(rng.integers(1, 6))
                    dates = [
                        baseline + timedelta(days=int(180 * i + rng.integers(0, 60)))
                        for i in range(k)
                    ]
                    dates[0] = baseline
                    source = "MOVR Data Hub (2019 on)"
                wgt = float(rng.normal(45 if disease in ("DMD", "SMA") else 75, 12))
                lbs = n % 3 == 0  # some sites record pounds, as in the real data
                for i, d in enumerate(dates, start=1):
                    form = f"{disease} Encounter"
                    visits.append(
                        {
                            "FACPATID": efac,
                            "MDA_Person_ID": person,
                            "CASE_ID": str(i),
                            "SCHEDULED_FORM_NAME": form,
                            "Visit_Date": _day(d),
                            "Include": "Yes",
                            "Reason_Not_Included": "",
                            "Visit_Source": source,
                            "Same_Date_Group": "",
                            "Issues": "",
                        }
                    )
                    wgt += float(rng.normal(0.8, 1.5))
                    enc.append(
                        {
                            "CASE_ID": str(i),
                            "PATIENT_DISPLAY_ID": str(n),
                            "SCHEDULED_FORM_NAME": form,
                            "FACILITY_DISPLAY_ID": site,
                            "FACPATID": efac,
                            "dstype": disease,
                            "encntdt": _day(d),
                            "wgt": round(wgt * 2.2046, 1) if lbs else round(wgt, 1),
                            "wgt.U": "lbs" if lbs else "kg",
                            "height": round(float(rng.normal(150, 20)), 1),
                            "alsfrstl": (
                                int(max(0, 44 - 3 * i - rng.integers(0, 4)))
                                if disease == "ALS"
                                else None
                            ),
                        }
                    )
                    if rng.random() < 0.5:
                        meds.append(
                            {
                                "CASE_ID": str(i),
                                "PATIENT_DISPLAY_ID": str(n),
                                "SCHEDULED_FORM_NAME": form,
                                "FACILITY_DISPLAY_ID": site,
                                "FACPATID": efac,
                                "medname": rng.choice(DRUGS),
                                "medstdt": _day(d - timedelta(days=30)),
                            }
                        )
    # One copied form, marked Include = No, as in a real release
    dup = dict(visits[0], Include="No", Reason_Not_Included="Copy of another form on the same date")
    dup["CASE_ID"] = "99"
    visits.append(dup)
    enc.append(dict(enc[0], CASE_ID="99"))

    p = pd.DataFrame(parts)
    v = pd.DataFrame(visits)
    p["Visits_Included"] = (
        p["FACPATID"].map(v[v["Include"] == "Yes"].groupby("FACPATID").size()).fillna(0).astype(int)
    )
    combo = pd.DataFrame(meds).assign(StandardName=lambda d: d["medname"].str.upper())
    tables = {
        "companion_participants": p,
        "companion_visits": v,
        "companion_issue_definitions": pd.DataFrame(
            [
                {
                    "Issue": "DEMO_ONLY",
                    "Applies to": "Nothing",
                    "What it means": "Made-up data",
                    "What MDA did": "Nothing",
                    "Count": 0,
                    "Counted among": "n/a",
                }
            ]
        ),
        "demographics_maindata": pd.DataFrame(demo),
        "diagnosis_maindata": pd.DataFrame(diag),
        "encounter_maindata": pd.DataFrame(enc),
        "encounter_medication": pd.DataFrame(meds),
        "combo_drugs": combo,
    }
    for name, df in tables.items():
        df.to_csv(csv / f"{name}.csv", index=False)

    labels = {
        "encntdt": ("Encounter date", "Date of the clinic visit"),
        "wgt": ("Weight", "Body weight at the visit, in the unit in wgt.U"),
        "wgt.U": ("Weight unit", "kg or lbs"),
        "height": ("Height (cm)", "Height at the visit"),
        "alsfrstl": ("ALSFRS-R total score", "ALS Functional Rating Scale, revised"),
        "dob": ("Date of birth", "Shifted with the participant's other dates"),
        "gender": ("Gender", "Gender as recorded"),
        "medname": ("Medication name", "Medication recorded at the visit"),
        "StandardName": ("Standard medication name", "RxNorm-normalized name"),
    }
    dict_path = pkg / f"MultiDisease_data_dictionary_{STAMP}.xlsx"
    with pd.ExcelWriter(dict_path) as xw:
        clinical = [t for t in tables if not t.startswith("companion_")]
        pd.DataFrame(
            {
                "Sheet Number": range(2, 2 + len(clinical)),
                "Table Name": clinical,
                "Description": [f"Data dictionary for {t}" for t in clinical],
            }
        ).to_excel(xw, sheet_name="Table_of_Contents", index=False)
        pd.DataFrame(
            {
                "Column_Name": [
                    "Field_Name",
                    "Display_Label",
                    "Description",
                    "Field_Type",
                    "Unique_Values",
                ],
                "Definition": ["Column name", "Label", "Description", "Type", "Distinct values"],
            }
        ).to_excel(xw, sheet_name="Column_Definitions", index=False)
        for t in clinical:
            df = tables[t]
            pd.DataFrame(
                [
                    {
                        "Field_Name": c,
                        "Display_Label": labels.get(c, (c, ""))[0],
                        "Description": labels.get(c, ("", c))[1],
                        "Field_Type": str(df[c].dtype),
                        "Unique_Values": int(df[c].nunique()),
                    }
                    for c in df.columns
                ]
            ).to_excel(xw, sheet_name=t, index=False)

    counted = p[p["Count_As_Participant"] == "Yes"]
    files = [{"filename": dict_path.name, "type": "Data Dictionary", "md5_hash": _md5(dict_path)}]
    for f in sorted(csv.glob("*.csv")):
        files.append({"filename": f"{csv.name}/{f.name}", "type": "CSV", "md5_hash": _md5(f)})
    manifest = {
        "release": {
            "name": "MOVR demo package (made-up data)",
            "version": "1.0",
            "status": "demo",
            "data_cutoff": "2025-04-01",
            "citation": "Made-up demonstration data. Not for citation.",
            "people": int(len(counted)),
            "records": int(len(p)),
            "visits": int((v["Include"] == "Yes").sum()),
        },
        "export_configuration": {"profile": {"name": "demo"}},
        "cohort_definition": {"diseases": list(DISEASES)},
        "files_included": files,
    }
    (pkg / f"MultiDisease_export_manifest_{STAMP}.json").write_text(
        json.dumps(manifest, indent=2), encoding="utf-8"
    )
    (pkg / "README.txt").write_text(
        "MOVR demo package. Every value in it is made up.\n"
        "It has the same layout as a real MOVR release package, so code written against\n"
        "it runs on the real data unchanged.\n",
        encoding="utf-8",
    )
    return pkg
