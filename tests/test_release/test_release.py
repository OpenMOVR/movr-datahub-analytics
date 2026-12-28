"""Tests for movr.release, run against the made-up demo package only."""

import json
import subprocess
from pathlib import Path

import pandas as pd
import pytest

from movr.release import (
    ReleaseError,
    make_demo_release,
    open_release,
    suppress_small,
)


@pytest.fixture(scope="module")
def rel(tmp_path_factory):
    return open_release(make_demo_release(tmp_path_factory.mktemp("demo")))


def test_opens_package_or_csv_folder(rel):
    again = open_release(rel.csv_dir)
    assert again.package_dir == rel.package_dir
    assert rel.tables[0].startswith("companion_")


def test_not_a_package(tmp_path):
    with pytest.raises(ReleaseError):
        open_release(tmp_path)


def test_check_passes(rel):
    report = rel.check()
    assert report["passed"].all(), report[~report["passed"]]


def test_check_catches_a_changed_file(tmp_path):
    pkg = make_demo_release(tmp_path)
    r = open_release(pkg)
    target = next(r.csv_dir.glob("encounter_medication.csv"))
    target.write_text(target.read_text() + "\n", encoding="utf-8")
    report = open_release(pkg).check()
    assert not report["passed"].all()


def test_check_fails_without_a_manifest(tmp_path):
    pkg = make_demo_release(tmp_path)
    r = open_release(pkg)
    next(pkg.glob("*export_manifest*.json")).unlink()
    (r.csv_dir / "encounter_medication.csv").unlink()
    report = open_release(pkg).check()
    assert not report["passed"].all()


def test_participants_one_row_each(rel):
    p = rel.participants()
    assert p["MDA_Person_ID"].is_unique
    assert len(p) == rel.info["people"]
    assert (p["Count_As_Participant"] == "Yes").all()


def test_visits_drop_copies_and_match_manifest(rel):
    v = rel.visits()
    assert (v["Include"] == "Yes").all()
    assert len(v) == rel.info["visits"]


def test_groups(rel):
    everyone = rel.visits("everyone")
    no_usndr = rel.visits("without_usndr")
    only = rel.participants("datahub_only")
    assert (no_usndr["Visit_Source"] != "USNDR").all()
    assert len(no_usndr) < len(everyone)
    assert (only["USNDR_History"] == "No").all()
    assert len(rel.participants("without_usndr")) == len(rel.participants())
    with pytest.raises(ValueError):
        rel.participants("nobody")


def test_with_visits_one_row_per_visit(rel):
    enc = rel.with_visits("encounter_maindata")
    assert len(enc) == len(rel.visits())
    assert {"MDA_Person_ID", "Disease", "Visit_Date", "wgt"} <= set(enc.columns)


def test_with_visits_rejects_enrollment_table(rel):
    with pytest.raises(ReleaseError):
        rel.with_visits(rel.read("demographics_maindata").drop(columns="CASE_ID"))


def test_add_person_keeps_linked_enrollments(rel):
    demo = rel.add_person("demographics_maindata")
    assert demo["MDA_Person_ID"].nunique() == len(rel.participants())
    assert len(demo) == len(rel.read("companion_participants"))


def test_timeline_negative_for_earlier_history(rel):
    t = rel.timeline()
    usndr = t[t["Visit_Source"] == "USNDR"]
    assert (usndr["years_from_baseline"] < 0).all()
    assert (t[t["Visit_Source"] != "USNDR"]["years_from_baseline"] >= 0).all()


def test_add_age(rel):
    aged = rel.add_age(rel.visits())
    assert aged["age_years"].between(0, 120).all()


def test_ids_stay_text(rel):
    v = rel.read("companion_visits")
    assert v["CASE_ID"].map(type).eq(str).all()


def test_summary_totals(rel):
    s = rel.summary()
    assert s.loc["Total", "Participants"] == len(rel.participants())
    assert s.loc["Total", "Visits"] == len(rel.visits())


def test_dictionary_search(rel):
    hits = rel.search("weight")
    assert "wgt" in set(hits["Field_Name"])
    assert set(rel.search("WEIGHT")["Field_Name"]) == set(hits["Field_Name"])


def test_suppress_small():
    s = pd.Series([0, 3, 10, 11, 1500])
    assert suppress_small(s).tolist() == ["0", "<11", "<11", "11", "1,500"]


def test_demo_is_labeled_made_up(rel):
    manifest = next(rel.package_dir.glob("*manifest*.json"))
    assert "made-up" in json.loads(manifest.read_text())["release"]["name"]


ROOT = Path(__file__).resolve().parents[2]


def _tracked_notebooks():
    """Notebooks git tracks, or every notebook when git is not available."""
    try:
        out = subprocess.run(
            ["git", "ls-files", "*.ipynb"], cwd=ROOT, capture_output=True, text=True, check=True
        ).stdout.split()
        return sorted(ROOT / p for p in out)
    except (OSError, subprocess.CalledProcessError):
        return sorted(ROOT.glob("notebooks/*.ipynb"))


@pytest.mark.parametrize("nb", _tracked_notebooks(), ids=lambda p: p.name)
def test_committed_notebooks_have_no_outputs(nb):
    """Outputs can hold participant data, so notebooks are committed cleared."""
    cells = json.loads(nb.read_text(encoding="utf-8"))["cells"]
    for cell in cells:
        if cell.get("cell_type") == "code":
            assert not cell.get("outputs"), f"{nb.name} has saved outputs, clear them"
            assert cell.get("execution_count") is None
