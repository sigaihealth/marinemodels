"""Tests for the site scripts: licence and sign-up grouping, JSON-LD, the link checker, release URLs and the
model catalog workbook.

Run with python3 scripts/test_ocean_sources.py. It needs no network: the link checker is tested against a
local HTTP server.
"""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory
import threading
import unittest
from unittest.mock import patch
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_ocean_sources as checker  # noqa: E402
import prepare_site_release as release  # noqa: E402
import sync_model_catalog as catalog  # noqa: E402
import sync_ocean_sources as sync  # noqa: E402

RESTRICTED = sync.RESTRICTED


class LicenceGroups(unittest.TestCase):
    # Strings taken from the atlas, including every kind the 2026-11-28 review found misgrouped.
    CASES = [
        ("CC-BY-4.0", "Open"), ("MIT", "Open"), ("CC0-1.0", "Open"), ("Public domain (US Government work)", "Open"),
        ("Mixed: Apache-2.0, WTFPL, CC0-1.0 by repo", "Open"), ("CRW products unrestricted with credit", "Open"),
        ("Copernicus Marine Service licence (STAC: proprietary; free with attribution)", "Open"),
        ("CC-BY-4.0 (Planktonzilla table lists CC-BY-NC-4.0, conflicting)", "Open"),
        ("unclear (GitHub API rate-limited)", "Unclear"), ("unclear (code MIT)", "Unclear"),
        ("unclear (HF mirror tags CC0)", "Unclear"), ("unclear (Copernicus C3S licence)", "Unclear"),
        ("unclear (InPort access level non-public; data.gov copy lists CC0)", "Unclear"),
        ("per dataset (e.g. CC-BY-4.0)", "Unclear"), ("unclear", "Unclear"), ("", "Unclear"),
        ("unclear (dataset untagged); models AGPL-3.0", "Unclear"),
        ("unclear (non-commercial terms)", RESTRICTED), ("per record (CC0, CC-BY, CC-BY-NC)", RESTRICTED),
        ("unclear (free for personal or academic, not commercial, use)", RESTRICTED),
        ("CC-BY-ND-4.0", RESTRICTED), ("CC BY ND 4.0", RESTRICTED), ("no derivatives allowed", RESTRICTED),
        ("CC-BY-NC-SA-4.0", RESTRICTED), ("restricted (software under NDA)", RESTRICTED),
        ("restricted (JAMSTEC distribution terms)", RESTRICTED), ("Under copyright", RESTRICTED),
        ("CC-BY-SA-4.0", "Share-alike"), ("GPL-3.0", "Share-alike"), ("LGPL-3.0 and GPL-3.0", "Share-alike"),
        ("LGPL-2.1", "Unclear"),
    ]

    def test_cases(self):
        for text, group in self.CASES:
            with self.subTest(text=text):
                self.assertEqual(sync.licence_group(text), group)

    def test_override_wins_and_is_validated(self):
        self.assertEqual(sync.licence_group("CC-BY-4.0", RESTRICTED), RESTRICTED)
        with self.assertRaises(ValueError):
            sync.licence_group("CC-BY-4.0", "Free")

    def test_every_atlas_string_is_grouped_as_stored(self):
        rows = json.loads(sync.DATA.read_text(encoding="utf-8"))
        for r in rows:
            with self.subTest(name=r["name"]):
                self.assertEqual(r["licence_group"], sync.licence_group(r.get("license"), r.get("licence_group_override")))
                self.assertEqual(r["sign_up"], sync.sign_up(r.get("registration"), r.get("access_method")))


class SignUp(unittest.TestCase):
    def test_cases(self):
        self.assertEqual(sync.sign_up("none"), "none")
        self.assertEqual(sync.sign_up("none (downloads: free account)"), "none")
        self.assertEqual(sync.sign_up("free account"), "account")
        self.assertEqual(sync.sign_up("application"), "restricted")
        self.assertEqual(sync.sign_up("unclear"), "unknown")
        self.assertEqual(sync.sign_up(""), "unknown")
        self.assertEqual(sync.sign_up("none", "on request"), "restricted")
        self.assertEqual(sync.sign_up("unclear", "web download (request form)"), "restricted")


def row(**fields):
    base = {"name": "Example", "kind": "dataset", "lane_name": "Waves", "lane_slug": "waves", "operator": "Example Lab",
            "country_or_region": "Global", "description": "A long enough description of an example wave dataset.",
            "license": "CC-BY-4.0", "licence_group": "Open", "sign_up": "none", "access_url": "https://example.org/data",
            "source_url": "https://example.org", "registration": "none", "access_method": "HTTP",
            "check": {"status": "ok", "code": 200, "date": "2026-11-28"}}
    return base | fields


def script_body(html):
    match = re.search(r'<script type="application/ld\+json">(.*?)</script>', html, re.S)
    return match[1]


class JsonLd(unittest.TestCase):
    def test_licence_urls(self):
        self.assertEqual(sync.licence_url("CC-BY-4.0"), "https://creativecommons.org/licenses/by/4.0/")
        self.assertEqual(sync.licence_url("CC-BY-NC-SA-4.0"), "https://creativecommons.org/licenses/by-nc-sa/4.0/")
        self.assertEqual(sync.licence_url("CC-BY-3.0-AU"), "https://creativecommons.org/licenses/by/3.0/au/")
        self.assertEqual(sync.licence_url("CC0-1.0"), "https://creativecommons.org/publicdomain/zero/1.0/")
        self.assertEqual(sync.licence_url("MIT"), "https://spdx.org/licenses/MIT.html")
        for text in ("unclear", "per dataset (e.g. CC-BY-4.0)", "CC-BY-4.0 (ERA5 terms)", "CC-BY", "Public domain (US Government)"):
            self.assertIsNone(sync.licence_url(text), text)

    def test_untrusted_text_cannot_leave_the_script_element(self):
        hostile = "A long description of a wave dataset that says see <!--<script></script> & </script><b>x</b>"
        html = sync.json_ld([row(name="A </script> name", description=hostile, operator="<!-- op"),
                             row(name="Unclear", license="unclear", licence_group="Unclear", sign_up="unknown"),
                             row(name="Gated", license="CC-BY-4.0", licence_group_override=RESTRICTED, sign_up="restricted")])
        self.assertTrue(html.endswith("</script>"))
        body = html[len('<script type="application/ld+json">'):-len("</script>")]
        self.assertNotIn("<", body)
        self.assertNotIn(">", body)
        items = json.loads(body)["dataset"]
        self.assertEqual(items[0]["description"], hostile)
        self.assertEqual(items[0]["license"], "https://creativecommons.org/licenses/by/4.0/")
        self.assertIs(items[0]["isAccessibleForFree"], True)
        self.assertNotIn("license", items[1])
        self.assertNotIn("isAccessibleForFree", items[1])
        self.assertNotIn("license", items[2])
        self.assertNotIn("isAccessibleForFree", items[2])

    def test_short_descriptions_are_extended_from_fields(self):
        items = json.loads(script_body(sync.json_ld([row(description="Gliders.", operator="Integrated Marine Observing System"),
                                                     row(description="Gliders.")])))["dataset"]
        self.assertEqual([i["description"] for i in items], ["Gliders. Dataset from Integrated Marine Observing System (Global)."])

    def test_published_page(self):
        page = sync.PAGE.read_text(encoding="utf-8")
        # The page also carries the site-wide breadcrumb block, so pick the catalogue by its type.
        bodies = re.findall(r'<script type="application/ld\+json">(.*?)</script>', page, re.S)
        for body in bodies:
            self.assertNotIn("<", body)
        catalogues = [data for data in map(json.loads, bodies) if data.get("@type") == "DataCatalog"]
        self.assertEqual(len(catalogues), 1)
        data = catalogues[0]
        self.assertEqual(data["distribution"]["contentUrl"], "https://ocean.sig.ai/assets/ocean-sources.json")
        for item in data["dataset"]:
            self.assertGreaterEqual(len(item["description"]), 50)
            if "license" in item:
                self.assertRegex(item["license"], r"^https://")


class Handler(BaseHTTPRequestHandler):
    hits = {}

    def log_message(self, *args):
        pass

    def answer(self, body=True):
        path = self.path
        Handler.hits[path] = Handler.hits.get(path, 0) + 1
        n = Handler.hits[path]
        code, headers = 200, {}
        if path == "/throttled-once" and n == 1:
            code, headers = 429, {"Retry-After": "0"}
        elif path == "/throttled":
            code, headers = 429, {"RateLimit": '"pages";r=0;t=0'}
        elif path in ("/", "/api/query"):
            code = 405
        elif path == "/challenge":
            code, headers = 403, {"cf-mitigated": "challenge", "Server": "cloudflare"}
        elif path == "/private":
            code = 403
        elif path == "/down":
            code = 503
        elif path == "/busy":
            code, headers = 503, {"Retry-After": "0"}
        elif path == "/api/records/1":
            code, headers = 404, {"Content-Type": "application/json"}
        elif path == "/no-head" and self.command == "HEAD":
            code = 405
        self.send_response(code)
        headers.setdefault("Content-Type", "text/html")
        for key, value in headers.items():
            self.send_header(key, value)
        self.end_headers()
        if body and self.command == "GET":
            self.wfile.write(b"<html>page</html>")

    def do_HEAD(self):
        self.answer(body=False)

    def do_GET(self):
        self.answer()


class LinkChecker(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.base = f"http://127.0.0.1:{cls.server.server_address[1]}"
        checker.DEFAULT_SPACING = 0

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def status(self, path):
        return checker.probe(self.base + path)

    def test_statuses(self):
        self.assertEqual(self.status("/ok")["status"], "ok")
        self.assertEqual(self.status("/throttled-once")["status"], "ok")  # retried after Retry-After
        self.assertEqual(self.status("/throttled"), {"status": "rate limited", "code": 429})
        self.assertEqual(self.status("/")["status"], "refused")  # a 405 web page is not an API
        self.assertEqual(self.status("/api/query")["status"], "api")
        self.assertEqual(self.status("/challenge")["status"], "blocked")
        self.assertEqual(self.status("/private")["status"], "needs login")
        self.assertEqual(self.status("/down")["status"], "error")
        # Still asked to come back later after every retry: throttling, so the last real answer is kept.
        self.assertEqual(self.status("/busy"), {"status": "rate limited", "code": 503})
        # A missing record at an API address is broken, not a healthy API endpoint.
        self.assertEqual(self.status("/api/records/1"), {"status": "broken", "code": 404})
        self.assertEqual(self.status("/no-head")["status"], "ok")  # HEAD refused, GET answered
        self.assertEqual(checker.probe("ftp://example.org/x"), {"status": "no link"})

    def test_rate_limit_keeps_the_last_real_answer(self):
        previous = {"status": "ok", "code": 200, "date": "2026-11-27"}
        kept = checker.recorded(previous, {"status": "rate limited", "code": 429}, "2026-11-28")
        self.assertEqual(kept, previous | {"rate_limited_on": "2026-11-28"})
        fresh = checker.recorded({"status": "ok", "url": "https://x/.zmetadata", "note": "probe"}, {"status": "ok", "code": 200}, "2026-11-28")
        self.assertEqual(fresh, {"status": "ok", "code": 200, "date": "2026-11-28", "url": "https://x/.zmetadata", "note": "probe"})

    def test_every_status_has_a_page_label(self):
        source = Path(checker.__file__).read_text(encoding="utf-8")
        for status in set(re.findall(r'"status": "([a-z ]+)"', source)):
            self.assertIn(status, sync.STATUS)


class ReleaseUrls(unittest.TestCase):
    def test_repeated_releases_replace_generated_assets_and_keep_stable_urls(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            site = root / "site"
            assets = site / "assets"
            assets.mkdir(parents=True)
            (site / "index.html").write_text('<script src="assets/app.js"></script>')
            (assets / "app.js").write_text('fetch("assets/model.wasm")')
            (assets / "model.wasm").write_bytes(b"first")
            other = {"source": "/docs", "destination": "/info.html"}
            config = {"rewrites": [other]}
            output = root / "release"
            (output / "public/_static/obsolete").mkdir(parents=True)
            (output / "private_models").mkdir()
            model = output / "private_models/model.bin"
            model.write_bytes(b"private")

            def build():
                with TemporaryDirectory(dir=root) as folder, patch.object(release, "SITE", site):
                    work = Path(folder)
                    prefix = release.build_public(work / "public", config)
                    (work / "api").mkdir()
                    (work / "api/mcp.js").write_text("test")
                    (work / "vercel.json").write_text(json.dumps(config))
                    release.install_output(work, output)
                    return prefix

            first = build()
            self.assertEqual(build(), first)
            (assets / "model.wasm").write_bytes(b"second")
            current = build()
            self.assertNotEqual(first, current)
            public = output / "public"
            version = public / current.strip("/")
            self.assertEqual(list((public / "_static").iterdir()), [version])
            self.assertEqual(list(public.rglob("*.wasm")), [public / "assets/model.wasm"])
            self.assertEqual((public / "assets/model.wasm").read_bytes(), b"second")
            self.assertEqual((version / "app.js").read_text(), f'fetch("{current}model.wasm")')
            self.assertEqual((public / "assets/app.js").read_text(), 'fetch("assets/model.wasm")')
            self.assertIn(current + "app.js", (public / "index.html").read_text())
            self.assertEqual(config["rewrites"], [
                {"source": current + ":path*", "destination": "/assets/:path*"}, release.LIVE_ROUTE, other,
            ])
            self.assertEqual(model.read_bytes(), b"private")

    def test_failed_install_restores_previous_release(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            output, work = root / "release", root / "work"
            for project in (output, work):
                (project / "public").mkdir(parents=True)
                (project / "api").mkdir()
                (project / "public/index.html").write_text(project.name)
                (project / "api/mcp.js").write_text(project.name)
            (output / "vercel.json").write_text("previous")
            # The final file is missing from the new build.
            with self.assertRaises(FileNotFoundError):
                release.install_output(work, output)
            self.assertEqual((output / "public/index.html").read_text(), "release")
            self.assertEqual((output / "api/mcp.js").read_text(), "release")
            self.assertEqual((output / "vercel.json").read_text(), "previous")

    def test_stable_and_versioned_references(self):
        prefix = "/_static/abc/"
        cases = {
            '<script src="assets/ocean-sources.js">': '<script src="/_static/abc/ocean-sources.js">',
            "fetch('assets/ifcb-runtime/labels.json')": "fetch('/_static/abc/ifcb-runtime/labels.json')",
            '<a href="assets/ocean-sources.json">': '<a href="assets/ocean-sources.json">',
            '<a href="assets/pioneer-ifcb-sensors.csv">': '<a href="assets/pioneer-ifcb-sensors.csv">',
            '<a href="assets/ocean-model-catalog.xlsx" download>': '<a href="assets/ocean-model-catalog.xlsx" download>',
            '"contentUrl":"https://ocean.sig.ai/assets/ocean-sources.json"': '"contentUrl":"https://ocean.sig.ai/assets/ocean-sources.json"',
            '<meta property="og:image" content="https://ocean.sig.ai/assets/ocean-share.jpg">': '<meta property="og:image" content="https://ocean.sig.ai/assets/ocean-share.jpg">',
            '<img src="assets/reports/abc.png">': '<img src="assets/reports/abc.png">',
        }
        for source, expected in cases.items():
            with self.subTest(source=source):
                self.assertEqual(release.versioned_references(source, prefix), expected)


class CatalogWorkbook(unittest.TestCase):
    def setUp(self):
        self.lanes = json.loads((catalog.SITE / "assets/model-catalog.json").read_text(encoding="utf-8"))["lanes"]
        with zipfile.ZipFile(catalog.WORKBOOK) as book:
            self.sheet = book.read(catalog.DESIGN_SHEET).decode("utf-8")

    def test_published_workbook_matches_the_catalog(self):
        # The download must not keep lane guidance that the page no longer gives.
        self.assertEqual(catalog.design_sheet(self.sheet, self.lanes), (self.sheet, []))

    def test_changed_lane_text_is_copied_and_escaped(self):
        lanes = [dict(lane) for lane in self.lanes]
        lanes[0]["workflow"] = "Score against persistence & climatology <first>. " * 20
        updated, missing = catalog.design_sheet(self.sheet, lanes)
        self.assertEqual(missing, [])
        self.assertIn("persistence &amp; climatology &lt;first&gt;.", updated)
        self.assertEqual(updated.count("&lt;first&gt;"), 20)
        row = re.search(r'<x:row r="6" ht="(\d+)"', updated)
        self.assertGreater(int(row[1]), 55)  # the row grows so the longer text is not cut off
        self.assertEqual(catalog.design_sheet(updated, lanes)[0], updated)  # idempotent


if __name__ == "__main__":
    unittest.main()
