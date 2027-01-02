"""Grade the sealed two-stop decisions on OOI without refitting."""

from pathlib import Path
from hashlib import sha256
import json
import numpy as np
import pandas as pd


def verify(path):
    for line in Path(path).read_text().splitlines():
        digest, file = line.split(None, 1)
        assert sha256(Path(file).read_bytes()).hexdigest() == digest, file


def blocks(values):
    x = np.asarray(values, dtype=int)
    n = len(x)
    if n < 3:
        return [None, None]
    seq = np.random.default_rng(401).integers(0, n, (10000, (n + 2) // 3))
    idx = (seq[:, :, None] + np.arange(3)) % n
    boot = x[idx.reshape(10000, -1)[:, :n]].sum(axis=1)
    return np.quantile(boot, [0.025, 0.975]).tolist()


def audit(choices, hist):
    scans = pd.read_csv("input/scans.csv").set_index("key")
    for k in ["start", "collected", "ready"]:
        scans[k] = pd.to_datetime(scans[k], format="mixed", utc=True)
    assert choices.key.is_unique
    assert (
        (pd.to_datetime(choices.day) - pd.to_datetime(choices.init)).dt.days.eq(2).all()
    )
    assert not set(choices.key) & set(pd.read_csv("input/train.csv").key)
    assert (choices["at"].str[:10] == choices.day).all()
    for mode, g in hist.groupby("mode"):
        selected = set()
        assert set(g.day) == set(choices.day)
        for row in g.sort_values("day").itertuples(index=False):
            day = choices.loc[choices.day == row.day]
            rank = day[mode + "_rank"]
            assert (
                sorted(rank) == list(range(1, len(day) + 1))
                and (len(day) >= 4) == row.eligible
            )
            stops = set(row.stops.split())
            assert stops == set(day.loc[rank <= 2, "key"]) and len(stops) == min(
                2, len(day)
            )
            issue = pd.Timestamp(row.issue)
            assert pd.Timestamp(row.day, tz="UTC") - issue == pd.Timedelta(hours=6)
            ok = (scans.start >= issue - pd.Timedelta(hours=36)) & (
                scans.collected <= issue - pd.Timedelta(hours=2)
            )
            if mode == "actual":
                ok &= scans.ready <= issue
            expected = set(scans.index[ok])
            if mode != "archive":
                expected &= selected
            if mode == "ocean":
                expected = set()
            assert set(row.history.split()) == expected
            assert not stops & expected
            assert all(k[:4] == row.day[:4] for k in expected)
            if not row.active:
                assert (rank == day.ocean_rank).all()
                assert (day[mode + "_score"] == day.ocean_score).all()
            else:
                assert len(expected) >= 2 and mode != "actual"
            selected |= stops


def score():
    verify("ranks-receipt.sha256")
    verify("protocol.sha256")
    result = Path("grade")
    result.mkdir(exist_ok=True)
    metadata = json.loads(Path("ranks/metadata.json").read_text())
    cut = metadata["cutoff"]
    assert abs(pd.read_csv("input/train.csv").density.quantile(0.75) - cut) < 1e-9
    choices = pd.read_csv("ranks/choices.csv")
    ans = pd.read_csv("answers.csv")
    hist = pd.read_csv("ranks/history.csv", keep_default_na=False)
    a = choices.merge(ans, on="key", validate="one_to_one")
    assert len(a) == len(choices) and a.density.notna().all()
    audit(a, hist)
    a["dense"] = a.density >= cut
    a["eligible"] = a.groupby("day").key.transform("size") >= 4
    a["repeat"] = a.historical > 0
    modes = hist["mode"].unique().tolist()
    daily = []
    for day, g in a[a.eligible].groupby("day"):
        base = set(g.loc[g.ocean_rank <= 2, "key"])
        dense = set(g.loc[g.dense, "key"])
        for mode in modes:
            pick = g[g[mode + "_rank"] <= 2].sort_values(mode + "_rank")
            keys = set(pick.key)
            assert len(pick) == 2 and len(set(zip(pick.lat, pick.lon))) == 2
            win = keys - base
            loss = base - keys
            info = hist.loc[(hist.day == day) & (hist["mode"] == mode)].iloc[0]
            daily.append(
                dict(
                    year=int(day[:4]),
                    day=day,
                    mode=mode,
                    candidates=len(g),
                    dense=len(dense),
                    possible=min(2, len(dense)),
                    hits=len(keys & dense),
                    false=2 - len(keys & dense),
                    stops=" ".join(pick.key),
                    changed=len(win),
                    added=len(win & dense),
                    lost=len(loss & dense),
                    net=len(win & dense) - len(loss & dense),
                    updated=int(info.active),
                    history=info.history,
                    mean_density=pick.density.mean(),
                    best=int(pick.density.max() == g.density.max()),
                    all_listed=int(g.listed.all()),
                    fully_matched=int(
                        g.key.isin(pd.read_csv("input/scans.csv").key).all()
                    ),
                    repeat=int(g.repeat.all()),
                    random_hits=2 * len(dense) / len(g),
                )
            )
    d = pd.DataFrame(daily)
    d.to_csv(result / "days.csv", index=False)
    a.to_csv(result / "stations.csv", index=False)
    summary = []
    for (year, mode), g in d.groupby(["year", "mode"], sort=False):
        low, high = blocks(g.net)
        summary.append(
            dict(
                year=year,
                mode=mode,
                days=len(g),
                stops=2 * len(g),
                candidates=g.candidates.sum(),
                dense=g.dense.sum(),
                possible=g.possible.sum(),
                hits=g.hits.sum(),
                false=g.false.sum(),
                recall=g.hits.sum() / g.dense.sum() if g.dense.sum() else np.nan,
                best_days=g.best.sum(),
                mean_density=g.mean_density.mean(),
                random_hits=g.random_hits.sum(),
                updated=g.updated.sum(),
                changed=g.changed.sum(),
                added=g.added.sum(),
                lost=g.lost.sum(),
                delta=g.net.sum(),
                wins=(g.net > 0).sum(),
                ties=(g.net == 0).sum(),
                losses=(g.net < 0).sum(),
                block_low=low,
                block_high=high,
            )
        )
    sm = pd.DataFrame(summary)
    sm.to_csv(result / "summary.csv", index=False)
    seeds = pd.read_csv("ranks/paired_seeds.csv")
    assert (
        len(seeds) == len(a) * 31
        and not seeds.duplicated(["key", "seed"]).any()
        and set(seeds.seed) == set(range(401, 432))
    )
    b = seeds.merge(
        a[["key", "day", "eligible", "year", "dense", "images_rank", "ocean_rank"]],
        on="key",
        validate="many_to_one",
    )
    for k in ["images", "ocean"]:
        assert (b.loc[b.seed == 401, k] == b.loc[b.seed == 401, k + "_rank"]).all()
        b[k + "_hit"] = (b[k] <= 2) & b.dense
    b = b[b.eligible].copy()
    assert (
        (
            b.groupby(["seed", "day"])[["ocean", "images"]].apply(
                lambda g: (g <= 2).sum()
            )
            == 2
        )
        .all()
        .all()
    )
    b["swap"] = (b.images <= 2) & (b.ocean > 2)
    s = (
        b.groupby(["year", "seed"])[["ocean_hit", "images_hit", "swap"]]
        .sum()
        .reset_index()
    )
    s["delta"] = s.images_hit - s.ocean_hit
    s.to_csv(result / "seed_check.csv", index=False)
    for y, g in s.groupby("year"):
        print("seed deltas", y, g.delta.value_counts().to_dict())
    print(
        sm[sm["mode"].isin(["ocean", "images", "actual", "archive", "blend"])][
            [
                "year",
                "mode",
                "stops",
                "hits",
                "updated",
                "changed",
                "added",
                "lost",
                "delta",
            ]
        ].to_string(index=False)
    )


if __name__ == "__main__":
    score()
