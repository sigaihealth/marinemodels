"""Make a blind menu, earlier scan observations, training labels and a separate answer key."""

from pathlib import Path
import hashlib, json, sys
import numpy as np
import pandas as pd
from pull import years

TARGET = "Calanus spp."
VALID_YEARS = [2017, 2019, 2020, 2021, 2022, 2023]


def load(base):
    return json.loads(Path("eco", base + ".json").read_text())


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def km(y, x, v, w):
    a = (
        np.sin(np.radians((y - v) / 2)) ** 2
        + np.cos(np.radians(v))
        * np.cos(np.radians(y))
        * np.sin(np.radians((x - w) / 2)) ** 2
    )
    return 12742 * np.arcsin(np.sqrt(a))


def tow(y, truth=False):
    names = {
        "Prime station": "prime",
        "Date": "date",
        "Time (GMT)": "time",
        "Latitude (dec. degrees)": "lat",
        "Longitude (dec. degrees)": "lon",
        "CTD max depth (m)": "z",
        "Survey": "cruise",
        "80µm filtered volume (m³)": "volume",
        "Station": "station",
    }
    fields = list(names) + (["Taxa", "Individuals per m³"] if truth else [])
    df = pd.read_csv(f"uk/{y}.csv", usecols=fields, dtype=str).rename(columns=names)
    if truth:
        counts = df[df.Taxa == TARGET].copy()
        counts["density"] = pd.to_numeric(counts["Individuals per m³"], errors="raise")
        assert counts.density.notna().all() and counts.density.ge(0).all()
        assert counts.groupby("prime").size().max() <= (2 if y == 2023 else 1)
        tally = counts.groupby("prime").density.sum()
        assert df.groupby("prime").Taxa.nunique().min() >= 2
        df = df.drop(columns=["Taxa", "Individuals per m³"])
    df = df.drop_duplicates()
    assert df.prime.is_unique and not df[["lat", "lon"]].duplicated().any()
    if truth:
        df["listed"] = df.prime.isin(tally.index).astype(int)
        df["density"] = df.prime.map(tally).fillna(0.0)
    df["at"] = pd.to_datetime(
        df.date + " " + df.time,
        format="%d/%m/%Y %H:%M" + (":%S" if y == 2017 else ""),
        utc=True,
    )
    df["day"] = df["at"].dt.strftime("%Y-%m-%d")
    df["year"] = y
    df["key"] = str(y) + "-p" + df.prime.str.zfill(3)
    for k in ["lat", "lon", "volume", "z"]:
        df[k] = df[k].astype(float)
    assert (
        (df["at"].dt.year == y).all()
        and df.volume.gt(0).all()
        and df.z.between(1, 200).all()
    )
    assert df.lat.between(48, 53.25).all() and df.lon.between(-8, -0.75).all()
    return df.sort_values(["at", "key"])


def clocks(proj):
    groups = {}
    for path in sorted(Path("eco").glob("clocks%d_*.json" % proj)):
        v = json.loads(path.read_bytes())
        for x, r in zip(v["sample_ids"], v["details"], strict=True):
            groups.setdefault(x, []).append(r)
    return groups


def pair(y):
    i = years[y]
    samples = load(f"s{i}")
    v = load(f"v{i}")
    stats = {s["sample_id"]: s for s in load(f"tot{i}")}
    assert len(v["details"]) == v["total_ids"] == len(set(v["object_ids"]))
    assert all(o[1] == 80126 and o[2] == "V" and o[3] and o[4] for o in v["details"])
    byid = {int(s["orig_id"].lstrip("pP")): s for s in samples}
    assert len(byid) == len(samples)
    crops = {}
    for sid, d in zip(v["sample_ids"], v["details"], strict=True):
        crops.setdefault(sid, []).append(d)
    allclocks = clocks(i)
    if y != 2017:
        assert set(allclocks) == set(stats)
    scans = []
    for row in tow(y).itertuples(index=False):
        a = byid.get(int(row.prime))
        if not a:
            scans.append(dict(key=row.key, reason="no matching sample", usable=False))
            continue
        sid = a["sampleid"]
        detail = load(f"st{sid}")["free_columns"]
        totals = stats[sid]
        r = crops.get(sid, [])
        n = len(r)
        tot = totals["nb_validated"]
        assert (80126 in totals["used_taxa"]) == bool(n)
        coords = float(km(row.lat, row.lon, a["latitude"], a["longitude"]))
        z = float(detail["zmax"])
        causes = []
        stamp = None
        ready = None
        gap = None
        if y == 2017:
            causes.append("unusable survey stamps")
        else:
            obs = allclocks[sid]
            assert len(obs) == tot and sum(o[-1] == 80126 for o in obs) == n
            if (
                any(
                    totals[t] for t in ["nb_predicted", "nb_unclassified", "nb_dubious"]
                )
                or not tot
            ):
                causes.append("review")
            if float(detail["net_mesh"]) != 80:
                causes.append("mesh")
            meta = set(tuple(o[:5]) for o in obs)
            if any(not o[5] for o in obs):
                causes.append("incomplete annotation clock")
            else:
                ready = max(o[5] for o in obs)
            if len(meta) != 1:
                causes.append("inconsistent stamps")
            else:
                d, t, depth, lat, lon = next(iter(meta))
                if d and t:
                    stamp = pd.to_datetime(d + " " + t, utc=True)
                    gap = abs((stamp - row.at).total_seconds() / 60)
                if gap is None or gap > 60 or (y == 2020 and t == "00:00:00"):
                    causes.append("time")
                if (
                    not 0 < z < 200
                    or abs(z - row.z) > 1
                    or depth is None
                    or abs(depth - row.z) > 1
                ):
                    causes.append("depth")
                if (
                    coords > 1
                    or lat is None
                    or lon is None
                    or km(row.lat, row.lon, lat, lon) > 1
                ):
                    causes.append("location")
        assert tot >= n and tot > 0
        features = [
            np.log1p(1000 * n / tot),
            np.log1p(1000 * sum(d[12] for d in r) / tot),
            np.log1p(np.median([d[13] for d in r])) if r else 0.0,
            np.median([d[14] / d[13] for d in r]) if r else 0.0,
        ]
        scans.append(
            dict(
                key=row.key,
                project=i,
                sample=sid,
                stamp=stamp,
                ready=ready,
                offset_km=coords,
                offset_min=gap,
                image_z=z if 0 < z < 200 else np.nan,
                tow_z=row.z,
                n=n,
                reviewed=tot,
                concentration=features[0],
                area=features[1],
                major=features[2],
                shape=features[3],
                usable=not causes,
                reason="+".join(causes) or "matched",
            )
        )
    return pd.DataFrame(scans)


def write_data():
    out = Path("input")
    out.mkdir(exist_ok=True)
    frames = [tow(y) for y in VALID_YEARS]
    menu = pd.concat(frames, ignore_index=True)
    keep = ["key", "year", "day", "cruise", "lat", "lon"]
    menu[keep].to_csv(out / "menu.csv", index=False)
    train = pd.concat([tow(y, True) for y in VALID_YEARS if y < 2021])
    train[["key", "density", "listed", "z"]].to_csv(out / "train.csv", index=False)
    print("Training rows", len(train), "upper quartile", train.density.quantile(0.75))
    audits = []
    for y in VALID_YEARS:
        a = pair(y)
        print(y, len(a), a.reason.value_counts().to_dict(), flush=True)
        audits.append(a)
    audit = pd.concat(audits, ignore_index=True)
    audit.to_csv("pair_audit.csv", index=False)
    ok = audit[audit.usable].merge(menu[["key", "at"]], validate="one_to_one")
    ok["collected"] = pd.to_datetime(ok[["stamp", "at"]].max(axis=1), utc=True)
    ok["start"] = pd.to_datetime(ok[["stamp", "at"]].min(axis=1), utc=True)
    ok[
        [
            "key",
            "start",
            "collected",
            "ready",
            "tow_z",
            "concentration",
            "area",
            "major",
            "shape",
        ]
    ].to_csv(out / "scans.csv", index=False)
    assert (pd.to_datetime(ok.ready, format="mixed", utc=True) > ok["collected"]).all()
    for y in [2019, 2020, 2021, 2022, 2023]:
        a = ok[ok.key.str.startswith(str(y))]
        print(
            y,
            "ready min",
            a.ready.min() if len(a) else "-",
            "earliest lag h",
            round(
                (
                    (
                        pd.to_datetime(a.ready, format="mixed", utc=True) - a.collected
                    ).dt.total_seconds()
                    / 3600
                ).min(),
                1,
            ),
        )


def answers():
    assert Path("ranks-receipt.sha256").exists(), "Predictions must be sealed first"
    test = pd.concat([tow(y, True) for y in VALID_YEARS if y >= 2021])
    test[["key", "station", "at", "z", "listed", "density"]].to_csv(
        "answers.csv", index=False
    )


if __name__ == "__main__":
    if sys.argv[1:] == ["score"]:
        answers()
    else:
        write_data()
