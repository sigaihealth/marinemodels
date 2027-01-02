"""Score a new NES-LTER 335 µm unstaged release without changing the sealed picks."""

import argparse
import csv
import hashlib
import json
from collections import defaultdict
from datetime import datetime, timedelta
from math import isfinite
from pathlib import Path

LOCK = "73445aca493e1e2c4778dc7d2ba796a948f22953d87c8eb0776d0ad97ee28fe9"
MODELS = ("Ocean", "Stationary", "Forward", "Reverse", "ForwardOnly")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rows(path):
    with path.open(newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def find_density(station, matches):
    if len(matches) != 1:
        return None
    row = matches[0]
    if row["primary_flag"] != "1" or row["taxon_code"] != "101":
        return None
    try:
        abundance = float(row["taxon_abundance_100m3"])
        dt = datetime.fromisoformat(row["date_time_utc"])
        t0 = datetime.fromisoformat(station["tow"])
        if abs(dt - t0) > timedelta(minutes=5):
            return None
        return abundance / 100 if isfinite(abundance) and abundance >= 0 else None
    except (ValueError, TypeError):
        return None


def evaluate(base, counts):
    path = base / "pending/lock.json"
    if digest(path) != LOCK:
        raise ValueError("Wrong reservation")
    lock = json.loads(path.read_text())
    for name, expected in lock["hashes"].items():
        if digest(base / name) != expected:
            raise ValueError("Record changed: " + name)
    grouped = defaultdict(list)
    for r in rows(counts):
        if "haul_factor_100m3_335" not in r or any("stage" in k.lower() for k in r):
            raise ValueError("Use the 335 µm unstaged abundance table per 100 m³")
        if r["taxon_name"] == "Calanus finmarchicus":
            grouped["_".join(r[k] for k in ("cruise", "station", "cast"))].append(r)
    days = defaultdict(list)
    for r in rows(base / "pending/choices.csv"):
        r["density"] = find_density(r, grouped[r["id"]])
        days[r["cruise"], r["date"]].append(r)
    result = []
    for (cruise, date), data in sorted(days.items()):
        missing = [r["id"] for r in data if r["density"] is None]
        out = {"cruise": cruise, "date": date, "incomplete": missing, "scored": False}
        if len(data) != 3:
            raise ValueError("Expected three candidate stations")
        if not missing:
            out.update(
                scored=True, hits={}, density_m3={r["id"]: r["density"] for r in data}
            )
            for model in MODELS:
                picks = [r for r in data if int(r["rank_" + model]) <= 2]
                if len(picks) != 2:
                    raise ValueError("Expected two frozen choices")
                out["hits"][model] = sum(
                    r["density"] >= lock["threshold"] for r in picks
                )
        result.append(out)
    return {
        "counts_sha256": digest(counts),
        "threshold": lock["threshold"],
        "supplementary": result,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("unstaged_counts", type=Path)
    args = parser.parse_args()
    print(json.dumps(evaluate(args.archive, args.unstaged_counts), indent=2))
