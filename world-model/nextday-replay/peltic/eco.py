"""Cached public survey reads. No personal access tokens needed."""

import json, subprocess, time
from pathlib import Path


def fetch(dest, url, body=None):
    dest = Path(dest)
    if dest.exists():
        return dest.read_bytes()
    dest.parent.mkdir(exist_ok=True, parents=True)
    time.sleep(0.35)
    cmd = ["curl", "-fsSL", "--compressed", "--max-time", "120", "--retry", "2"]
    if body is not None:
        cmd.extend(["-H", "Content-Type: application/json", "-d", json.dumps(body)])
    raw = subprocess.run(cmd + [url], check=True, capture_output=True).stdout
    if dest.suffix == ".json":
        json.loads(raw)
    dest.write_bytes(raw)
    return raw


def get(stem, path, body=None):
    dest = Path("eco", stem + ".json")
    if not path and not dest.exists():
        raise FileNotFoundError("Run pull.py to populate the local research cache")
    return json.loads(fetch(dest, "https://ecotaxa.obs-vlfr.fr/api/" + path, body))


def batch(items, n):
    return [items[i : i + n] for i in range(0, len(items), n)]


def ids(values):
    return ",".join(map(str, values))
