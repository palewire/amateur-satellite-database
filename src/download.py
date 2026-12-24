"""Download the amateur satellite data from SatNOGS and JE9PEL."""

import click
import pandas as pd


@click.group()
def cli() -> None:
    """Download satellite data."""


@cli.command()
def satnogs() -> None:
    """Download data from the SatNOGS database."""
    url = "https://db.satnogs.org/api/satellites.json"
    df = pd.read_json(url)
    df.norad_cat_id = df.norad_cat_id.astype(int, errors="ignore")
    df.to_csv("./data/satnogs.csv", index=False)
    df.to_json("./data/satnogs.json", orient="records", indent=2)


@cli.command()
def je9pel() -> None:
    """Download data from JE9PEL's website."""
    # Download the data
    url = "https://www.ne.jp/asahi/hamradio/je9pel/satslist.csv"
    fields = [
        "name",
        "norad_id",
        "uplink",
        "downlink",
        "beacon",
        "mode",
        "callsign",
        "status",
    ]
    df = pd.read_csv(
        url,
        delimiter=";",
        header=None,
        names=fields,
        dtype=str,
        on_bad_lines="warn",
        engine="python",
    )

    # Strip all whitespace
    for c in df.columns:
        df[c] = df[c].str.strip()

    # Lowercase all the statuses
    df.status = df.status.str.lower()

    # Merge in SatNOGS ids
    satnogs = pd.read_csv(
        "./data/satnogs.csv",
        usecols=["sat_id", "norad_cat_id", "status"],
        dtype=str,
        engine="python",
    ).rename(
        columns={
            "sat_id": "satnogs_id",
            "norad_cat_id": "norad_id",
            "status": "satnogs_status",
        }
    )
    satnogs = satnogs[~pd.isnull(satnogs.norad_id)].copy()
    satnogs.norad_id = satnogs.norad_id.str.replace(".0", "", regex=False)
    merged = df.merge(satnogs, on="norad_id", how="left")
    assert len(merged) == len(df)

    # JE9PEL sometimes keeps a satellite active after it has burned up. When
    # SatNOGS says it re-entered, believe SatNOGS.
    reentered = (merged.status == "active") & (merged.satnogs_status == "re-entered")
    merged.loc[reentered, "status"] = "re-entered"
    merged = merged.drop(columns=["satnogs_status"])

    # Write out
    merged.to_csv("./data/amsat-all-frequencies.csv", index=False)
    merged.to_json("./data/amsat-all-frequencies.json", orient="records", indent=2)

    # Filter to active, then write that out
    active_df = merged[merged.status == "active"].drop(["status"], axis=1).copy()
    active_df.to_csv("./data/amsat-active-frequencies.csv", index=False)
    active_df.to_json(
        "./data/amsat-active-frequencies.json", orient="records", indent=2
    )


if __name__ == "__main__":
    cli()
