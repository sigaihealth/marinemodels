"""Stage the Ocean website and its versioned public assets in the existing Vercel project."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
CACHE = "public, max-age=31536000, immutable"
# Include this build transform in the bundle fingerprint so a URL always identifies the same bytes.
# Only relative references are versioned. Absolute https://ocean.sig.ai/assets/ addresses (JSON-LD contentUrl,
# social preview images) and the public data downloads (top-level .json, .csv and .xlsx files, such as
# assets/ocean-sources.json) keep their stable /assets/ path, because search engines, dataset indexes and
# bookmarks keep those links after the next release removes the old /_static/ version.
ASSET_START = re.compile(r"""(?P<quote>["'`])/?assets/(?!reports/)(?![\w.-]+\.(?:json|csv|xlsx)\b)""")
# Generated pages and data must match their sources before anything is staged.
SYNC_CHECKS = ("sync_navigation.py", "sync_site_metadata.py", "sync_ocean_sources.py", "sync_model_catalog.py",
               "test_ocean_sources.py", "check_site_links.py")
STATIC_EXTENSIONS = {".js", ".mjs", ".css", ".json"}
REPORT_NAME = re.compile(r"([a-f0-9]{16})\.(jpg|png|mp4)")


def versioned_references(source, prefix):
    return ASSET_START.sub(lambda match: match["quote"] + prefix, source)


def version_assets(public):
    assets = SITE / "assets"
    digest = hashlib.sha256(Path(__file__).read_bytes())
    ordinary = []
    for path in sorted(p for p in assets.rglob("*") if p.is_file()):
        name = path.relative_to(assets)
        raw = path.read_bytes()
        if name.parts[0] == "reports":
            match = REPORT_NAME.fullmatch(name.name)
            if not match or hashlib.sha256(raw).hexdigest()[:16] != match[1]:
                raise ValueError(f"Report asset does not match its content hash: {name}")
            continue
        ordinary.append((name, path))
        digest.update(name.as_posix().encode() + b"\0" + hashlib.sha256(raw).digest())
    version = digest.hexdigest()[:24]
    prefix = f"/_static/{version}/"
    target = public / "_static" / version
    for name, path in ordinary:
        dest = target / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        if path.suffix in STATIC_EXTENSIONS:
            dest.write_text(versioned_references(path.read_text(), prefix))
        else:
            shutil.copyfile(path, dest)
    return prefix


def merge_rule(rules, rule):
    previous = next((item for item in rules if item["source"] == rule["source"]), None)
    if previous is None:
        rules.append(rule)
    elif previous != rule:
        raise ValueError(f"Resolve existing Vercel rule for {rule['source']} before publishing")


def stage_mcp(release, config):
    package = SITE.parent / "mcp"
    api = release / "api"
    api.mkdir(exist_ok=True)
    subprocess.run(["npm", "ci", "--no-audit", "--no-fund"], cwd=package, check=True)
    subprocess.run(["npm", "test"], cwd=package, check=True)  # after npm ci, which installs the test client
    subprocess.run(["npm", "run", "bundle", "--", "--outfile=" + str((api / "mcp.js").resolve())],
                   cwd=package, check=True)
    rule = {"maxDuration": 60, "excludeFiles": "{model_data,public}/**"}
    functions = config.setdefault("functions", {})
    if functions.setdefault("api/mcp.js", rule) != rule:
        raise ValueError("Resolve the existing MCP function settings before publishing")


def check_sources():
    # Run with this interpreter from the repository root, not with -I: sync_site_metadata imports sync_navigation.
    for name in SYNC_CHECKS:
        args = [sys.executable, str(ROOT / "scripts" / name)] + (["--check"] if name.startswith("sync_") else [])
        if subprocess.run(args, cwd=ROOT).returncode:
            raise SystemExit(f"{name} failed. Fix it (for a sync script, run it without --check) before staging a release.")


def stage(release):
    check_sources()
    config_path = release / "vercel.json"
    config = json.loads(config_path.read_text())
    if config.get("outputDirectory") != "public":
        raise ValueError("Expected the existing static Vercel outputDirectory public")
    public = release / "public"
    if public.resolve().is_relative_to(SITE):
        raise ValueError("Stage outside the site source directory")
    # Keep stable URLs for external publications, source downloads and existing bookmarks.
    stage_mcp(release, config)
    shutil.copytree(SITE, public, dirs_exist_ok=True)
    prefix = version_assets(public)
    for page in SITE.glob("*.html"):
        (public / page.name).write_text(versioned_references(page.read_text(), prefix))
    for source in ("/_static/:path*", "/assets/reports/:path*"):
        merge_rule(config.setdefault("headers", []), {
            "source": source, "headers": [{"key": "Cache-Control", "value": CACHE}],
        })
    merge_rule(config.setdefault("redirects", []), {"source": "/index.html", "destination": "/", "permanent": True})
    config_path.write_text(json.dumps(config, indent=2) + "\n")
    print(f"Staged public assets at {prefix} with immutable caching.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--release", type=Path, required=True, help="linked hosting project with vercel.json")
    stage(parser.parse_args().release)
