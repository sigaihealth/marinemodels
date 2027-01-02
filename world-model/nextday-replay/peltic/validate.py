"""Independent checks on the blinded outputs, clock, depth and station unit."""

from pathlib import Path
from io import StringIO
import hashlib, json
import numpy as np
import pandas as pd


def tab(n):
    raw = Path("pan", str(n) + ".txt").read_text()
    return pd.read_csv(StringIO(raw.split("*/\n")[-1]), sep="\t")


def arctic():
    keys = [
        "Event",
        "Latitude",
        "Longitude",
        "Date/Time",
        "Depth top [m]",
        "Depth bot [m]",
    ]
    tables = []
    for n, title in [(943570, "microscopy"), (943571, "ZooScan")]:
        a = tab(n)
        cols = [c for c in a if c.startswith("Calanus spp.") and "finmarchicus" in c]
        assert len(cols) == 4 and not a[cols].isna().any().any()
        b = a[keys].copy()
        b[title] = a[cols].sum(axis=1)
        tables.append(b)
    p = tables[0].merge(tables[1], on=keys, validate="one_to_one")
    p.to_csv("crosscheck/PS78.csv", index=False)
    fs = []
    for f in sorted(Path("pan").glob("99*.txt")):
        src = tab(f.stem)
        z = src[["Event", "Date/Time", "Latitude", "Longitude"]].copy()
        z["cruise"] = z.Event.str.split(r"[/_]").str[0]
        z["day"] = z["Date/Time"].str[:10]
        z["source"] = f.stem
        fs.append(z)
    c = pd.concat(fs, ignore_index=True)
    days = c.groupby(["cruise", "day"]).Event.nunique().reset_index(name="events")
    days.to_csv("crosscheck/Fram-availability.csv", index=False)
    return dict(
        paired_intervals=len(p),
        events=p.Event.nunique(),
        sameday_max=int(p.groupby(p["Date/Time"].str[:10]).Event.nunique().max()),
        rho=p.microscopy.corr(p.ZooScan, method="spearman"),
        other_tables=len(fs),
        other_rows=len(c),
        other_surveys=c.cruise.nunique(),
        max_events=int(days.events.max()),
        other_days=int(len(days)),
    )


def check_crops():
    census = []
    ids = set()
    for proj in [1596, 4382, 3841, 5259, 7313, 9459]:
        hashes = json.loads(Path(f"vault/{proj}.json").read_text())
        v = json.loads(Path(f"eco/v{proj}.json").read_text())
        assert [t[0] for t in hashes] == v["object_ids"]
        for (obj, fp, w, h), sid, d in zip(
            hashes, v["sample_ids"], v["details"], strict=True
        ):
            assert (
                obj == d[0]
                and d[1] == 80126
                and d[2] == "V"
                and d[3]
                and d[4]
                and d[12] > 0
                and d[13] >= d[14] > 0
            )
            assert (
                hashlib.sha256(Path(f"vault/{obj}.jpg").read_bytes()).hexdigest() == fp
            )
            assert fp not in ids
            ids.add(fp)
            census.append([proj, obj, sid, w, h, fp])
    pd.DataFrame(
        census, columns=["project", "object", "sample", "width", "height", "sha256"]
    ).to_csv("crosscheck/image-hashes.csv", index=False)
    return len(ids)


def reconstruct(folder, limit):
    d = pd.read_csv(Path(folder) / "grade/stations.csv")
    s = pd.read_csv("input/scans.csv")
    p = pd.read_csv("pair_audit.csv")
    x = d.merge(p, validate="one_to_one", on="key")
    assert len(x) == len(d)
    assert (x.listed.eq(1) == x.n.gt(0)).all()
    ok = x[x.usable]
    assert (
        ok.offset_min.max() <= 60
        and ok.offset_km.max() <= 1
        and np.allclose(ok.image_z, ok.z, rtol=0, atol=1)
    )
    source = x[x.year == 2021].copy()
    if limit == 36:
        source[
            [
                "day",
                "key",
                "station",
                "lat",
                "lon",
                "at",
                "z",
                "project",
                "sample",
                "stamp",
                "ready",
                "image_z",
                "offset_km",
                "offset_min",
                "n",
                "reviewed",
                "usable",
                "reason",
                "listed",
                "density",
            ]
        ].to_csv("crosscheck/2021-pairs.csv", index=False)
    all_data = pd.read_csv(Path(folder) / "ranks/history.csv", keep_default_na=False)
    log = all_data[all_data["mode"] == "images"].set_index("day")
    sel = source[source.images_rank <= 2]
    proof = []
    for day, g in source[source.eligible].groupby("day"):
        t = pd.Timestamp(day, tz="UTC") - pd.Timedelta(hours=6)
        prior = sel[sel.usable & (sel.day < day)].copy()
        for c in ["at", "stamp"]:
            prior[c] = pd.to_datetime(prior[c], utc=True)
        a = prior[
            (prior[["at", "stamp"]].min(axis=1) >= t - pd.Timedelta(hours=limit))
            & (prior[["at", "stamp"]].max(axis=1) <= t - pd.Timedelta(hours=2))
        ]
        history = set(a.key)
        assert history == set(log.loc[day, "history"].split())
        assert (len(history) >= 2) == bool(log.loc[day, "active"])
        assert all(
            g[k].nsmallest(2).tolist() == [1, 2] for k in ["images_rank", "ocean_rank"]
        )
        hits = []
        picks = []
        for mode in ["ocean", "images"]:
            take = g.sort_values(mode + "_rank").head(2)
            picks.append(" ".join(take.key))
            hits.append(int(take.dense.sum()))
        proof.append(
            {
                "day": day,
                "candidates": len(g),
                "dense": int(g.dense.sum()),
                "max_hits": min(2, int(g.dense.sum())),
                "ocean_picks": picks[0],
                "image_picks": picks[1],
                "ocean_hits": hits[0],
                "image_hits": hits[1],
                "count": len(history),
                "history": " ".join(sorted(history)),
                "updated": len(history) >= 2,
                "all_matched": bool(g.usable.all()),
                "all_repeated": bool(g["repeat"].all()),
                "positive_rows": bool(g.listed.all()),
            }
        )
    days = pd.DataFrame(proof)
    days.to_csv(f"crosscheck/daily-{limit}h.csv", index=False)
    summary = (
        pd.read_csv(Path(folder) / "grade/summary.csv")
        .query('year==2021 and mode=="images"')
        .iloc[0]
    )
    assert (
        days.image_hits.sum() == summary.hits and days.updated.sum() == summary.updated
    )
    a = source[source.usable]
    b = source[source.eligible]
    return dict(
        paired=len(a),
        reviewed=int(a.reviewed.sum()),
        genus=int(a.n.sum()),
        max_km=a.offset_km.max(),
        max_min=a.offset_min.max(),
        max_z_diff=(a.image_z - a.z).abs().max(),
        paired_candidates=int(b.usable.sum()),
        repeated_candidates=int(b["repeat"].sum()),
        positive_disagreements=int(((x.n > 0) != (x.listed == 1)).sum()),
        history_count=len(s),
        issue_records=days.loc[days.updated, "count"].sum().item(),
        overlap_opportunity=int(
            (days.updated & (days.max_hits > days.ocean_hits)).sum()
        ),
        subset={
            name: dict(
                days=len(z),
                hits=int(z.image_hits.sum()),
                base=int(z.ocean_hits.sum()),
                possible=int(z.max_hits.sum()),
                dense=int(z.dense.sum()),
            )
            for name, z in [
                ("matched", days[days.all_matched]),
                ("repeat", days[days.all_repeated]),
                ("matched_repeat", days[days.all_matched & days.all_repeated]),
                ("complete_rows", days[days.positive_rows]),
            ]
        },
    )


if __name__ == "__main__":
    Path("crosscheck").mkdir(exist_ok=True)
    main = dict(
        PS78=arctic(),
        unique_crops=check_crops(),
        primary=reconstruct(".", 36),
        exploratory=reconstruct("two-nights", 48),
    )
    Path("crosscheck/checks.json").write_text(json.dumps(main, indent=2))
    print(main["PS78"], main["unique_crops"], main["primary"])
    print("Verified both replays")
