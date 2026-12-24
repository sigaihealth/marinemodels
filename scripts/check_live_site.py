#!/usr/bin/env python3
"""Is the live site exactly the staged release?

  python3 scripts/prepare_site_release.py --release <folder>
  python3 scripts/check_live_site.py --release <folder>

Every top-level file of the staged public/ folder, and every data file at a fixed /assets/ address, is compared, byte
for byte, with what https://ocean.sig.ai serves.
The pages name their assets by a hash of the assets' contents, so the same pages also mean the same assets.
Run it after a deploy. Run it before one too, on a release staged from the main branch as it is: a difference then
means that production holds work that is not on main, which a deploy would remove. Exit 1 on any difference.
"""
import argparse
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ORIGIN = "https://ocean.sig.ai/"


def live(name, tries=3):
    address = ORIGIN + ("" if name == "index.html" else name)
    for attempt in range(tries):
        try:
            request = urllib.request.Request(address, headers={"User-Agent": "ocean-release-check", "Cache-Control": "no-cache"})
            with urllib.request.urlopen(request, timeout=30) as answer:
                return answer.read()
        except urllib.error.HTTPError as error:
            if error.code == 404:
                return error.read() if name == "404.html" else None
            if attempt == tries - 1:
                raise
        except urllib.error.URLError:
            if attempt == tries - 1:
                raise
        time.sleep(2 * (attempt + 1))


def differences(public, read=live):
    names = sorted(p.name for p in public.iterdir() if p.is_file() and not p.name.startswith("."))
    names += sorted(f"assets/{p.name}" for p in (public / "assets").glob("*") if p.suffix in {".json", ".csv", ".xlsx"})
    if len(names) < 20:
        raise SystemExit(f"{public} holds only {len(names)} files: stage a release first")
    return names, [name for name in names if read(name) != (public / name).read_bytes()]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--release", type=Path, required=True)
    names, changed = differences(parser.parse_args().release / "public")
    if changed:
        sys.exit(f"{len(changed)} of {len(names)} live files differ from the staged release: {', '.join(changed)}")
    print(f"The live site is the staged release: {len(names)} files compared.")
