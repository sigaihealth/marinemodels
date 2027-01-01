"""Predict before scoring. No 2023 Calanus data are used by this module's fit or feature builders."""

import functools
import hashlib
import json
import operator
import platform
from pathlib import Path

import numpy as np
import pandas as pd

from pairs import km

OUT = Path("output")
HERE = Path("input")
HOLD = ("HB2302", "HB2303", "PC2305")
PLACE = ["lat", "lon", "depth_code", "sin", "cos"]
SEA = ["sst", "sss", "bottom", "mixed", "u", "v", "ssh"]
SHAPES = ["diam50", "diam90", "elong", "solid", "chain", "large"]
PARTICLE = ["log_conc"] + SHAPES
IMAGE = ["img_" + n for n in PARTICLE] + ["delta_" + n for n in PARTICLE]
TRACK = ["hist_n", "min_dist", "age_closest"]
COUNT = ["img_log_conc", "delta_log_conc"]
ARMS = {
    "Place": PLACE,
    "Ocean": PLACE + SEA,
    "Images": PLACE + SEA + IMAGE,
    "Track": PLACE + SEA + TRACK,
    "Counts": PLACE + SEA + COUNT,
    "Persistence": PLACE + ["start_" + c for c in SEA],
    "TrackImages": PLACE + SEA + TRACK + IMAGE,
}
SHUFFLES = 199
SEED = 401


def sha(f):
    return hashlib.sha256(Path(f).read_bytes()).hexdigest()


def outcomes(stops):
    # Restrict the join by exact station coordinates and UTC timestamp, including co-located replicates.
    raw = pd.read_csv(
        HERE / "ecomon.csv",
        encoding="latin1",
        usecols=[
            "CRUISE_NAME",
            "ZOO_GEAR",
            "LAT",
            "LON",
            "DATE",
            "TIME",
            "CALFIN_100M3",
        ],
    )
    raw = raw.loc[
        raw.CRUISE_NAME.isin(stops.cruise.unique()) & raw.ZOO_GEAR.eq("6B3")
    ].copy()
    raw["tow"] = pd.to_datetime(
        raw.DATE + " " + raw.TIME, format="%d-%b-%y %H:%M", errors="coerce", utc=True
    )
    raw = raw.rename(columns={"CRUISE_NAME": "cruise", "LAT": "lat", "LON": "lon"})
    raw["density"] = (
        pd.to_numeric(raw.CALFIN_100M3, errors="coerce").where(lambda s: s >= 0) / 100.0
    )
    keys = ["cruise", "tow", "lat", "lon"]
    agg = raw.groupby(keys, as_index=False).agg(
        density=("density", "mean"), replicates=("density", "count")
    )
    z = stops.merge(agg, on=keys, validate="one_to_one", how="left", sort=False)
    assert z.row.to_list() == stops.row.to_list()
    if not np.isfinite(z.density).all():
        raise ValueError("unscorable station")
    return z


def load():
    f = OUT / "ocean.csv"
    meta = json.loads((OUT / "emulator.json").read_text())
    assert meta["hashes"]["output/ocean.csv"] == sha(f)
    assert meta["hashes"]["input/ecomon.csv"] == sha(HERE / "ecomon.csv")
    assert meta["dates"][1] < "2023-01-01"
    t = pd.read_csv(f, dtype={"station": str})
    for col in ["issue", "tow", "img"]:
        t[col] = pd.to_datetime(t[col], utc=True)
    t["date"] = pd.to_datetime(t.date)
    assert (
        t.tow.dt.tz_convert("America/New_York").dt.tz_localize(None).dt.normalize()
        == t.date
    ).all()
    assert (
        (pd.to_datetime(t.initialized) + pd.Timedelta(days=1)).dt.tz_localize("UTC")
        < t.issue
    ).all()
    assert (t.issue < t.tow).all()
    assert t.row.is_unique and t.pid.dropna().is_unique
    pairs = pd.read_csv(HERE / "stations.csv", dtype={"station": str})
    pd.testing.assert_frame_equal(
        pairs[["row", "cruise", "station", "pid"]].reset_index(drop=True),
        t[["row", "cruise", "station", "pid"]].reset_index(drop=True),
    )
    feats = pd.read_csv(HERE / "features.csv")
    assert feats.pid.is_unique
    assert set(feats.pid) == set(t.pid.dropna())
    assert feats.good.notna().all()
    t = t.merge(feats, on="pid", how="left", validate="many_to_one")
    ok = t.good.notna()
    assert (t.loc[ok, "n_roi"] == t.loc[ok, "n"]).all()
    assert t.loc[ok, "minutes"].abs().max() <= 60 and t.loc[ok, "km"].max() <= 5
    t["log_conc"] = np.log1p(t.n / t.ml)
    t["sin"] = np.sin(t.date.dt.dayofyear * 2 * np.pi / 365.25)
    t["cos"] = np.cos(t.date.dt.dayofyear * 2 * np.pi / 365.25)
    t["split"] = np.where(t.date.dt.year < 2023, "train", "test")
    assert set(t[t.split == "test"].cruise) == set(HOLD)
    assert not set(t[t.split == "train"].cruise) & set(HOLD)
    return t


def eligible(t):
    valid = t[SEA].notna().all(axis=1) & t.grid_km.le(20)
    size = t[valid].groupby(["cruise", "date"]).row.transform("size")
    return (
        t.loc[size.index[size >= 4]]
        .sort_values(["cruise", "date", "lat", "lon", "row"])
        .reset_index(drop=True)
    )


def history(t, now, cruise):
    age = (now - t.img).dt.total_seconds() / 3600
    lag = (now - t.tow).dt.total_seconds() / 3600
    return t.loc[
        (t.cruise == cruise)
        & age.between(1, 36)
        & lag.between(2, 36)
        & t.good.notna()
        & t[PARTICLE].notna().all(axis=1)
    ].copy()


def make_features(t, stops):
    # Evaluate each candidate with exactly the information shared by the previous evening.
    f = stops[["row"]].copy()
    f[TRACK + IMAGE] = 0.0
    f["usable"] = False
    records = []
    links = []
    matrices = []
    for (cruise, date), a in stops.groupby(["cruise", "date"], sort=True):
        now = a.issue.iloc[0]
        assert a.issue.nunique() == 1
        h = history(t, now, cruise)
        assert set(a.row).isdisjoint(h.row)
        age = (now - h.img).dt.total_seconds().to_numpy() / 3600
        use = len(h) >= 2
        records.append(
            {
                "cruise": cruise,
                "date": date,
                "issue": now,
                "usable": use,
                "prior_bins": len(h),
                "stops": len(a),
                "latest_image": h.img.max(),
                "earliest_tow": a.tow.min(),
                "last_history_tow": h.tow.max(),
            }
        )
        if not use:
            continue
        for r in h.itertuples():
            links.append(
                {
                    "cruise": cruise,
                    "date": date,
                    "issue": now,
                    "pid": r.pid,
                    "history_tow": r.tow,
                    "image_time": r.img,
                    "history_station": r.station,
                    "rois": r.n_roi,
                }
            )
        dist = km(
            a.lat.values[:, None],
            a.lon.values[:, None],
            h.imglat.values[None, :],
            h.imglon.values[None, :],
        )
        time = np.exp(-age / 18.0)
        w = np.exp(-dist / 50.0) * time
        w /= w.sum(axis=1, keepdims=True)
        M = np.vstack((w, w - time[None, :] / time.sum()))
        vals = h[PARTICLE].to_numpy(dtype=float)
        f.loc[a.index, TRACK] = np.column_stack(
            [np.full(len(a), len(h)), dist.min(axis=1), age[dist.argmin(axis=1)]]
        )
        f.loc[a.index, IMAGE] = np.hstack(np.split(M @ vals, 2))
        f.loc[a.index, "usable"] = True
        matrices.append((a.index.to_numpy(), M, vals))
    return f, pd.DataFrame(records), pd.DataFrame(links), matrices


def fitmodel(train, test, y, columns):
    from sklearn.ensemble import ExtraTreesClassifier

    clf = ExtraTreesClassifier(
        n_estimators=400,
        max_depth=7,
        min_samples_leaf=8,
        max_features=None,
        bootstrap=False,
        criterion="gini",
        random_state=SEED,
        n_jobs=4,
    )
    clf.fit(train[columns].to_numpy(float), y)
    return clf, clf.predict_proba(test[columns].to_numpy(float))[:, 1]


def rank(d, s):
    # The frame is already sorted by latitude, longitude and the archival ID.
    return (
        pd.Series(s, index=d.index)
        .groupby([d.cruise, d.date])
        .rank(ascending=False, method="first")
        .astype(int)
    )


def run():
    import sklearn

    t = load()
    allstops = eligible(t)
    f, rec, hist, matrices = make_features(t, allstops)
    base = allstops[
        ["row", "cruise", "date", "issue", "station", "tow", "split", "grid_km"]
        + PLACE
        + SEA
        + ["start_" + c for c in SEA]
    ]
    z = base.merge(f, on="row", how="left", validate="one_to_one")
    assert np.isfinite(
        z[list(set(functools.reduce(operator.iadd, ARMS.values(), [])))].to_numpy()
    ).all()
    assert z.row.to_list() == allstops.row.to_list()
    train = z[z.split == "train"].copy()
    test = z[z.split == "test"].copy()
    assert train.date.max() < test.date.min()
    assert set(test.cruise) == set(HOLD)
    truth = outcomes(train)
    threshold = float(truth.density.quantile(0.75))
    assert threshold > 0 and len(test) > 0
    y = (truth.density >= threshold).astype(int).to_numpy()
    print("Train", len(train), "Test", len(test), "Threshold", threshold, flush=True)
    store = {}
    fits = {}
    for name, cols in ARMS.items():
        model, p = fitmodel(train, test, y, cols)
        if name in {"Images", "Track", "Counts", "TrackImages"}:
            p = np.where(test.usable, p, store["Ocean"])
        fits[name] = model
        store[name] = p
        test[name] = p
        test["rank_" + name] = rank(test, p)
    # Shuffle values only inside existing histories, never introduce future data or reroute the ship.
    rng = np.random.default_rng(SEED)
    shuffled = np.broadcast_to(
        test[ARMS["Images"]].to_numpy(float), (SHUFFLES, len(test), len(ARMS["Images"]))
    ).copy()
    for idx, M, vals in matrices:
        if idx[0] not in test.index:
            continue
        which = test.index.get_indexer(idx)
        assert which.min() >= 0
        for j in range(SHUFFLES):
            shuffled[j, which, -len(IMAGE) :] = np.hstack(
                np.split(M @ vals[rng.permutation(len(vals))], 2)
            )
    prob = (
        fits["Images"]
        .predict_proba(shuffled.reshape(-1, shuffled.shape[-1]))[:, 1]
        .reshape(SHUFFLES, -1)
    )
    prob[:, ~test.usable.values] = store["Ocean"][~test.usable.values]
    np.save(OUT / "shuffle.npy", prob, allow_pickle=False)
    test.to_csv(OUT / "blind.csv", index=False)
    truth.to_csv(OUT / "training.csv", index=False)
    rec.to_csv(OUT / "decisions.csv", index=False)
    hist.to_csv(OUT / "history.csv", index=False)
    t[t.pid.notna()][
        [
            "cruise",
            "station",
            "row",
            "tow",
            "pid",
            "img",
            "lat",
            "lon",
            "imglat",
            "imglon",
            "km",
            "minutes",
            "ifcb",
            "n",
            "ml",
            "good",
        ]
    ].to_csv(OUT / "pairs.csv", index=False)
    files = [
        "PLAN.md",
        "rank.py",
        "pairs.py",
        "image_features.py",
        "score.py",
        "output/emulator.json",
        "input/features.csv",
        "input/ecomon.csv",
        "input/stations.csv",
        "output/ocean.csv",
        "output/decisions.csv",
        "output/history.csv",
        "output/blind.csv",
        "output/training.csv",
        "output/pairs.csv",
        "output/shuffle.npy",
    ]
    summary = {
        "train": len(train),
        "test": len(test),
        "train_cruises": sorted(train.cruise.unique()),
        "test_cruises": sorted(test.cruise.unique()),
        "threshold": threshold,
        "variables": ARMS,
        "seed": SEED,
        "shuffles": SHUFFLES,
        "python": platform.python_version(),
        "numpy": np.__version__,
        "pandas": pd.__version__,
        "sklearn": sklearn.__version__,
        "utc": pd.Timestamp.now(tz="UTC").isoformat(),
        "hashes": {s: sha(s) for s in files},
    }
    (OUT / "lock.json").write_text(json.dumps(summary, indent=2))
    print("RANKINGS SEALED", sha(OUT / "lock.json"), flush=True)


if __name__ == "__main__":
    run()
