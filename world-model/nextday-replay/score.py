"""Open the forecast lock, then evaluate fixed top-two lists against archived net counts."""

import json

import numpy as np
import pandas as pd

from rank import ARMS, HOLD, OUT, outcomes, rank, sha


def blocks(d, col, seed=1103):
    # Keep the three observed cruise strata fixed. Circular runs of 3 successive decision days.
    rng = np.random.default_rng(seed)
    sums = np.zeros(10000)
    for _, a in d.groupby("cruise"):
        x = a[col].to_numpy()
        starts = rng.integers(0, len(x), size=(len(sums), (len(x) + 2) // 3))
        ix = ((starts[:, :, None] + np.arange(3)) % len(x)).reshape(len(sums), -1)[
            :, : len(x)
        ]
        sums += x[ix].sum(axis=1)
    return [float(z) for z in np.quantile(sums, [0.025, 0.975])]


def stats(a, m, limit=2):
    sel = a["rank_" + m] <= limit
    n = int(sel.sum())
    hit = int((a.dense & sel).sum())
    return {
        "stops": len(a),
        "days": a.date.nunique(),
        "picks": n,
        "dense": int(a.dense.sum()),
        "hits": hit,
        "false_stops": n - hit,
        "misses": int(a.dense.sum() - hit),
        "precision": hit / n if n else None,
        "recall": hit / int(a.dense.sum()) if a.dense.sum() else None,
        "mean_density": float(a.loc[sel, "density"].mean()) if n else None,
        "median_density": float(a.loc[sel, "density"].median()) if n else None,
        "brier": float(np.mean((a[m] - a.dense.astype(float)) ** 2))
        if len(a)
        else None,
    }


def score():
    lock = json.loads((OUT / "lock.json").read_text())
    for file, digest in lock["hashes"].items():
        assert sha(file) == digest, file
    t = pd.read_csv(
        OUT / "blind.csv", dtype={"station": str}, float_precision="round_trip"
    )
    assert not set(t.columns) & {"density", "dense", "CALFIN_100M3"}
    assert set(t.cruise) == set(HOLD) and t.row.is_unique and (t.split == "test").all()
    for x in ["tow", "issue"]:
        t[x] = pd.to_datetime(t[x], utc=True)
    assert (t.tow > t.issue).all()
    hist = pd.read_csv(OUT / "history.csv")
    for field in ["image_time", "history_tow", "issue"]:
        hist[field] = pd.to_datetime(hist[field], utc=True)
    assert (
        ((hist.issue - hist.image_time).dt.total_seconds() / 3600).between(1, 36).all()
    )
    assert (
        ((hist.issue - hist.history_tow).dt.total_seconds() / 3600).between(2, 36).all()
    )
    for m in ARMS:
        assert rank(t, t[m]).equals(t["rank_" + m])
    f = outcomes(t)
    cut = lock["threshold"]
    f["dense"] = f.density >= cut
    f["ocean_pick"] = f.rank_Ocean <= 2
    f["image_pick"] = f.rank_Images <= 2
    f["change"] = np.select(
        [f.image_pick & ~f.ocean_pick, ~f.image_pick & f.ocean_pick, f.image_pick],
        ["added", "released", "kept"],
        default="unselected",
    )
    f["lead_h"] = (f.tow - f.issue).dt.total_seconds() / 3600
    days = []
    for (cruise, date), g in f.groupby(["cruise", "date"]):
        assert len(g) >= 4 and g.usable.nunique() == 1
        a = {
            "cruise": cruise,
            "date": date,
            "usable": bool(g.usable.iloc[0]),
            "candidates": len(g),
            "dense": int(g.dense.sum()),
            "changed": int((g.change == "added").sum()),
        }
        for m in ARMS:
            sel = g["rank_" + m] <= 2
            assert sel.sum() == 2
            a[m] = int(g.dense[sel].sum())
            a["picks_" + m] = ",".join(g[sel].sort_values("rank_" + m).station)
        a["gain"] = a["Images"] - a["Ocean"]
        days.append(a)
    d = pd.DataFrame(days)
    assert d.loc[~d.usable, "changed"].sum() == 0
    full = {m: stats(f, m) for m in ARMS}
    top1 = {m: stats(f, m, 1)["hits"] for m in ARMS}
    controls = pd.read_csv(OUT / "training.csv")
    assert not set(controls.cruise) & set(HOLD)
    assert abs(cut - controls.density.quantile(0.75)) < 1e-8
    thresholds = []
    for q in [0.70, 0.75, 0.80, 0.90]:
        c = float(controls.density.quantile(q))
        h = f.assign(dense=f.density >= c)
        thresholds.append(
            dict(
                q=q,
                threshold=c,
                dense=int(h.dense.sum()),
                **{m: stats(h, m)["hits"] for m in ARMS},
            )
        )
    summary = []
    for cr, df in f.groupby("cruise"):
        by = d[d.cruise == cr]
        summary.append(
            dict(
                cruise=cr,
                days=len(by),
                eligible=len(df),
                picks=2 * len(by),
                dense=int(df.dense.sum()),
                switches=int(by.changed.sum()),
                gain=int(by.gain.sum()),
                outside_gain=int(d.gain.sum() - by.gain.sum()),
                **{m: stats(df, m)["hits"] for m in ARMS},
            )
        )
    perm = np.load(OUT / "shuffle.npy", allow_pickle=False)
    null = np.zeros(len(perm), dtype=int)
    for _, v in f.groupby(["cruise", "date"]):
        matrix = perm[:, v.index.values]
        sel = np.argsort(-matrix, axis=1, kind="stable")[:, :2]
        null += v.dense.to_numpy()[sel].sum(axis=1)
    pairs = pd.read_csv(OUT / "pairs.csv")
    keep = pairs.dropna(subset=["good"])
    summary_out = {
        "cut": cut,
        "models": full,
        "top1": top1,
        "days": len(d),
        "cruises": summary,
        "training_days": controls.date.nunique(),
        "train": len(controls),
        "available_days": int(d.usable.sum()),
        "decisions_changed": int((d.changed > 0).sum()),
        "swaps": int(d.changed.sum()),
        "added_hits": int(f.loc[f.change == "added", "dense"].sum()),
        "lost_hits": int(f.loc[f.change == "released", "dense"].sum()),
        "net": int(d.gain.sum()),
        "wins": int((d.gain > 0).sum()),
        "losses": int((d.gain < 0).sum()),
        "ties": int((d.gain == 0).sum()),
        "paired_95_blocks": blocks(d, "gain"),
        "shuffle_mean": float(null.mean()),
        "shuffle_range": [float(x) for x in np.quantile(null, [0.025, 0.975])],
        "shuffle_count_ge": int(sum(null >= full["Images"]["hits"])),
        "shuffles": len(null),
        "sensitivity": thresholds,
        "eligible_clip": [float(f.lead_h.min()), float(f.lead_h.max())],
        "no_label": int(f.density.isna().sum()),
        "avg_replicated": int((f.replicates > 1).sum()),
        "n_pairs": len(pairs),
        "usable_pairs": len(keep),
        "rois": int(keep.n.sum()),
        "valid_objects": int(keep.good.sum()),
        "nearest_min": float(pairs.minutes.abs().median()),
        "nearest_km": float(pairs.km.median()),
        "used_history_bins": int(hist.pid.nunique()),
        "used_test_bins": int(hist.loc[hist.cruise.isin(HOLD), "pid"].nunique()),
        "oldest_at_issue": float(
            ((hist.issue - hist.image_time).dt.total_seconds() / 3600).max()
        ),
        "youngest_at_issue": float(
            ((hist.issue - hist.image_time).dt.total_seconds() / 3600).min()
        ),
    }
    print(
        pd.DataFrame(full)
        .T[["picks", "dense", "hits", "false_stops", "recall", "mean_density"]]
        .to_string()
    )
    print(pd.DataFrame(summary).to_string(index=False))
    print(
        "Change",
        summary_out["net"],
        "95% conditional blocks",
        summary_out["paired_95_blocks"],
        "shuffled mean",
        null.mean(),
    )
    print(
        "Swaps",
        summary_out["swaps"],
        "added",
        summary_out["added_hits"],
        "lost",
        summary_out["lost_hits"],
    )
    d.to_csv(OUT / "days.csv", index=False)
    pd.DataFrame(summary).to_csv(OUT / "cruises.csv", index=False)
    f.to_csv(OUT / "scored.csv", index=False)
    f.loc[f.change.isin(["added", "released"])].to_csv(
        OUT / "exchanges.csv", index=False
    )
    pd.DataFrame({"shuffled_hits": null}).to_csv(OUT / "shuffled.csv", index=False)
    (OUT / "results.json").write_text(
        json.dumps(summary_out, indent=2, default=lambda x: x.item(), allow_nan=False)
    )
    print("SCORED", sha(OUT / "results.json"))


if __name__ == "__main__":
    score()
