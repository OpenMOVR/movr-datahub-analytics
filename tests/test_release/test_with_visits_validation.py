from pathlib import Path

import pandas as pd
import pytest

from movr.release import make_demo_release, open_release


@pytest.mark.parametrize("table", ["encounter_maindata", "encounter_maindata.csv"])
def test_with_visits_rejects_duplicate_encounter_maindata(
    tmp_path: Path, table: str
) -> None:
    """Reject duplicate visit keys for both names of the main encounter table."""
    root = make_demo_release(tmp_path)
    release = open_release(root)
    data = release.read("encounter_maindata")
    pd.concat([data, data.iloc[[0]]], ignore_index=True).to_csv(
        release.csv_dir / "encounter_maindata.csv", index=False
    )

    release = open_release(root)
    with pytest.raises(pd.errors.MergeError):
        release.with_visits(table)
