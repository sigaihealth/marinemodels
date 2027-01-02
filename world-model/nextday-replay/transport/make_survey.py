"""Form independent route and camera histories without reading tow abundance values."""

import hashlib
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path("sources")
TZ = "America/New_York"
INPUTS = {
    "transect.csv": "4a9477ebaf9942a4776c27e2eca56bc8001cc7ddbfb3bc9cb31624f943c0dada",
    "nets.csv": "54ff146b69243d6bbce1cddc2d7532e25fc44992b4bcccfb8e7a6ff0c9129e44",
    "tows.csv": "b1350dd33b5e25acd44adb783acacc81ce5228edd6705b481c279df97cc36f86",
}
KEY = ["cruise", "station", "cast"]


def distance(y, x, la, lo):
    a, b = np.radians(la - y), np.radians(lo - x)
    return 12742 * np.arcsin(
        np.sqrt(
            np.sin(a / 2) ** 2
            + np.cos(np.radians(y)) * np.cos(np.radians(la)) * np.sin(b / 2) ** 2
        )
    )


def timed(a):
    d = a.tow.dt.tz_convert(TZ).dt.tz_localize(None).dt.normalize()
    a["date"] = d.dt.strftime("%Y-%m-%d")
    a["issue"] = (d - pd.Timedelta(hours=6)).dt.tz_localize(TZ).dt.tz_convert("UTC")
    return a


def load():
    for n, digest in INPUTS.items():
        assert hashlib.sha256((ROOT / n).read_bytes()).hexdigest() == digest, n
    taxa = pd.read_csv(
        ROOT / "nets.csv",
        usecols=KEY + ["date_time_utc", "primary_flag", "taxon_name"],
        dtype={"cast": str},
    )
    inv = pd.read_csv(
        ROOT / "tows.csv",
        usecols=KEY
        + [
            "datetime_UTC_start",
            "latitude_start",
            "longitude_start",
            "primary_flag",
            "net_max_depth",
        ],
        dtype={"cast": str},
    )
    q = taxa[taxa.taxon_name == "Calanus finmarchicus"].merge(
        inv, on=KEY, suffixes=("_net", "_tow"), validate="one_to_one"
    )
    assert len(q) == 170
    q["tow"] = pd.to_datetime(q.datetime_UTC_start, utc=True)
    q["time_offset_s"] = (
        pd.to_datetime(q.date_time_utc, utc=True) - q.tow
    ).dt.total_seconds()
    q = q.rename(columns={"latitude_start": "lat", "longitude_start": "lon"})
    q["good"] = (
        (q.primary_flag_net == 1)
        & (q.primary_flag_tow == 1)
        & q.time_offset_s.abs().le(300)
        & q.lat.between(39, 42)
        & q.lon.between(-72, -69)
    )
    q["id"] = q.cruise + "_" + q.station + "_" + q.cast
    q = timed(q).sort_values(["tow", "id"])
    a = pd.read_csv(ROOT / "transect.csv", low_memory=False)
    a = a[
        (a["skip"] == 0)
        & (a.sample_type == "underway")
        & (a.trigger_selection == 3)
        & a.ml_analyzed.between(0.1, 5)
        & (a.n_images >= 10)
        & a.latitude.between(39, 42)
        & a.longitude.between(-72, -69)
        & a.filter(regex="^tag").isna().all(axis=1)
    ].copy()
    a["img"] = pd.to_datetime(a.sample_time, utc=True)
    a = a.rename(
        columns={
            "latitude": "imglat",
            "longitude": "imglon",
            "ml_analyzed": "ml",
            "n_images": "n",
        }
    )
    a = a.sort_values(["img", "pid"])[
        ["cruise", "img", "ifcb", "pid", "imglat", "imglon", "ml", "n"]
    ]
    assert a.pid.is_unique and q.id.is_unique
    return q, a


def pair(q, a):
    used = set()
    res = []
    for x in q[q.good].itertuples():
        z = a[
            (a.cruise == x.cruise)
            & (a.img - x.tow).abs().le(pd.Timedelta(hours=1))
            & ~a.pid.isin(used)
        ].copy()
        if z.empty:
            continue
        z["km"] = distance(x.lat, x.lon, z.imglat, z.imglon)
        z = z[z.km <= 5].copy()
        if z.empty:
            continue
        z["min_diff"] = (z.img - x.tow).dt.total_seconds() / 60
        z["cost"] = np.hypot(z.km / 5, z.min_diff / 60)
        v = z.sort_values(["cost", "pid"]).iloc[0]
        used.add(v.pid)
        res.append({"id": x.id, "pid": v.pid, "km": v.km, "minutes": v.min_diff})
    return q.merge(pd.DataFrame(res), on="id", how="left", validate="one_to_one")


def history(a, cr, now):
    recent = a.loc[
        (a.cruise == cr)
        & (now - a.img).between(pd.Timedelta(hours=1), pd.Timedelta(hours=36))
    ].copy()
    if recent.empty:
        return recent
    # Choose hardware by history alone. Use every eligible bin from that camera.
    lens = recent.groupby("ifcb").size()
    recent = recent[recent.ifcb == lens.idxmax()]
    return recent


def build():
    q, a = load()
    q = pair(q, a)
    q.to_csv(ROOT / "screen.csv", index=False)
    keep = q[q.good].copy()
    assert not keep.duplicated(["cruise", "station"]).any()
    keep = keep[keep.groupby(["date", "cruise"]).id.transform("size") >= 3]
    extra = []
    for (cr, day), g in keep.groupby(["cruise", "date"]):
        now = g.issue.iloc[0]
        x = history(a, cr, now)
        used = q[
            (q.cruise == cr)
            & q.pid.notna()
            & (now - q.tow).between(pd.Timedelta(hours=2), pd.Timedelta(hours=36))
        ]
        z = a[
            a.pid.isin(used.pid)
            & (now - a.img).between(pd.Timedelta(hours=1), pd.Timedelta(hours=36))
        ]
        print(cr, day, len(g), "candidates, paired and underway", len(z), len(x))
        for name, v in [("Paired", z), ("Underway", x)]:
            if len(v) >= 2:
                extra.append(v.assign(date=day, issue=now, source=name))
    f = pd.concat(extra, ignore_index=True)
    keep.to_csv(ROOT / "stations.csv", index=False)
    f.to_csv(ROOT / "history.csv", index=False)
    use = f.pid.to_list() + q.pid.dropna().to_list()
    need = a[a.pid.isin(use)].copy()
    need.to_csv(ROOT / "request.csv", index=False)
    print(
        "QC, total pairs, feature downloads",
        q.good.sum(),
        q.pid.notna().sum(),
        len(need),
    )
    return q, a


if __name__ == "__main__":
    build()
