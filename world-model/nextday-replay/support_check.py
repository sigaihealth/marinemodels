"""After scoring, check whether additional underway camera samples could close the spatial gap.
Only metadata are needed. This diagnostic never changes a probability or choice.
"""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

from pairs import km


def support(out, meta):
    assert (
        hashlib.sha256(meta.read_bytes()).hexdigest()
        == json.loads((out / "emulator.json").read_text())["hashes"]["input/broad.csv"]
    )
    t = pd.read_csv(out / "blind.csv")
    a = pd.read_csv(meta, low_memory=False)
    a = a[a.cruise.isin(t.cruise.unique()) & (a.sample_type == "underway")].copy()
    tags = a.filter(regex="^tag").fillna("").apply(lambda x: x.str.strip().str.lower())
    valid = (
        (a["skip"] == 0)
        & (a.trigger_selection == 3)
        & a.ml_analyzed.between(0.1, 5)
        & (a.n_images >= 10)
        & a.latitude.between(33, 46)
        & a.longitude.between(-78, -63)
        & tags.eq("ecomon").any(axis=1)
    )
    valid &= ~((tags != "") & (tags != "ecomon")).any(axis=1)
    a = a[valid].copy()
    a["img"] = pd.to_datetime(a.sample_time, utc=True)
    h = pd.read_csv(out / "history.csv")
    p = pd.read_csv(out / "pairs.csv").set_index("pid")
    res = []
    for (cr, day), g in t.groupby(["cruise", "date"]):
        issue = pd.Timestamp(g.iloc[0].issue)
        prev = a[
            (a.cruise == cr)
            & (issue - a.img).between(pd.Timedelta(hours=1), pd.Timedelta(hours=36))
        ]
        prior = h[(h.cruise == cr) & (h.date == day)]
        z = p.loc[prior.pid]
        assert (len(z) >= 2) == g.usable.all()
        for r in g.itertuples():
            used = np.nan
            if len(z):
                used = km(r.lat, r.lon, z.imglat, z.imglon).min()
                assert abs(r.min_dist - used) < 1e-6
            all_dist = km(r.lat, r.lon, prev.latitude, prev.longitude)
            res.append(
                {
                    "cruise": cr,
                    "date": day,
                    "station": r.station,
                    "row": r.row,
                    "lat": r.lat,
                    "lon": r.lon,
                    "used_bins": len(z),
                    "underway_bins": len(prev),
                    "paired_km": used,
                    "underway_km": all_dist.min() if len(prev) >= 2 else np.nan,
                    "changed": (r.rank_Ocean <= 2) != (r.rank_Images <= 2),
                }
            )
    return pd.DataFrame(res)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--output", type=Path, default=Path("output"))
    cli.add_argument("--metadata", type=Path, default=Path("input/broad.csv"))
    cli.add_argument("--save", type=Path, default=Path("distances.csv"))
    args = cli.parse_args()
    df = support(args.output, args.metadata)
    df.to_csv(args.save, index=False)
    for n, v in [
        ("paired", df.paired_km),
        ("all", df.underway_km),
        ("all on same days", df.loc[df.paired_km.notna(), "underway_km"]),
    ]:
        print(
            n,
            "candidates",
            v.count(),
            "median km",
            round(v.median(), 2),
            "within 50 km",
            v.le(50).sum(),
            "within 25 km",
            v.le(25).sum(),
        )
    print(
        "Changed stations",
        df.changed.sum(),
        "within 50 km using paired",
        df.loc[df.changed, "paired_km"].le(50).sum(),
    )
    print(df.groupby("cruise")[["paired_km", "underway_km"]].median())
