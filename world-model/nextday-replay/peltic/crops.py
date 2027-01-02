"""Verify archived ZooScan crops without distributing image files or reviewer data."""

from pathlib import Path
import json, time, subprocess, hashlib, concurrent.futures, io
from PIL import Image

root = Path("vault")
root.mkdir(exist_ok=True)


def read(d):
    path = root / (str(d[0]) + ".jpg")
    if not path.exists():
        time.sleep(0.28)
        data = subprocess.run(
            [
                "curl",
                "-fsSL",
                "--retry",
                "2",
                "--max-time",
                "40",
                "https://ecotaxa.obs-vlfr.fr/vault/" + d[11],
            ],
            check=True,
            capture_output=True,
        ).stdout
    else:
        data = path.read_bytes()
    with Image.open(io.BytesIO(data)) as im:
        im.load()
        size = im.size
        if im.format != "JPEG":
            raise ValueError(im.format)
    if not path.exists():
        path.write_bytes(data)
    return [d[0], hashlib.sha256(data).hexdigest(), *size]


if __name__ == "__main__":
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        for proj in [5259, 7313, 9459, 4382, 3841, 1596]:
            v = json.loads(Path("eco/v%d.json" % proj).read_text())
            assert all(
                d[1] == 80126 and d[2] == "V" and d[3] and d[4] for d in v["details"]
            )
            results = list(pool.map(read, v["details"]))
            (root / ("%d.json" % proj)).write_text(json.dumps(results))
            print(proj, len(results), flush=True)
