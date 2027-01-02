"""Score only a locked run. Restrict comparisons to identical local-day station budgets."""

from pathlib import Path
import json
import numpy as np
import pandas as pd
from predict import (
    METHODS,
    MODES,
    OUT,
    BASE,
    PREVIOUS,
    ROUTE,
    RAW,
    sha,
    loadfile,
    ranks,
)
from make_survey import INPUTS, KEY

REPORT = Path("output")


def block(d, col):
    gen = np.random.default_rng(1103)
    samples = np.zeros(10000)
    for _, g in d.groupby("cruise"):
        y = g[col].to_numpy()
        start = gen.integers(len(y), size=(10000, (len(y) + 2) // 3))
        idx = ((start[:, :, None] + np.arange(3)) % len(y)).reshape(10000, -1)[
            :, : len(y)
        ]
        samples += y[idx].sum(axis=1)
    return np.quantile(samples, [0.025, 0.975]).tolist()


def metrics(t):
    daily = []
    for (study, cr, d), g in t.groupby(ROUTE):
        rec = dict(
            study=study,
            cruise=cr,
            date=d,
            candidates=len(g),
            n_images_before=int(g["hist"].iloc[0]),
            dense=int(g.dense.sum()),
        )
        assert len(g) >= 3 and g["hist"].nunique() == 1
        for m in METHODS:
            pick = g[g["rank_" + m] <= 2].sort_values("rank_" + m)
            assert len(pick) == 2
            rec[m] = int(pick.dense.sum())
            rec["picks_" + m] = " ".join(pick.station)
        inc = g.rank_Forward.le(2) & g.rank_Ocean.gt(2)
        lost = g.rank_Ocean.le(2) & g.rank_Forward.gt(2)
        rec.update(
            swaps=int(inc.sum()),
            added=int((g.dense & inc).sum()),
            lost=int((g.dense & lost).sum()),
            gain=rec["Forward"] - rec["Ocean"],
            drift_gain=rec["Forward"] - rec["Stationary"],
            drift_swaps=int((g.rank_Forward.le(2) & g.rank_Stationary.gt(2)).sum()),
        )
        assert rec["gain"] == rec["added"] - rec["lost"]
        daily.append(rec)
    return pd.DataFrame(daily)


def summary(d):
    changes = d.gain
    return dict(
        days=len(d),
        cruises=d.cruise.nunique(),
        stations=int(d.candidates.sum()),
        camera_days=int(d.n_images_before.ge(2).sum()),
        choices=2 * len(d),
        dense=int(d.dense.sum()),
        possible=int(d.dense.clip(upper=2).sum()),
        hits={k: int(d[k].sum()) for k in METHODS},
        change=int(changes.sum()),
        wins=int((changes > 0).sum()),
        ties=int((changes == 0).sum()),
        losses=int((changes < 0).sum()),
        swaps=int(d.swaps.sum()),
        added=int(d.added.sum()),
        lost=int(d.lost.sum()),
        drift_swaps=int(d.drift_swaps.sum()),
        changes_vs_stationary=int(d.drift_gain.sum()),
    )


def coverage(t):
    z = t[t["hist"] >= 2]
    return {
        "candidates": len(z),
        **{
            m: {
                "median_km": float(z[m + "_near"].median()),
                "within_25": int(z[m + "_near"].le(25).sum()),
                "within_50": int(z[m + "_near"].le(50).sum()),
            }
            for m in MODES
        },
    }


def optics():
    a = loadfile(OUT / "optical.csv")
    assert (
        sha(RAW / "optical_targets.csv")
        == "4acaacfb344c57b82a9c6a4bdbd74eaf0a6ba39dfc4991b26b20f0a92a7863ac"
    )
    b = loadfile(RAW / "optical_targets.csv")
    g = a.merge(b, on="id", validate="one_to_one")
    assert len(g) == len(a) == len(b) == 569
    for m in MODES:
        np.testing.assert_array_equal(g["rank_" + m], ranks(g, g[m]))
    g["rank_observed"] = ranks(g, g.observed)
    days = []
    for (_, cr, d), v in g.groupby(ROUTE):
        rec = dict(cruise=cr, date=d, cells=len(v), bins=int(v.n_bins.sum()))
        assert len(v) >= 4 and v.ifcb.nunique() == 1 and v.n_bins.min() >= 2
        for m in MODES:
            rec[m + "_mae"] = float((v[m] - v.observed).abs().mean())
            rec[m + "_hits"] = int((v["rank_" + m].le(2) & v.rank_observed.le(2)).sum())
        days.append(rec)
    dd = pd.DataFrame(days)
    by = dd.groupby("cruise")
    g.to_csv(REPORT / "optical_cells.csv", index=False)
    dd.to_csv(REPORT / "optical_days.csv", index=False)
    res = {
        "cruises": g.cruise.nunique(),
        "days": len(dd),
        "cells": len(g),
        "bins": int(g.n_bins.sum()),
        "coverage": coverage(g),
    }
    for m in MODES:
        res[m] = {
            "daily_mae": float(dd[m + "_mae"].mean()),
            "hits": int(dd[m + "_hits"].sum()),
            "cruise_mae": float(by[m + "_mae"].mean().mean()),
        }
    res["days_improved"] = int((dd.forward_mae < dd.stationary_mae).sum())
    res["cruises_improved"] = int(
        (by.forward_mae.mean() < by.stationary_mae.mean()).sum()
    )
    return res


def run():
    record = json.loads((OUT / "lock.json").read_text())
    assert record["previous"] == PREVIOUS
    for path, v in record["hashes"].items():
        assert sha(path) == v, path
    t = loadfile(OUT / "stations.csv", dtype={"id": str, "station": str})
    assert "density" not in t
    for m in METHODS:
        np.testing.assert_array_equal(t["rank_" + m], ranks(t, t[m]))
    # Only after checking the sealed probabilities, join the observed outcomes.
    oldpath = BASE / "output/scored.csv"
    assert (
        sha(oldpath)
        == "47822bfe5c36eb847c2c2e31769dafa0763eb2d7d0adc0b2c2332f775f20471b"
    )
    eco = loadfile(oldpath, dtype={"station": str, "row": str})
    assert sha(RAW / "nets.csv") == INPUTS["nets.csv"]
    new = pd.read_csv(
        RAW / "nets.csv",
        dtype={"cast": str},
        usecols=KEY
        + ["taxon_name", "taxon_abundance_100m3", "primary_flag", "date_time_utc"],
    )
    new = new[
        (new.taxon_name == "Calanus finmarchicus") & new.primary_flag.eq(1)
    ].copy()
    new["id"] = new.cruise + "_" + new.station + "_" + new.cast
    new["density"] = pd.to_numeric(new.taxon_abundance_100m3) / 100
    labels = pd.concat(
        [
            eco[["row", "cruise", "station", "density"]].rename(columns={"row": "id"}),
            new[["id", "cruise", "station", "density"]],
        ]
    )
    t = t.merge(
        labels, on=["id", "cruise", "station"], how="left", validate="many_to_one"
    )
    assert t.density.ge(0).all()
    t["dense"] = t.density >= record["threshold"]
    t["action"] = np.select(
        [
            t.rank_Forward.le(2) & t.rank_Ocean.gt(2),
            t.rank_Ocean.le(2) & t.rank_Forward.gt(2),
            t.rank_Forward.le(2),
        ],
        ["added", "released", "kept"],
        default="unselected",
    )
    t["candidates"] = t.groupby(ROUTE).id.transform("size")
    REPORT.mkdir(exist_ok=True)
    t.to_csv(REPORT / "stations.csv", index=False)
    days = metrics(t)
    days.to_csv(REPORT / "days.csv", index=False)
    main = days[days.study == "EcoMon"]
    m = summary(main)
    assert m["days"] == 44 and m["hits"]["Ocean"] == m["hits"]["Stationary"] == 46
    m["interval"] = block(main, "gain")
    m["interval_vs_stationary"] = block(main, "drift_gain")
    m["by_cruise"] = {cr: summary(v) for cr, v in main.groupby("cruise")}
    m["coverage"] = coverage(t[t.study == "EcoMon"])
    a = loadfile(OUT / "seeds.csv", dtype={"id": str}).merge(
        t[t.study == "EcoMon"][["id", "dense"]], on="id", validate="many_to_one"
    )
    assert len(a) == 31 * 328
    for name in ["Ocean", "Stationary", "Forward"]:
        a[name] = a[name].le(2) & a.dense
    reps = a.groupby("seed")[["Ocean", "Stationary", "Forward"]].sum()
    reps["change"] = reps.Forward - reps.Ocean
    reps["drift_gain"] = reps.Forward - reps.Stationary
    reps.to_csv(REPORT / "seed_hits.csv")
    sensitivity = {}
    for c in ["change", "drift_gain"]:
        v = reps[c].iloc[1:]
        sensitivity[c] = dict(
            mean=float(v.mean()),
            median=float(v.median()),
            wins=int((v > 0).sum()),
            losses=int((v < 0).sum()),
            ties=int((v == 0).sum()),
            minimum=int(v.min()),
            maximum=int(v.max()),
        )
    paths = loadfile(OUT / "paths.csv")
    paths["grid"] = "Survey"
    paths.loc[paths.study == "Optical", "grid"] = "Optical"
    paths.loc[paths.study == "EcoMon", "grid"] = "Training"
    paths.loc[(paths.study == "EcoMon") & paths.cruise.isin(main.cruise), "grid"] = (
        "EcoMon"
    )
    moves = {
        k: dict(
            paths=len(v),
            invalid=int((~v.forward_ok).sum()),
            median_km=float(v.loc[v.forward_ok, "forward_km"].median()),
            p90_km=float(v.loc[v.forward_ok, "forward_km"].quantile(0.9)),
        )
        for k, v in paths.groupby("grid")
    }
    transect = {}
    for study in ["Paired", "Underway"]:
        ext = days[days.study == study]
        transect[study] = {
            k: summary(grp)
            for k, grp in [
                ("primary", ext[ext.candidates >= 4]),
                ("three", ext[ext.candidates == 3]),
                ("2023", ext[(ext.candidates >= 4) & ext.date.str.startswith("2023")]),
                ("updates", ext[(ext.candidates >= 4) & ext.n_images_before.ge(2)]),
            ]
        }
    report = dict(
        locked=sha(OUT / "lock.json"),
        threshold=record["threshold"],
        cross_platform=record["cross_platform"],
        main=m,
        sensitivity=sensitivity,
        movement=moves,
        survey=transect,
        optical=optics(),
    )
    (REPORT / "results.json").write_text(json.dumps(report, indent=2, allow_nan=False))
    print(
        "EcoMon",
        m["hits"],
        "changed",
        m["change"],
        m["interval"],
        "swapped",
        m["swaps"],
    )
    print("New transect >=4 candidates", transect["Underway"]["primary"])
    print("New optical", report["optical"])
    print("SCORED", sha(REPORT / "results.json"))


if __name__ == "__main__":
    run()
