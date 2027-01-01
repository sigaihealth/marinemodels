"""Recount every hit from the raw NOAA archive and saved probabilities without model code."""

import csv
import hashlib
import json
import sys
from collections import Counter, defaultdict
from datetime import UTC, datetime, timedelta
from math import asin, cos, isclose, radians, sin, sqrt
from pathlib import Path
from statistics import mean, quantiles
from zoneinfo import ZoneInfo

base = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(".")
net = Path(sys.argv[2]) if len(sys.argv) > 2 else base / "input/ecomon.csv"
out = base / "output"
assert __debug__, "Verification requires Python assertions"
est = ZoneInfo("America/New_York")
parse = datetime.fromisoformat


def read(name):
    with (out / name).open(newline="") as fp:
        return list(csv.DictReader(fp))


def hav(la, lo, y, x):
    return 12742 * asin(
        sqrt(
            sin(radians(y - la) / 2) ** 2
            + cos(radians(la)) * cos(radians(y)) * sin(radians(x - lo) / 2) ** 2
        )
    )


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


lock = json.loads((out / "lock.json").read_text())
for p, h in lock["hashes"].items():
    assert sha(net if p == "input/ecomon.csv" else base / p) == h, p
results = json.loads((out / "results.json").read_text())
s = read("ocean.csv")
hold = {"HB2302", "HB2303", "PC2305"}
cruises = {r["cruise"] for r in s}
measures = defaultdict(list)
raw = {}
with net.open(encoding="latin1", newline="") as fp:
    for idx, r in enumerate(csv.DictReader(fp)):
        if r["CRUISE_NAME"] not in cruises or r["ZOO_GEAR"] != "6B3":
            continue
        tm = datetime.strptime(r["DATE"] + " " + r["TIME"], "%d-%b-%y %H:%M").replace(
            tzinfo=UTC
        )
        k = (r["CRUISE_NAME"], tm, float(r["LAT"]), float(r["LON"]))
        raw[str(idx)] = (k, r["STATION"])
        if r["CALFIN_100M3"] and float(r["CALFIN_100M3"]) >= 0:
            measures[k].append(float(r["CALFIN_100M3"]) / 100)


def key(r):
    return (r["cruise"], parse(r["tow"]), float(r["lat"]), float(r["lon"]))


def group(r):
    return r["cruise"], r["date"]


valid = defaultdict(list)
pairs = {}
for r in s:
    assert raw[r["row"]] == (key(r), r["station"])
    dt = parse(r["tow"]).astimezone(est)
    assert r["date"] == dt.date().isoformat()
    prev = (dt - timedelta(days=1)).replace(hour=18, minute=0)
    assert prev == parse(r["issue"])
    assert r["initialized"] == (dt.date() - timedelta(days=2)).isoformat()
    if r["pid"]:
        assert r["pid"] not in pairs
        assert abs(parse(r["img"]) - parse(r["tow"])) <= timedelta(hours=1)
        sep = hav(*map(float, [r["lat"], r["lon"], r["imglat"], r["imglon"]]))
        assert sep <= 5 and isclose(sep, float(r["km"]), abs_tol=1e-8)
        pairs[r["pid"]] = r
    if r["sst"] and float(r["grid_km"]) <= 20:
        valid[group(r)].append(r)
eligible = {r["row"]: r for day in valid.values() if len(day) >= 4 for r in day}
a = read("blind.csv")
train = read("training.csv")
assert len(eligible) == len(train) + len(a) == len({key(r) for r in train + a})
assert {r["row"] for r in train + a} == set(eligible)
assert all(
    group(eligible[r["row"]]) == group(r) and key(r) == key(eligible[r["row"]])
    for r in train + a
)
assert all(r["cruise"] in hold and r["date"].startswith("2023") for r in a)
assert all(r["cruise"] not in hold and r["date"] < "2023" for r in train)
assert not {"dense", "density", "CALFIN_100M3"} & set(a[0])
d = {r["row"]: mean(measures[key(r)]) for r in train + a}
assert all(
    isclose(d[r["row"]], float(r["density"])) for r in train + read("scored.csv")
)
q = quantiles([d[r["row"]] for r in train], n=100, method="inclusive")
cut = q[74]
assert isclose(cut, lock["threshold"]) and isclose(cut, results["cut"])
hist = defaultdict(set)
for r in read("history.csv"):
    p = pairs[r["pid"]]
    assert (
        p["cruise"] == r["cruise"]
        and parse(p["tow"]) == parse(r["history_tow"])
        and parse(p["img"]) == parse(r["image_time"])
    )
    hist[group(r)].add(r["pid"])
for groupid, day in valid.items():
    if len(day) < 4:
        continue
    issue = parse(day[0]["issue"])
    permitted = {
        pid
        for pid, p in pairs.items()
        if p["cruise"] == groupid[0]
        and 3600 <= (issue - parse(p["img"])).total_seconds() <= 129600
        and 7200 <= (issue - parse(p["tow"])).total_seconds() <= 129600
    }
    assert hist[groupid] == (permitted if len(permitted) >= 2 else set())
    assert not hist[groupid] & {r["pid"] for r in day}

byday = defaultdict(list)
for r in a:
    byday[group(r)].append(r)
hits = Counter()
days = []
changes = []
for (cr, date), day in sorted(byday.items()):
    rank = {}
    for model in results["models"]:
        rows = sorted(
            day,
            key=lambda r: (
                -float(r[model]),
                float(r["lat"]),
                float(r["lon"]),
                int(r["row"]),
            ),
        )
        assert list(range(1, len(rows) + 1)) == [int(r["rank_" + model]) for r in rows]
        rank[model] = [r["row"] for r in rows]
        hits[model] += sum(d[i] >= cut for i in rank[model][:2])
    oc, im = [set(rank[m][:2]) for m in ("Ocean", "Images")]
    count = lambda ids: sum(d[i] >= cut for i in ids)
    dense = count(rank["Ocean"])
    dup = any(len(measures[key(r)]) > 1 for r in day)
    days.append(
        {
            "cruise": cr,
            "date": date,
            "replicate": dup,
            "stations": len(day),
            "dense": dense,
            "ceiling": min(2, dense),
            "random_expected": 2 * dense / len(day),
            "ocean": count(oc),
            "images": count(im),
            "gained": count(im - oc),
            "released": count(oc - im),
            "swaps": len(im - oc),
            "gain": count(im) - count(oc),
        }
    )
    if count(im) != count(oc):
        fmt = lambda ids: sorted(
            [(eligible[i]["station"], round(d[i], 2)) for i in ids]
        )
        changes.append((cr, date, fmt(oc - im), fmt(im - oc)))
assert all(hits[k] == results["models"][k]["hits"] for k in hits)
for keyname, col in [
    ("added_hits", "gained"),
    ("lost_hits", "released"),
    ("swaps", "swaps"),
    ("net", "gain"),
]:
    assert results[keyname] == sum(day[col] for day in days)
print("Verified source files, complete histories, issue times, 7 rankings and scores.")
print("Pairs", len(pairs), "train", len(train), "test", len(a), "cutoff", cut)
print("Hits", dict(hits))
for name, recs in [
    ("All", days),
    ("No replicate days", [r for r in days if not r["replicate"]]),
    ("Image history", [r for r in days if hist[r["cruise"], r["date"]]]),
    ("Mixed days", [r for r in days if 0 < r["dense"] < r["stations"]]),
]:
    print(
        name,
        len(recs),
        {
            col: round(sum(r[col] for r in recs), 3)
            for col in [
                "ocean",
                "images",
                "ceiling",
                "random_expected",
                "gained",
                "released",
                "swaps",
            ]
        },
    )
print("Days with no dense stations", sum(not r["dense"] for r in days))
print("Days with every station dense", sum(r["dense"] == r["stations"] for r in days))
print("Swaps that changed catch success, out then in", *changes, sep="\n")
print("Archived rankings SHA-256", sha(out / "lock.json"))
if len(sys.argv) > 3:
    with Path(sys.argv[3]).open("w", newline="") as fp:
        writer = csv.DictWriter(fp, fieldnames=list(days[0]))
        writer.writeheader()
        writer.writerows(days)
if len(sys.argv) > 4:
    # Descriptive, post-score export only. The ranker must never consume this file.
    rows = []
    for pid, r in pairs.items():
        vals = measures[key(r)]
        rows.append(
            {
                "cruise": r["cruise"],
                "first_station_id": r["station"],
                "tow_time_utc": r["tow"],
                "net_lat": r["lat"],
                "net_lon": r["lon"],
                "gear": r["ZOO_GEAR"],
                "calanus_finmarchicus_per_m3": round(mean(vals), 6) if vals else "",
                "net_records": len(vals),
                "ifcb_sample": pid,
                "sample_url": f"https://ifcb-data.whoi.edu/NESLTER_broadscale/{pid}.html",
                "image_time_utc": r["img"],
                "image_lat": r["imglat"],
                "image_lon": r["imglon"],
                "image_regions": int(float(r["n"])),
                "analyzed_ml": r["ml"],
                "distance_km": round(float(r["km"]), 4),
                "image_minus_tow_min": round(float(r["minutes"]), 3),
                "eligible_for_station_scoring": r["row"] in eligible,
                "period": "held out" if r["cruise"] in hold else "training",
            }
        )
    with Path(sys.argv[4]).open("w", newline="") as fp:
        writer = csv.DictWriter(fp, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
