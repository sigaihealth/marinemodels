"""Summarize WHOI instrument image features, retaining digests rather than whole source tables."""

import hashlib
import io
import json
import re
import subprocess
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

DATA = "https://ifcb-data.whoi.edu/NESLTER_transect/"
LOCK = threading.Lock()
prev = 0
dest = Path("features")


def extract(row):
    global prev
    pid = row.pid
    if not re.fullmatch(r"D[0-9]{8}T[0-9]{6}_IFCB[0-9]+", pid):
        raise ValueError(f"Unexpected bin ID: {pid!r}")
    path = dest / (pid + ".json")
    if path.exists():
        return "cached"
    for retry in range(3):
        try:
            with LOCK:
                time.sleep(max(0, prev + 0.68 - time.monotonic()))
                prev = time.monotonic()
            url = DATA + pid + "_features.csv"
            p = subprocess.run(
                [
                    "curl",
                    "-fsSL",
                    "--compressed",
                    "--max-time",
                    "48",
                    "--connect-timeout",
                    "12",
                    url,
                ],
                capture_output=True,
                check=False,
            )
            if p.returncode:
                if b"404" in p.stderr:
                    return "404"
                raise ValueError(p.stderr[:130])
            data = p.stdout
            a = pd.read_csv(io.BytesIO(data))
            if not len(a) or a.roi_number.duplicated().any() or len(a) != row.n:
                raise ValueError(("ROI mismatch", len(a), row.n))
            x = a.dropna(subset=["EquivDiameter", "Eccentricity", "Solidity", "Area"])
            x = x[
                (x.EquivDiameter > 0)
                & (x.Area > 0)
                & x.Eccentricity.between(0, 1)
                & x.Solidity.between(0, 1.001)
            ]
            if len(x) < 0.8 * len(a):
                return "low-valid"
            stats = {
                "pid": pid,
                "n_roi": len(a),
                "good": len(x),
                "sha256": hashlib.sha256(data).hexdigest(),
                "diam50": x.EquivDiameter.median(),
                "diam90": x.EquivDiameter.quantile(0.9),
                "elong": x.Eccentricity.mean(),
                "solid": x.Solidity.mean(),
                "chain": (x.numBlobs > 1).mean(),
                "large": (x.EquivDiameter >= 50).mean(),
            }
            path.write_text(json.dumps(stats, allow_nan=False))
            return "ok"
        except (
            OSError,
            ValueError,
            KeyError,
            AttributeError,
            subprocess.SubprocessError,
        ) as e:
            if retry == 2:
                print(pid, str(e), flush=True)
                return "bad"
            time.sleep(1 + 2 * retry)


if __name__ == "__main__":
    from collections import Counter

    dest.mkdir(exist_ok=True)
    t = (
        pd.read_csv("sources/request.csv")
        .dropna(subset=["pid"])
        .sample(frac=1, random_state=401)
    )
    print("Fetching", len(t), flush=True)
    c = Counter()
    with ThreadPoolExecutor(3) as pool:
        for i, status in enumerate(pool.map(extract, t.itertuples()), 1):
            c[status] += 1
            if i % 25 == 0 or i < 4 or i == len(t):
                print(i, c, flush=True)
    if c["ok"] + c["cached"] != len(t):
        raise RuntimeError(f"Incomplete matching set: {c}")
    rows = [json.loads((dest / (pid + ".json")).read_text()) for pid in sorted(t.pid)]
    features = pd.DataFrame(rows).set_index("pid")
    expected = t.set_index("pid").n.sort_index()
    if (
        not features.index.is_unique
        or not features.index.equals(expected.index)
        or not features.n_roi.eq(expected).all()
    ):
        raise ValueError(
            "Feature bins must correspond exactly to the paired sample IDs and ROI counts."
        )
    features.to_csv("sources/features.csv")
