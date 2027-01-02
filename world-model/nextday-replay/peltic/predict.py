"""Forecast only. The test tow answer file is deliberately absent here."""

import hashlib, json, sys, platform
from pathlib import Path
from functools import lru_cache
import numpy as np
import pandas as pd
import sklearn
from sklearn.ensemble import ExtraTreesClassifier
from scipy.stats import rankdata
from ocean import dist, FIELDS

PHYS = ["lat", "lon", "bathy", "sin", "cos"] + FIELDS
CONTENT = ["concentration", "area", "major", "shape"]


def digest(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def sortp(prob, lat, lon, keys):
    order = np.lexsort((keys, lon, lat, -prob))
    rank = np.empty(len(prob), int)
    rank[order] = np.arange(1, len(prob) + 1)
    return rank


def eligible(obs, day, year):
    issue = pd.Timestamp(day, tz="UTC") - pd.Timedelta(hours=6)
    return obs.loc[
        (obs.year == year)
        & (obs.start >= issue - pd.Timedelta(hours=36))
        & (obs.collected <= issue - pd.Timedelta(hours=2))
    ], issue


class Window:
    def __init__(self, frame, obs):
        self.year = int(frame.year.iloc[0])
        self.day = frame.day.iloc[0]
        self.keys = frame.key.to_numpy(dtype=str)
        self.X = frame[PHYS].to_numpy(float)
        self.z = frame.plan.to_numpy(float)
        h, self.issue = eligible(obs, self.day, self.year)
        self.hkeys = h.key.to_numpy(dtype=str)
        self.age = (self.issue - h.collected).dt.total_seconds().to_numpy() / 3600
        self.ready = (h.ready <= self.issue).to_numpy()
        self.C = h[CONTENT].to_numpy(float)
        self.range = dist(
            self.X[:, 0, None],
            self.X[:, 1, None],
            h.lat.to_numpy()[None, :],
            h.lon.to_numpy()[None, :],
        )
        z = h.tow_z.to_numpy()[None, :]
        self.ratio = np.minimum(self.z[:, None], z) / np.maximum(self.z[:, None], z)
        self.rows = frame.index.to_numpy()
        assert all(k not in self.hkeys for k in self.keys)

    def allowed(self, picked, mode):
        return tuple(
            j
            for j, k in enumerate(self.hkeys)
            if (picked is None or k in picked) and (mode != "actual" or self.ready[j])
        )

    @lru_cache(maxsize=4096)
    def evidence(self, h, mode="images"):
        content = mode not in ["geometry", "count"]
        k = 4 if content else int(mode == "count")
        if len(h) < 2:
            return np.zeros((len(self.keys), 4 + 2 * k)), False
        d = self.range[:, h]
        a = self.age[list(h)]
        r = self.ratio[:, h]
        raw = np.exp(-d / 50 - a[None, :] / 18) * r**2
        if mode == "overlap":
            raw = raw * (r >= 2 / 3)
            if (raw.sum(axis=1) == 0).any():
                return np.zeros((len(self.keys), 4 + 2 * k)), False
        w = raw / raw.sum(axis=1, keepdims=True)
        geo = np.column_stack(
            [d.min(axis=1), w @ a, (w * r).sum(axis=1), raw.sum(axis=1)]
        )
        vals = self.C[list(h), :k].copy()
        if mode == "shuffle":
            # Nonzero cyclic shift to break associations even for two samples.
            shift = 1 + int(hashlib.sha256(self.day.encode()).hexdigest()[:6], 16) % (
                len(h) - 1
            )
            vals = np.roll(vals, shift, axis=0)
        avg = w @ vals
        return np.column_stack([geo, avg, avg - vals.mean(axis=0)]), True


def load():
    menu = pd.read_csv("input/menu.csv")
    assert set(menu) == set(["key", "lat", "lon", "day", "year", "cruise"])
    obs = pd.read_csv("input/scans.csv")
    assert set(obs) == set(["key", "start", "collected", "ready", "tow_z"] + CONTENT)
    for k in ["start", "collected", "ready"]:
        obs[k] = pd.to_datetime(obs[k], format="mixed", utc=True)
    obs = obs.merge(menu, on="key", validate="one_to_one").sort_values(
        ["collected", "key"]
    )
    assert (obs.start <= obs.collected).all() and (obs.ready >= obs.collected).all()
    assert obs[CONTENT + ["tow_z"]].notna().all().all()
    grid = menu.merge(pd.read_csv("fields.csv"), on="key", validate="one_to_one")
    assert len(grid) == len(menu)
    grid = (
        grid.loc[grid.km <= 20]
        .sort_values(["day", "lat", "lon", "key"])
        .reset_index(drop=True)
    )
    train = grid.merge(pd.read_csv("input/train.csv"), on="key", validate="one_to_one")
    assert (train.year < 2021).all() and len(train) == (grid.year < 2021).sum()
    assert not set(grid.key[grid.year >= 2021]) & set(train.key)
    cut = train.density.quantile(0.75)

    def planned(row):
        previous = train.loc[train.year != row.year]
        d = dist(row.lat, row.lon, previous.lat, previous.lon)
        s = previous[d <= 5]
        return (s.z.median() if len(s) else max(5, row.bathy - 10), d.min(), len(s))

    grid[["plan", "repeat_km", "historical"]] = [planned(r) for r in grid.itertuples()]
    windows = [Window(group, obs) for day, group in grid.groupby("day", sort=True)]
    tr = [w for w in windows if w.year < 2021]
    te = [w for w in windows if w.year >= 2021]
    tkeys = np.concatenate([w.keys for w in tr])
    truth = (train.set_index("key").loc[tkeys, "density"].to_numpy() >= cut).astype(int)
    trainx = {"ocean": np.vstack([w.X for w in tr])}
    for mode in ["images", "geometry", "count", "shuffle", "overlap"]:
        ext = np.vstack([w.evidence(w.allowed(None, mode), mode)[0] for w in tr])
        trainx[mode] = np.column_stack([trainx["ocean"], ext])
    exposure = sum(len(w.keys) for w in tr if len(w.hkeys) >= 2)
    assert exposure > 0 and np.isfinite(trainx["images"]).all()
    print(
        "Train",
        len(train),
        "exposed rows",
        exposure,
        "exposed days",
        sum(len(w.hkeys) >= 2 for w in tr),
        "threshold",
        cut,
        flush=True,
    )
    tests = grid[grid.year >= 2021].copy().reset_index(drop=True)
    assert np.array_equal(np.concatenate([w.keys for w in te]), tests.key.values)
    return tests, te, trainx, truth, cut, exposure


def fit(x, y, seed):
    return ExtraTreesClassifier(
        n_estimators=400,
        min_samples_leaf=8,
        max_depth=7,
        max_features=1.0,
        random_state=seed,
        n_jobs=1,
    ).fit(x, y)


def proba(model, X):
    # Small chronological batches. Avoid repeated ensemble validation overhead.
    z = np.ascontiguousarray(X, dtype=np.float32)
    assert np.isfinite(z).all() and z.shape[1] == model.n_features_in_
    return np.mean(
        [t.predict_proba(z, check_input=False)[:, 1] for t in model.estimators_], axis=0
    )


def policy(mode, te, base, model):
    picked = set()
    ranks = []
    scores = []
    logs = []
    start = 0
    for w in te:
        end = start + len(w.keys)
        p = base[start:end].copy()
        h = (
            w.allowed(None if mode == "archive" else picked, mode)
            if mode != "ocean"
            else ()
        )
        feats, active = w.evidence(h, mode)
        if active:
            if mode == "blend":
                p = (rankdata(p) + rankdata(feats[:, 4])) / (2 * len(p)) + 1e-8 * p
            else:
                p = proba(model, np.column_stack([w.X, feats]))
        rank = sortp(p, w.X[:, 0], w.X[:, 1], w.keys)
        chosen = w.keys[rank <= 2]
        assert len(chosen) == min(2, len(p))
        history = [w.hkeys[j] for j in h]
        if mode != "archive":
            assert set(history) <= picked
        logs.append(
            [
                mode,
                w.day,
                w.issue.isoformat(),
                len(p),
                len(p) >= 4,
                active,
                " ".join(history),
                " ".join(chosen),
            ]
        )
        picked.update(chosen)
        ranks.extend(rank)
        scores.extend(p)
        start = end
    return ranks, scores, logs


def run(n):
    tests, te, trainx, truth, cut, exposure = load()
    runs = []
    all_logs = []
    for seed in range(401, 401 + n):
        full = seed == 401
        fits = {
            m: fit(x, truth, seed)
            for m, x in trainx.items()
            if full or m in ["ocean", "images"]
        }
        base = fits["ocean"].predict_proba(tests[PHYS].to_numpy())[:, 1]
        assert np.allclose(proba(fits["ocean"], tests[PHYS].to_numpy()), base)
        res = tests[["key", "day", "year"]].copy()
        res["seed"] = seed
        for mode in ["ocean", "images"] + (
            ["actual", "geometry", "count", "shuffle", "overlap", "archive", "blend"]
            if full
            else []
        ):
            model = fits.get(mode, fits["images"])
            r, p, log = policy(mode, te, base, model)
            res[mode] = r
            if full:
                tests[mode + "_rank"] = r
                tests[mode + "_score"] = p
                all_logs.extend(log)
                if mode == "actual":
                    assert np.array_equal(r, res.ocean) and np.array_equal(p, base)
        runs.append(res[["key", "seed", "ocean", "images"]])
        if full or seed % 10 == 0:
            print("seed", seed, "complete", flush=True)
    Path("ranks").mkdir(exist_ok=True)
    tests.to_csv("ranks/choices.csv", index=False, float_format="%.10g")
    pd.concat(runs).to_csv("ranks/paired_seeds.csv", index=False)
    hist = pd.DataFrame(
        all_logs,
        columns=[
            "mode",
            "day",
            "issue",
            "choices",
            "eligible",
            "active",
            "history",
            "stops",
        ],
    )
    hist.to_csv("ranks/history.csv", index=False)
    meta = dict(
        training=len(truth),
        positives=int(truth.sum()),
        exposed=exposure,
        cutoff=float(cut),
        seeds=n,
        python=platform.python_version(),
        sklearn=sklearn.__version__,
        numpy=np.__version__,
        pandas=pd.__version__,
    )
    Path("ranks/metadata.json").write_text(json.dumps(meta, indent=2))
    print(hist[hist.eligible].groupby("mode").active.sum().to_dict(), flush=True)
    for f in sorted(Path("ranks").glob("*")):
        print(digest(f), f, flush=True)


if __name__ == "__main__":
    run(int(sys.argv[1]) if len(sys.argv) > 1 else 31)
