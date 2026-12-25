"""Stage the Ocean website and its versioned public assets in the existing Vercel project."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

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
               "sync_wave_forecast.py", "test_wave_forecast.py", "test_ocean_sources.py", "check_site_links.py")
# The forecast stored with the site, shown when the newest one below cannot be read. It is always read from its fixed
# /assets/ address, so a new copy of it must not rename every other asset.
FIXED_DATA = {"wave-forecast.json"}
# The newest wave forecast, committed by a server four times a day (publish_wave_forecast.sh). It is served under this
# site's own address, so a visitor's browser never contacts GitHub. Vercel keeps a copy for five minutes, and for ten more
# while it gets a new one, so that many visitors do not run into GitHub's limits. It does so only if CDN-Cache-Control asks.
LIVE_ROUTE = {"source": "/live/wave-forecast.json",
              "destination": "https://raw.githubusercontent.com/sigaihealth/ocean-wave-forecast/main/wave-forecast.json"}
LIVE_HEADERS = {"source": LIVE_ROUTE["source"], "headers": [
    {"key": "x-vercel-enable-rewrite-caching", "value": "1"},
    {"key": "CDN-Cache-Control", "value": "max-age=300, stale-while-revalidate=600"},
]}
STATIC_EXTENSIONS = {".js", ".mjs", ".css", ".json"}
REPORT_NAME = re.compile(r"([a-f0-9]{16})\.(jpg|png|mp4)")
ASSET_ROUTE = re.compile(r"/_static/[a-f0-9]{24}/:path\*")


def versioned_references(source, prefix):
    return ASSET_START.sub(lambda match: match["quote"] + prefix, source)


def version_assets(public):
    assets = public / "assets"
    digest = hashlib.sha256(Path(__file__).read_bytes())
    text_assets = []
    for path in sorted(p for p in assets.rglob("*") if p.is_file()):
        name = path.relative_to(assets)
        if name.as_posix() in FIXED_DATA:
            continue
        raw = path.read_bytes()
        if name.parts[0] == "reports":
            match = REPORT_NAME.fullmatch(name.name)
            if not match or hashlib.sha256(raw).hexdigest()[:16] != match[1]:
                raise ValueError(f"Report asset does not match its content hash: {name}")
            continue
        if path.suffix in STATIC_EXTENSIONS:
            text_assets.append((name, path))
        digest.update(name.as_posix().encode() + b"\0" + hashlib.sha256(raw).digest())
    version = digest.hexdigest()[:24]
    prefix = f"/_static/{version}/"
    target = public / "_static" / version
    for name, path in text_assets:
        source = path.read_text()
        transformed = versioned_references(source, prefix)
        if transformed != source:
            dest = target / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(transformed)
    return prefix


def build_public(public, config):
    # Build in an empty directory. Never copy previous releases into a new deployment.
    if (SITE / "_static").exists():
        raise ValueError("site/_static is reserved for generated assets")
    shutil.copytree(SITE, public)
    prefix = version_assets(public)
    for page in public.glob("*.html"):
        page.write_text(versioned_references(page.read_text(), prefix))

    # Vercel serves the transformed files first. Other versioned requests share
    # the original bytes at /assets/. Never serve new bytes under an old hash.
    route = {"source": prefix + ":path*", "destination": "/assets/:path*"}
    other_rules = []
    for rule in config.get("rewrites", []):
        if (ASSET_ROUTE.fullmatch(rule["source"]) and rule.keys() == route.keys()
                and rule["destination"] == route["destination"]):
            continue
        if rule == LIVE_ROUTE:
            continue
        if rule["source"] in (route["source"], LIVE_ROUTE["source"]):
            raise ValueError("Resolve conflicting Vercel rewrite for " + rule["source"])
        other_rules.append(rule)
    config["rewrites"] = [route, LIVE_ROUTE, *other_rules]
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


def install_output(work, release):
    # A failed swap must not leave HTML, configuration and functions from different builds.
    (release / "api").mkdir(exist_ok=True)
    previous = work / "previous"
    (previous / "api").mkdir(parents=True)
    installed = []
    try:
        for name in ("public", "api/mcp.js", "vercel.json"):
            if (release / name).exists():
                (release / name).rename(previous / name)
            installed.append(name)
            (work / name).rename(release / name)
    except OSError:
        for name in reversed(installed):
            if (release / name).exists():
                (release / name).rename(work / name)
            if (previous / name).exists():
                (previous / name).rename(release / name)
        raise


def stage(release):
    check_sources()
    config_path = release / "vercel.json"
    config = json.loads(config_path.read_text())
    if config.get("outputDirectory") != "public":
        raise ValueError("Expected the existing static Vercel outputDirectory public")
    public = release / "public"
    if public.is_symlink() or public.resolve().is_relative_to(SITE) or SITE.is_relative_to(public.resolve()):
        raise ValueError("Stage outside the site source directory")
    for source in ("/_static/:path*", "/assets/reports/:path*"):
        merge_rule(config.setdefault("headers", []), {
            "source": source, "headers": [{"key": "Cache-Control", "value": CACHE}],
        })
    config["headers"] = [rule for rule in config["headers"] if rule["source"] != LIVE_HEADERS["source"]] + [LIVE_HEADERS]
    merge_rule(config.setdefault("redirects", []), {"source": "/index.html", "destination": "/", "permanent": True})
    # Keep the previous output usable until the asset checks and MCP tests pass.
    with TemporaryDirectory(dir=release.parent, prefix=".ocean-build-") as temp:
        work = Path(temp)
        prefix = build_public(work / "public", config)
        stage_mcp(work, config)
        (work / "vercel.json").write_text(json.dumps(config, indent=2) + "\n")
        subprocess.run([sys.executable, str(ROOT / "scripts/check_site_links.py"),
                        "--site", str(work / "public")], check=True)
        install_output(work, release)
    print(f"Staged public assets at {prefix} with immutable caching.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--release", type=Path, required=True, help="linked hosting project with vercel.json")
    stage(parser.parse_args().release)
