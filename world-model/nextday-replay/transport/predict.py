"""Build and seal the transport comparisons without reading test catch or optical targets."""

import hashlib
import json
import os
from pathlib import Path
import pandas as pd
import numpy as np
from sklearn.ensemble import ExtraTreesClassifier
from transport import run_drift, weighted

BASE = Path(os.getenv("EARLIER", "../nextday-0101"))
OUT = Path("predictions")
RAW = Path("sources")
ROUTE = ["study", "cruise", "date"]
MODES = ["stationary", "forward", "reverse"]
PARTICLE = ["log_conc", "diam50", "diam90", "elong", "solid", "chain", "large"]
IMAGE = ["img_" + i for i in PARTICLE] + ["delta_" + i for i in PARTICLE]
METHODS = ["Ocean", "Stationary", "Forward", "Reverse", "ForwardOnly"]
PREVIOUS = "54bd302a1885cf98088ae03dd56cf6ffd68b121964cd0c5e81f45ab6c9b5faba"


def sha(p):
    with open(p, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def loadfile(p, **kw):
    return pd.read_csv(p, float_precision="round_trip", **kw)


def original():
    old = BASE / "output"
    assert sha(old / "lock.json") == PREVIOUS
    lock = json.loads((old / "lock.json").read_text())
    for k in [
        "output/" + i + ".csv"
        for i in ["blind", "pairs", "training", "history", "ocean"]
    ] + ["input/features.csv"]:
        assert sha(BASE / k) == lock["hashes"][k]
    flow = json.loads(Path("flow/manifest.json").read_text())
    for k, d in flow["hashes"].items():
        assert sha(k) == d, k
    assert (
        not flow["missing"] and flow["max_delta"] < 0.001 and flow["verified"] == 1053
    )
    train = loadfile(old / "training.csv", dtype={"station": str})
    test = loadfile(old / "blind.csv", dtype={"station": str})
    assert "density" not in test and len(train) == 654 and len(test) == 328
    assert abs(train.density.quantile(0.75) - lock["threshold"]) < 1e-8
    assert set(train.cruise).isdisjoint(test.cruise)
    assert train.date.max() < test.date.min()
    return lock, train, test


def histories():
    old = BASE / "output"
    eco = loadfile(old / "history.csv")
    p = loadfile(old / "pairs.csv")[
        ["pid", "imglat", "imglon", "ifcb", "ml", "n", "img", "cruise"]
    ]
    eco = eco.merge(p, on=["cruise", "pid"], sort=False, validate="many_to_one").assign(
        study="EcoMon"
    )
    assert (
        (
            pd.to_datetime(eco.issue, utc=True)
            - pd.to_datetime(eco.history_tow, utc=True)
        )
        .dt.total_seconds()
        .between(7200, 129600)
        .all()
    )
    assert eco.img.eq(eco.image_time).all()
    assert (
        sha(RAW / "features.csv")
        == "14e72aefceac253167069bd71179d02b2680e4bbacc2f1d539b5025d017c6d01"
    )
    extra = loadfile(RAW / "history.csv").rename(columns={"source": "study"})
    optical = loadfile(RAW / "optical_history.csv").rename(columns={"source": "study"})
    cols = ROUTE + ["issue", "pid", "img", "imglat", "imglon", "ifcb", "ml", "n"]
    s = pd.concat([eco[cols], extra[cols], optical[cols]], ignore_index=True)
    for c in ["issue", "img"]:
        s[c] = pd.to_datetime(s[c], utc=True)
    s["log_conc"] = np.log1p(s.n / s.ml)
    features = pd.concat(
        [loadfile(BASE / "input/features.csv"), loadfile(RAW / "features.csv")]
    )
    s = s.merge(features, on="pid", how="left", validate="many_to_one", sort=False)
    need = s.study != "Optical"
    assert s.loc[need, "n"].eq(s.loc[need, "n_roi"]).all()
    assert not s.loc[need, PARTICLE].isna().any().any()
    assert not s.duplicated(ROUTE + ["pid"]).any()
    assert s.groupby(ROUTE).size().min() >= 2
    return s


def design(lock, train, test, h):
    sea = lock["variables"]["Ocean"]
    assert sea + IMAGE == lock["variables"]["Images"]
    external = loadfile("flow/survey.csv", dtype={"station": str})
    assert external.sst.notna().all() and external.grid_km.le(20).all()
    assert set(external.cruise).isdisjoint(set(train.cruise) | set(test.cruise))
    day = pd.to_datetime(external.date).dt.dayofyear
    external["sin"] = np.sin(day * 2 * np.pi / 365.25)
    external["cos"] = np.cos(day * 2 * np.pi / 365.25)
    external["split"] = "survey"
    external = external.sort_values(["date", "lat", "lon", "id"])
    common = ["study", "cruise", "date", "station", "issue", "split", "id"] + sea
    e = pd.concat([train, test], ignore_index=True).assign(study="EcoMon")
    e["id"] = e.row.astype(str)
    z = pd.concat(
        [
            e[common],
            external.assign(study="Paired")[common],
            external.assign(study="Underway")[common],
        ],
        ignore_index=True,
    )
    z["issue"] = pd.to_datetime(z.issue, utc=True)
    assert not z.duplicated(["study", "id"]).any()
    assert np.isfinite(z[sea].values).all()
    z["hist"] = 0
    for name in MODES:
        z[name + "_near"] = np.nan
    feats = {m: np.zeros((len(z), len(IMAGE))) for m in MODES}
    opt = loadfile(RAW / "optical_candidates.csv").assign(study="Optical")
    opt["issue"] = pd.to_datetime(opt.issue, utc=True)
    for (stratum, cr, date), src in h.groupby(ROUTE, sort=False):
        frame = opt if stratum == "Optical" else z
        idx = frame.index[
            (frame.study == stratum) & (frame.cruise == cr) & (frame.date == date)
        ]
        assert (
            len(idx) >= 3
            and frame.loc[idx, "issue"].nunique() == 1
            and src.issue.eq(frame.loc[idx[0], "issue"]).all()
        )
        frame.loc[idx, "hist"] = len(src)
        for mode in MODES:
            f, near = weighted(
                frame.loc[idx],
                src,
                mode,
                ["log_conc"] if stratum == "Optical" else PARTICLE,
            )
            frame.loc[idx, mode + "_near"] = near
            if stratum == "Optical":
                opt.loc[idx, mode] = f[:, 0]
            else:
                feats[mode][idx] = f
    assert opt[MODES].notna().all().all()
    assert (z.loc[: len(e) - 1, "hist"].values == e.hist_n.values).all()
    err = np.max(abs(feats["stationary"][: len(e)] - e[IMAGE].to_numpy()))
    print("Zero-drift max feature difference", err)
    assert err < 1e-10
    assert np.array_equal(
        feats["stationary"][: len(e)].astype("f4"), e[IMAGE].to_numpy("f4")
    )
    return z, feats, opt


def ranks(frame, s):
    return (
        pd.Series(s, index=frame.index)
        .groupby([frame[c] for c in ROUTE])
        .rank(ascending=False, method="first")
        .astype(int)
        .to_numpy()
    )


def fit(train, test, labels, seed):
    model = ExtraTreesClassifier(
        n_estimators=400,
        max_depth=7,
        min_samples_leaf=8,
        max_features=None,
        bootstrap=False,
        criterion="gini",
        random_state=seed,
        n_jobs=3,
    )
    model.fit(train, labels)
    return model, model.predict_proba(test)[:, 1]


def run():
    OUT.mkdir(exist_ok=True)
    assert not (OUT / "lock.json").exists(), "Use a new output directory"
    lock, train, test = original()
    h = run_drift(histories())
    print(
        "Histories",
        h.groupby("study")
        .agg(
            records=("pid", "size"),
            supported=("forward_ok", "sum"),
            median_drift_km=("forward_km", "median"),
        )
        .to_string(),
    )
    z, F, opt = design(lock, train, test, h)
    n = len(train)
    m = len(test)
    y = (train.density >= lock["threshold"]).astype(int).to_numpy()
    frame = z.iloc[n:].copy().reset_index(drop=True)
    assert frame.iloc[:m].id.tolist() == test.row.astype(str).tolist()
    sea = z[lock["variables"]["Ocean"]].to_numpy(float)
    mat = {k: np.column_stack((sea, x)) for k, x in F.items()}
    updates = frame["hist"].to_numpy() >= 2
    picks = []
    for seed in range(401, 432):
        ocean = fit(sea[:n], sea[n:], y, seed)[1]
        probs = {"Ocean": ocean}
        for name in (
            ["stationary", "forward", "reverse"]
            if seed == 401
            else ["stationary", "forward"]
        ):
            model, p = fit(mat[name][:n], mat[name][n:], y, seed)
            probs[name.capitalize()] = np.where(updates, p, ocean)
            if name == "stationary" and seed == 401:
                q = model.predict_proba(mat["forward"][n:])[:, 1]
                probs["ForwardOnly"] = np.where(updates, q, ocean)
        if seed == 401:
            for k, prior in [("Ocean", "Ocean"), ("Stationary", "Images")]:
                original_rank = test["rank_" + prior].to_numpy()
                replay_rank = ranks(frame, probs[k])[:m]
                match = (original_rank == replay_rank).sum()
                print(k, "rank matches", match, "of", m, flush=True)
                # The archived OOI rankings are always the reference.
                if not os.getenv("CROSS_PLATFORM_CHECK"):
                    assert match == m, (k, "baseline mismatch")
                probs[k][:m] = test[prior].to_numpy()
            for k, p in probs.items():
                # In a portability run the canonical ocean probabilities above
                # can differ from local floats used before the exchange. Always
                # use the same canonical fallback when there is no image history.
                if os.getenv("CROSS_PLATFORM_CHECK") and k not in ("Ocean", "Stationary"):
                    p[~updates] = probs["Ocean"][~updates]
                frame[k] = p
                frame["rank_" + k] = ranks(frame, p)
                assert np.allclose(p[~updates], probs["Ocean"][~updates])
            for k, prior in [("Ocean", "Ocean"), ("Stationary", "Images")]:
                np.testing.assert_array_equal(
                    frame["rank_" + k].iloc[:m], test["rank_" + prior]
                )
        variant = pd.DataFrame({"seed": seed, "id": frame.iloc[:m].id})
        for name in ["Ocean", "Stationary", "Forward"]:
            variant[name] = ranks(frame, probs[name])[:m]
        picks.append(variant)
        if seed % 10 == 1:
            print("Finished paired seed", seed, flush=True)
    for mode in MODES:
        opt["rank_" + mode] = ranks(opt, opt[mode])
    assert not set(frame.columns) & {
        "density",
        "net",
        "abundance",
        "tow",
        "calanus",
        "observed",
    }
    files = {
        "stations": frame,
        "optical": opt,
        "paths": h,
        "seeds": pd.concat(picks, ignore_index=True),
    }
    for name, v in files.items():
        v.to_csv(OUT / (name + ".csv"), index=False)
    paths = [OUT / (k + ".csv") for k in files] + [
        Path(p)
        for p in [
            "DESIGN.md",
            "transport.py",
            "predict.py",
            "score_drift.py",
            "flow/manifest.json",
            "sources/features.csv",
            "sources/optical_history.csv",
            "sources/history.csv",
            "sources/optical_candidates.csv",
            "make_survey.py",
        ]
    ]
    record = dict(
        utc=pd.Timestamp.now(tz="UTC").isoformat(),
        previous=PREVIOUS,
        threshold=lock["threshold"],
        cross_platform=bool(os.getenv("CROSS_PLATFORM_CHECK")),
        hashes={str(p): sha(p) for p in paths},
    )
    (OUT / "lock.json").write_text(json.dumps(record, indent=2))
    print("RANKINGS SEALED", sha(OUT / "lock.json"), flush=True)


if __name__ == "__main__":
    run()
