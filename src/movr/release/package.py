"""
Read a MOVR Data Hub release package, the folder MDA delivers to an approved researcher.

A package holds a README, a manifest, a data dictionary, the companion tables and a
``csv_YYYYMMDD_HHMMSS`` folder with one CSV per table. This module reads the CSV folder
and applies the rules in the Data Guide, so every analysis counts the same participants
and visits.

The Data Guide's five steps map to these methods.

1. Count participants, :meth:`Release.participants`
2. Keep the visits to use, :meth:`Release.visits`
3. Join the clinical data, :meth:`Release.with_visits` and :meth:`Release.add_person`
4. Group by ``MDA_Person_ID``, done by both of the above
5. Measure time from ``Baseline_Date``, :meth:`Release.timeline`
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Union

import pandas as pd

VISIT_KEY = ["FACPATID", "CASE_ID", "SCHEDULED_FORM_NAME"]
ID_COLUMNS = VISIT_KEY + ["MDA_Person_ID", "PATIENT_DISPLAY_ID", "FACILITY_DISPLAY_ID"]

GROUPS = ("everyone", "datahub_only", "without_usndr")
"""The three ways to use a release, from the Data Guide.

``everyone``
    Every counted participant and every visit marked ``Include`` = Yes.
``datahub_only``
    MOVR Data Hub participants with no USNDR history (``USNDR_History`` = No).
``without_usndr``
    Every counted participant, without the visits whose ``Visit_Source`` is USNDR.
"""

DISEASE_ORDER = ["DMD", "SMA", "ALS", "LGMD", "BMD", "FSHD", "Pompe"]

PathLike = Union[str, Path]


class ReleaseError(Exception):
    """Raised when a folder is not a release package or is missing a file."""


def _md5(path: Path) -> str:
    h = hashlib.md5()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _find_csv_dir(path: Path) -> Path:
    if (path / "companion_participants.csv").exists():
        return path
    candidates = sorted(p for p in path.glob("csv_*") if p.is_dir())
    if not candidates:
        raise ReleaseError(
            f"No companion_participants.csv or csv_ folder found in {path}. "
            "Point open_release at the package folder or its csv_ folder."
        )
    return candidates[-1]


def suppress_small(counts, below: int = 11, label: str = "<11"):
    """Hide counts under ``below`` before a table leaves your secure environment.

    MDA publishes no count from 1 to 10. Zero stays as zero. Works on a Series or
    a DataFrame of counts and returns text, so use it last, on the table you share.
    """

    def one(x):
        if pd.isna(x):
            return x
        return label if 0 < x < below else f"{int(x):,}"

    if isinstance(counts, pd.DataFrame):
        return counts.apply(lambda col: col.map(one))
    return counts.map(one)


class Release:
    """One MOVR release package, read from disk.

    Use :func:`open_release` to create one.
    """

    def __init__(self, path: PathLike):
        path = Path(path).expanduser().resolve()
        if not path.exists():
            raise ReleaseError(f"Folder not found: {path}")
        self.csv_dir = _find_csv_dir(path)
        self.package_dir = (
            self.csv_dir.parent if self.csv_dir.name.startswith("csv_") else self.csv_dir
        )
        self._cache: Dict[str, pd.DataFrame] = {}
        self.manifest = self._read_manifest()

    def __repr__(self) -> str:
        info = self.info
        return (
            f"Release({info.get('name', 'unknown')!r}, version={info.get('version', '?')}, "
            f"tables={len(self.tables)}, folder={self.csv_dir.name!r})"
        )

    # Package metadata

    def _read_manifest(self) -> dict:
        found = sorted(self.package_dir.glob("*export_manifest*.json"))
        if not found:
            return {}
        with open(found[-1], encoding="utf-8") as f:
            return json.load(f)

    @property
    def info(self) -> dict:
        """Release name, version, data cutoff, expected counts and citation."""
        rel = dict(self.manifest.get("release", {}))
        rel.setdefault("diseases", self.manifest.get("cohort_definition", {}).get("diseases"))
        rel["profile"] = (
            self.manifest.get("export_configuration", {}).get("profile", {}).get("name")
        )
        return rel

    @property
    def citation(self) -> Optional[str]:
        """How to cite the data. Put it in every paper, poster and report."""
        return self.info.get("citation")

    @property
    def tables(self) -> List[str]:
        """Every table in the CSV folder, companion tables first."""
        names = sorted(p.stem for p in self.csv_dir.glob("*.csv"))
        return sorted(names, key=lambda n: (not n.startswith("companion_"), n))

    # Reading

    def read(self, name: str, columns: Optional[Iterable[str]] = None) -> pd.DataFrame:
        """Read one table. ID columns stay as text so leading zeros survive.

        Pass ``columns`` to read only some, which helps with the wide
        ``encounter_maindata``.
        """
        if name.endswith(".csv"):
            name = name[:-4]
        path = self.csv_dir / f"{name}.csv"
        if not path.exists():
            raise ReleaseError(f"No table {name!r} in {self.csv_dir.name}. See .tables")
        cols = None if columns is None else list(columns)
        cache_key = name if cols is None else f"{name}|{','.join(cols)}"
        if cache_key not in self._cache:
            usecols = None
            if cols is not None:
                wanted = set(cols) | set(VISIT_KEY)
                usecols = lambda c: c in wanted  # noqa: E731
            self._cache[cache_key] = pd.read_csv(
                path,
                dtype={c: str for c in ID_COLUMNS},
                usecols=usecols,
                low_memory=False,
            )
        return self._cache[cache_key].copy()

    # The five steps

    def _check_group(self, group: str) -> None:
        if group not in GROUPS:
            raise ValueError(f"group must be one of {GROUPS}, not {group!r}")

    def participants(self, group: str = "everyone") -> pd.DataFrame:
        """Step 1. One row per counted participant.

        Filters the Participants companion table to ``Count_As_Participant`` = Yes.
        ``group="datahub_only"`` also keeps ``USNDR_History`` = No.
        """
        self._check_group(group)
        p = self.read("companion_participants")
        p = p[p["Count_As_Participant"] == "Yes"]
        if group == "datahub_only":
            p = p[p["USNDR_History"] == "No"]
        return p.reset_index(drop=True)

    def visits(self, group: str = "everyone") -> pd.DataFrame:
        """Step 2. The visits to use, one row per encounter form.

        Keeps ``Include`` = Yes, which drops copies. Visits from a participant's linked
        enrollments are included and carry that participant's ``MDA_Person_ID``.
        """
        self._check_group(group)
        v = self.read("companion_visits")
        v = v[v["Include"] == "Yes"]
        if group == "without_usndr":
            v = v[v["Visit_Source"] != "USNDR"]
        people = self.participants(group)
        v = v[v["MDA_Person_ID"].isin(people["MDA_Person_ID"])]
        v = v.merge(people[["MDA_Person_ID", "Disease"]], on="MDA_Person_ID", how="left")
        return v.reset_index(drop=True)

    def with_visits(
        self,
        table: Union[str, pd.DataFrame],
        group: str = "everyone",
        columns: Optional[Iterable[str]] = None,
    ) -> pd.DataFrame:
        """Step 3 for visit tables. Join an ``encounter_*`` table to the visits to use.

        Joins on ``FACPATID``, ``CASE_ID`` and ``SCHEDULED_FORM_NAME``. The result has
        ``MDA_Person_ID``, ``Disease``, ``Visit_Date`` and ``Visit_Source`` on every row.
        ``encounter_maindata`` gives one row per visit. Repeat-group tables such as
        ``encounter_medication`` can give several.
        """
        name = table if isinstance(table, str) else None
        df = self.read(table, columns) if isinstance(table, str) else table.copy()
        missing = set(VISIT_KEY) - set(df.columns)
        if missing:
            raise ReleaseError(
                f"{name or 'This table'} has no {sorted(missing)}, so it is not a visit "
                "table. Use add_person for enrollment-level tables."
            )
        v = self.visits(group)[
            VISIT_KEY + ["MDA_Person_ID", "Disease", "Visit_Date", "Visit_Source"]
        ]
        validate = "one_to_one" if name == "encounter_maindata" else "one_to_many"
        return v.merge(df, on=VISIT_KEY, how="inner", validate=validate)

    def add_person(self, table: Union[str, pd.DataFrame], group: str = "everyone") -> pd.DataFrame:
        """Step 3 for enrollment tables. Add ``MDA_Person_ID`` and ``Disease``.

        For demographics, diagnosis, log, discontinuation and ``combo_drugs``. Joins on
        ``FACPATID`` and keeps rows of participants in ``group``, including rows from
        their linked enrollments.
        """
        df = self.read(table) if isinstance(table, str) else table.copy()
        ids = self.read("companion_participants")[["FACPATID", "MDA_Person_ID"]]
        people = self.participants(group)[["MDA_Person_ID", "Disease"]]
        ids = ids.merge(people, on="MDA_Person_ID", how="inner")
        drop = [c for c in ("MDA_Person_ID", "Disease") if c in df.columns]
        return df.drop(columns=drop).merge(ids, on="FACPATID", how="inner")

    def timeline(self, visits: Optional[pd.DataFrame] = None, group: str = "everyone"):
        """Step 5. Add ``years_from_baseline`` to each visit.

        Baseline is the participant's first MOVR Data Hub visit. Earlier visits, such
        as USNDR history, get negative years.
        """
        v = self.visits(group) if visits is None else visits.copy()
        start = self.participants(group).set_index("MDA_Person_ID")["Baseline_Date"]
        gap = pd.to_datetime(v["Visit_Date"]) - pd.to_datetime(v["MDA_Person_ID"].map(start))
        v["years_from_baseline"] = gap.dt.days / 365.25
        return v

    def add_age(self, df: pd.DataFrame, at: str = "Visit_Date") -> pd.DataFrame:
        """Add ``age_years`` at the date in column ``at``, from ``dob`` in demographics.

        In the standard (de-identified) version both dates are shifted by the same
        number of days, so the age is right. ``dob`` is blank for people aged 90 or over.
        """
        dob = self.read("demographics_maindata", ["dob"])[["FACPATID", "dob"]]
        out = df.drop(columns=[c for c in ("dob",) if c in df.columns]).merge(
            dob, on="FACPATID", how="left"
        )
        days = pd.to_datetime(out[at]) - pd.to_datetime(out["dob"])
        out["age_years"] = days.dt.days / 365.25
        return out.drop(columns="dob")

    # Summaries

    def summary(self, group: str = "everyone") -> pd.DataFrame:
        """Participants and visits by disease, with a total row."""
        p = self.participants(group)["Disease"].value_counts()
        v = self.visits(group)["Disease"].value_counts()
        out = pd.DataFrame({"Participants": p, "Visits": v}).fillna(0).astype(int)
        order = [d for d in DISEASE_ORDER if d in out.index]
        out = out.loc[order + [d for d in out.index if d not in order]]
        out.loc["Total"] = out.sum()
        out.index.name = "Disease"
        return out

    def check(self) -> pd.DataFrame:
        """Confirm the package arrived intact and loads to the published counts.

        Compares every file against its checksum in the manifest, then the participant
        and visit counts against the release. Returns one row per check. All should pass
        before you analyze.
        """
        rows = []
        if not self.manifest:
            detail = "missing, so files and counts were not checked"
            rows.append(("file", "export manifest", False, detail))
        for f in self.manifest.get("files_included", []):
            path = self.package_dir / f["filename"]
            ok = path.exists() and _md5(path) == f.get("md5_hash")
            rows.append(("file", f["filename"], ok, "" if ok else "missing or changed"))
        rel = self.info
        expected = {
            "participants": rel.get("people"),
            "visits": rel.get("visits"),
            "enrollments": rel.get("records"),
        }
        got = {
            "participants": len(self.participants()),
            "visits": len(self.visits()),
            "enrollments": len(self.read("companion_participants")),
        }
        for k, exp in expected.items():
            if exp is None:
                continue
            ok = int(exp) == got[k]
            rows.append(("count", k, ok, f"expected {int(exp):,}, found {got[k]:,}"))
        p = self.participants()
        rows.append(
            (
                "count",
                "one row per participant",
                p["MDA_Person_ID"].is_unique,
                "",
            )
        )
        return pd.DataFrame(rows, columns=["check", "item", "passed", "detail"])

    # Data dictionary

    def dictionary(self) -> pd.DataFrame:
        """The package's data dictionary as one table, one row per field per table."""
        found = sorted(self.package_dir.glob("*data_dictionary*.xlsx"))
        if not found:
            raise ReleaseError("No data dictionary in this package.")
        sheets = pd.read_excel(found[-1], sheet_name=None)
        frames = []
        for name, df in sheets.items():
            if name in ("Table_of_Contents", "Column_Definitions"):
                continue
            frames.append(df.assign(Table=name))
        out = pd.concat(frames, ignore_index=True)
        first = ["Table", "Field_Name", "Display_Label", "Description", "Field_Type"]
        return out[[c for c in first if c in out.columns] + [c for c in out if c not in first]]

    def search(self, term: str, table: Optional[str] = None) -> pd.DataFrame:
        """Find fields whose name, label or description contains ``term`` (any case)."""
        d = self.dictionary()
        if table:
            d = d[d["Table"] == table]
        pattern = re.escape(term)
        hit = pd.Series(False, index=d.index)
        for col in ("Field_Name", "Display_Label", "Description"):
            if col in d:
                hit |= d[col].astype(str).str.contains(pattern, case=False, na=False)
        return d[hit].reset_index(drop=True)


def open_release(path: PathLike) -> Release:
    """Open a release package folder, or its ``csv_`` folder.

    >>> rel = open_release("data/release")          # doctest: +SKIP
    >>> rel.check()                                 # doctest: +SKIP
    >>> rel.summary()                               # doctest: +SKIP
    """
    return Release(path)
