import json

import pandas as pd
import pytest
from click.testing import CliRunner

from src import download


@pytest.fixture
def data_dir(tmp_path, monkeypatch):
    """Run each test inside a temporary folder that has an empty data folder."""
    (tmp_path / "data").mkdir()
    monkeypatch.chdir(tmp_path)
    return tmp_path / "data"


@pytest.mark.unit
def test_satnogs_writes_csv_and_json(data_dir, monkeypatch):
    fake = pd.DataFrame({
        "sat_id": ["AAA", "BBB"],
        "norad_cat_id": [25544.0, 43017.0],
        "name": ["x", "y"],
    })
    monkeypatch.setattr(download.pd, "read_json", lambda url: fake)
    result = CliRunner().invoke(download.cli, ["satnogs"])
    assert result.exit_code == 0, result.output
    assert (data_dir / "satnogs.csv").exists()
    records = json.loads((data_dir / "satnogs.json").read_text())
    assert [r["sat_id"] for r in records] == ["AAA", "BBB"]


@pytest.mark.unit
def test_je9pel_merges_ids_and_filters_active(data_dir, monkeypatch):
    (data_dir / "satnogs.csv").write_text(
        "sat_id,norad_cat_id,status\nAAA,25544.0,alive\n"
    )
    fake = pd.DataFrame({
        "name": [" ISS ", "OLD"],
        "norad_id": ["25544", "99999"],
        "uplink": ["", ""],
        "downlink": ["", ""],
        "beacon": ["", ""],
        "mode": ["", ""],
        "callsign": ["", ""],
        "status": [" Active ", "Inactive"],
    })
    monkeypatch.setattr(download.pd, "read_csv", _fake_read_csv(fake))
    result = CliRunner().invoke(download.cli, ["je9pel"])
    assert result.exit_code == 0, result.output
    everything = pd.read_csv(data_dir / "amsat-all-frequencies.csv", dtype=str)
    active = pd.read_csv(data_dir / "amsat-active-frequencies.csv", dtype=str)
    assert len(everything) == 2
    assert list(active.name) == ["ISS"]
    assert list(active.satnogs_id) == ["AAA"]
    assert "status" not in active.columns


@pytest.mark.unit
def test_je9pel_trusts_satnogs_about_reentry(data_dir, monkeypatch):
    (data_dir / "satnogs.csv").write_text(
        "sat_id,norad_cat_id,status\nAAA,25544.0,alive\nBBB,48868.0,re-entered\n"
    )
    fake = pd.DataFrame({
        "name": ["ISS", "MO-112"],
        "norad_id": ["25544", "48868"],
        "uplink": ["", ""],
        "downlink": ["", ""],
        "beacon": ["", ""],
        "mode": ["", ""],
        "callsign": ["", ""],
        "status": ["active", "active"],
    })
    monkeypatch.setattr(download.pd, "read_csv", _fake_read_csv(fake))
    result = CliRunner().invoke(download.cli, ["je9pel"])
    assert result.exit_code == 0, result.output
    everything = pd.read_csv(data_dir / "amsat-all-frequencies.csv", dtype=str)
    active = pd.read_csv(data_dir / "amsat-active-frequencies.csv", dtype=str)
    assert dict(zip(everything.name, everything.status, strict=True)) == {
        "ISS": "active",
        "MO-112": "re-entered",
    }
    assert list(active.name) == ["ISS"]


def _fake_read_csv(fake):
    """Return a stand-in for pandas.read_csv that serves the fake JE9PEL table."""
    real = pd.read_csv

    def fake_read_csv(path, *args, **kwargs):
        if str(path).startswith("http"):
            return fake.copy()
        return real(path, *args, **kwargs)

    return fake_read_csv
