"""Recount locked choices directly from the two tow archives and WHOI acquisition metadata."""

import csv
import hashlib
import json
import sys
from collections import Counter, defaultdict
from datetime import UTC, datetime, timedelta
from math import floor, isclose, log1p
from pathlib import Path
from statistics import mean, median
from zoneinfo import ZoneInfo

base = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(".")
raw = Path(sys.argv[2]) if len(sys.argv) > 2 else base / "sources"
net = (
    Path(sys.argv[3]) if len(sys.argv) > 3 else Path("../nextday-0101/input/ecomon.csv")
)


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def rows(p):
    with p.open(newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def groups(t):
    d = defaultdict(list)
    for r in t:
        d[r["study"], r["cruise"], r["date"]].append(r)
    return d


def order(v, model):
    return sorted(
        v, key=lambda r: (-float(r[model]), float(r["lat"]), float(r["lon"]), r["id"])
    )


for name in ["predictions", "pending"]:
    record = json.loads((base / name / "lock.json").read_text())
    for k, digest in record["hashes"].items():
        assert sha(base / k) == digest, k
summary = json.loads((base / "output/results.json").read_text())
assert sha(base / "predictions/lock.json") == summary["locked"]
threshold = summary["threshold"]
local = ZoneInfo("America/New_York")
assert sha(net) == "d4890fd5b2210bd9b6729041ba84c3f8912202a0c654ea7d99e0b94474916bac"
raw_ids = {}
catches = defaultdict(list)
with net.open(encoding="latin1", newline="") as fp:
    for i, r in enumerate(csv.DictReader(fp)):
        if r["ZOO_GEAR"] != "6B3" or r["CRUISE_NAME"] not in (
            "HB2302",
            "HB2303",
            "PC2305",
        ):
            continue
        tow = datetime.strptime(r["DATE"] + " " + r["TIME"], "%d-%b-%y %H:%M").replace(
            tzinfo=UTC
        )
        k = r["CRUISE_NAME"], tow, float(r["LAT"]), float(r["LON"])
        raw_ids[str(i)] = k
        if float(r["CALFIN_100M3"]) >= 0:
            catches[k].append(float(r["CALFIN_100M3"]) / 100)


def netkey(r):
    return "_".join(r[k] for k in ["cruise", "station", "cast"])


extra = {
    netkey(r): r
    for r in rows(raw / "nets.csv")
    if r["taxon_name"] == "Calanus finmarchicus" and r["primary_flag"] == "1"
}
tows = {netkey(r): r for r in rows(raw / "tows.csv") if r["primary_flag"] == "1"}
table = rows(base / "predictions/stations.csv")
scored = {(r["study"], r["id"]): r for r in rows(base / "output/stations.csv")}
assert len(table) == len(scored) == 418
models = ["Ocean", "Stationary", "Forward", "Reverse", "ForwardOnly"]
hits = defaultdict(Counter)
for (s, c, dt), g in groups(table).items():
    for r in g:
        if s == "EcoMon":
            k = raw_ids[r["id"]]
            assert k[0] == c and k[2:] == (float(r["lat"]), float(r["lon"]))
            tow = k[1]
            value = mean(catches[k])
        else:
            q = extra[r["id"]]
            b = tows[r["id"]]
            tow = datetime.fromisoformat(b["datetime_UTC_start"]).replace(tzinfo=UTC)
            assert abs(tow - datetime.fromisoformat(q["date_time_utc"])) <= timedelta(
                minutes=5
            )
            value = float(q["taxon_abundance_100m3"]) / 100
        assert str(tow.astimezone(local).date()) == dt
        assert isclose(value, float(scored[s, r["id"]]["density"]))
        r["is_dense"] = value >= threshold
    for m in models:
        p = order(g, m)
        assert [int(r["rank_" + m]) for r in p] == list(range(1, len(g) + 1))
        if len(g) >= 4:
            hits[s][m] += sum(r["is_dense"] for r in p[:2])
assert hits["EcoMon"] == summary["main"]["hits"]
for s in ("Paired", "Underway"):
    assert hits[s] == summary["survey"][s]["primary"]["hits"]
print("Verified independent net totals", {k: dict(v) for k, v in hits.items()})
paths = rows(base / "predictions/paths.csv") + rows(base / "pending/paths.csv")
for r in paths:
    issued = datetime.fromisoformat(r["issue"])
    when = datetime.fromisoformat(r["img"])
    end = datetime.fromisoformat(r["noon"])
    assert timedelta(hours=1) <= issued - when <= timedelta(hours=36)
    assert issued.astimezone(local).hour == 18 and end.astimezone(local).hour == 12
    assert end.astimezone(local).date().isoformat() == r["date"]
    assert end.astimezone(local).date() - issued.astimezone(local).date() == timedelta(
        days=1
    )
    if r["forward_ok"] == "False":
        assert float(r["imglat"]) == float(r["forward_lat"]) and float(
            r["imglon"]
        ) == float(r["forward_lon"])
print("Timing and fallback positions verified for", len(paths), "trajectories")
a = {r["pid"]: r for r in rows(raw / "transect.csv")}
opt = rows(base / "output/optical_cells.csv")
pred = {r["id"]: r for r in rows(base / "predictions/optical.csv")}
seen = set()
opt_hits = Counter()
errors = defaultdict(list)
for (s, c, dt), g in groups(opt).items():
    for r in g:
        vals = []
        for pid in r["pids"].split():
            u = a[pid]
            assert pid not in seen and u["cruise"] == c and u["ifcb"] == r["ifcb"]
            assert (
                datetime.fromisoformat(u["sample_time"])
                .astimezone(local)
                .date()
                .isoformat()
                == dt
            )
            assert floor(float(u["latitude"]) * 10) == floor(float(r["lat"]) * 10)
            assert floor(float(u["longitude"]) * 8) == floor(float(r["lon"]) * 8)
            seen.add(pid)
            vals.append(log1p(float(u["n_images"]) / float(u["ml_analyzed"])))
        assert len(vals) >= 2 and isclose(median(vals), float(r["observed"]))
    truth = {r["id"] for r in order(g, "observed")[:2]}
    for m in ["stationary", "forward", "reverse"]:
        selected = {r["id"] for r in order([pred[t["id"]] for t in g], m)[:2]}
        opt_hits[m] += len(selected & truth)
        errors[m].append(
            mean(abs(float(pred[r["id"]][m]) - float(r["observed"])) for r in g)
        )
for m, n in opt_hits.items():
    assert n == summary["optical"][m]["hits"] and isclose(
        mean(errors[m]), summary["optical"][m]["daily_mae"]
    )
print(
    "Verified optical totals", len(seen), "independent camera samples", dict(opt_hits)
)
pending = rows(base / "pending/choices.csv")
for (_, c, day), g in groups(pending).items():
    assert all(r["id"] not in extra and r["id"] in tows for r in g)
    assert len(g) == 3
    print(
        "Unscored", c, day, {m: [r["station"] for r in order(g, m)[:2]] for m in models}
    )
print("PASS")
