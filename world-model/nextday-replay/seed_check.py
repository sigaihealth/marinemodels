"""Post-score sensitivity only. Fit every seed in 402..431 and report all outcomes."""

import argparse
import json
from pathlib import Path

import pandas as pd
from sklearn.ensemble import ExtraTreesClassifier

from rank import ARMS, rank, sha


def check(out):
    lock = json.loads((out / "lock.json").read_text())
    for name in ("blind.csv", "training.csv"):
        assert sha(out / name) == lock["hashes"]["output/" + name]
    a = pd.read_csv(out / "training.csv", float_precision="round_trip")
    b = pd.read_csv(out / "blind.csv", float_precision="round_trip")
    assert set(a.cruise).isdisjoint(b.cruise)
    assert "density" not in b and lock["seed"] == 401
    assert b.groupby(["cruise", "date"]).usable.nunique().eq(1).all()
    y = (a.density >= lock["threshold"]).astype(int).to_numpy()
    selections = []
    for seed in range(402, 432):
        ranks = {}
        for name in ("Ocean", "Images"):
            columns = ARMS[name]
            assert columns == lock["variables"][name]
            m = ExtraTreesClassifier(
                n_estimators=400,
                max_depth=7,
                min_samples_leaf=8,
                max_features=None,
                bootstrap=False,
                criterion="gini",
                random_state=seed,
                n_jobs=3,
            )
            m.fit(a[columns].to_numpy(float), y)
            pred = m.predict_proba(b[columns].to_numpy(float))[:, 1]
            ranks[name] = rank(b, pred)
        ocean = ranks["Ocean"] <= 2
        images = (ranks["Images"] <= 2).where(b.usable, ocean)
        assert ocean.sum() == images.sum() == 2 * len(b.groupby(["cruise", "date"]))
        selections.append((seed, ocean, images))
    truth = pd.read_csv(out / "scored.csv", float_precision="round_trip")
    assert truth.row.equals(b.row)
    dense = truth.density >= lock["threshold"]
    result = []
    for seed, ocean, images in selections:
        x = int((ocean & dense).sum())
        z = int((images & dense).sum())
        result.append(
            {
                "seed": seed,
                "ocean_hits": x,
                "image_hits": z,
                "difference": z - x,
                "picks_per_model": int(ocean.sum()),
                "exchanges": int((images & ~ocean).sum()),
            }
        )
    return pd.DataFrame(result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("output"))
    parser.add_argument("--save", type=Path, default=Path("seeds.csv"))
    cli = parser.parse_args()
    data = check(cli.output)
    data.to_csv(cli.save, index=False)
    print(data.describe().to_string())
    print(
        "Image gains / ties / losses:",
        (data.difference > 0).sum(),
        (data.difference == 0).sum(),
        (data.difference < 0).sum(),
    )
