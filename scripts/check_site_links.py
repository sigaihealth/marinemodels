#!/usr/bin/env python3
"""Check static links, structured data, catalog actions and two-way navigation from the Ocean home page."""

import argparse
import json
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit

from prepare_site_release import LIVE_ROUTE

ORIGIN = "https://ocean.sig.ai/"
HOME = "index.html"
# prepare_site_release.py versions relative asset paths, so a relative URL in JSON-LD would point at a
# /_static/ folder that the next release removes. Structured data must use absolute https://ocean.sig.ai/ URLs.
RELATIVE = re.compile(r"^(?:\.{0,2}/|assets/|_static/)")


class Page(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.anchors = set()
        self.references = []
        self.structured = []
        self._json = None
        self.feed(source)
        self.close()

    def handle_data(self, data):
        if self._json is not None:
            self._json.append(data)

    def handle_endtag(self, tag):
        if tag == "script" and self._json is not None:
            self.structured.append("".join(self._json))
            self._json = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "script" and attrs.get("type") == "application/ld+json":
            self._json = []
        if attrs.get("id"):
            self.anchors.add(attrs["id"])
        if tag == "a" and attrs.get("name"):
            self.anchors.add(attrs["name"])
        if tag in {"a", "area", "link"}:
            key = "href"
        elif tag in {"script", "img", "iframe", "video", "audio", "source"}:
            key = "src"
        else:
            return
        if attrs.get(key):
            self.references.append((attrs[key], tag in {"a", "area"}))


def strings(value, key=""):
    """Yield (key, text) for every string in a JSON-LD value."""
    if isinstance(value, dict):
        for name, item in value.items():
            yield from strings(item, name)
    elif isinstance(value, list):
        for item in value:
            yield from strings(item, key)
    elif isinstance(value, str):
        yield key, value


def reachable(graph):
    visited = set()
    pending = [HOME]
    while pending:
        name = pending.pop()
        if name not in visited:
            visited.add(name)
            pending.extend(graph[name] - visited)
    return visited


def audit(root):
    root = root.resolve()
    # In a staged Vercel release, unchanged versioned assets share their
    # stable files. Resolve only the exact generated rewrite after real files.
    config = root.parent / "vercel.json"
    prefixes, live = [], {LIVE_ROUTE["source"].lstrip("/")}
    if root.name == "public" and config.is_file():
        rewrites = json.loads(config.read_text()).get("rewrites", [])
        if LIVE_ROUTE not in rewrites:
            live.clear()
        for rule in rewrites:
            if (re.fullmatch(r"/_static/[0-9a-f]{24}/:path\*", rule["source"])
                    and rule.get("destination") == "/assets/:path*"):
                prefixes.append(rule["source"][1:-len(":path*")])
    pages = {
        path.relative_to(root).as_posix(): Page(path.read_text(encoding="utf-8"))
        for path in sorted(root.rglob("*.html"))
    }
    if HOME not in pages:
        raise ValueError(f"Missing {root / HOME}")
    catalog = json.loads((root / "assets/model-catalog.json").read_text(encoding="utf-8"))
    catalog_page = pages["model-catalog.html"]
    # Lane anchors must exist in the served HTML for links and no-script access.
    for entry in [*catalog["lanes"], *catalog["models"]]:
        for key in ("actionUrl", "reference", "source", "artifact"):
            if entry.get(key):
                catalog_page.references.append((entry[key], True))

    graph = {name: set() for name in pages}
    inbound = {name: set() for name in pages}
    errors = set()
    # Structured data: every block parses, URLs are absolute, and its own-site URLs (other than @id names)
    # are checked like links, so a missing image or anchor fails here.
    for source, page in pages.items():
        for block in page.structured:
            try:
                data = json.loads(block)
            except ValueError as error:
                errors.add(f"{source}: JSON-LD does not parse ({error})")
                continue
            for key, text in strings(data):
                if RELATIVE.match(text):
                    errors.add(f"{source}: JSON-LD {key} {text} is relative; write it as an absolute {ORIGIN} URL")
                elif key not in {"@id", "@context"} and text.startswith(ORIGIN):
                    page.references.append((text, False))
    local_references = 0
    for source, page in pages.items():
        for href, navigable in page.references:
            url = urlsplit(urljoin(urljoin(ORIGIN, source), href))
            if url.scheme not in {"http", "https"} or url.hostname != "ocean.sig.ai":
                continue
            local_references += 1
            name = unquote(url.path).lstrip("/")
            if name in live:
                continue
            if not name or name.endswith("/"):
                name += HOME
            path = (root / name).resolve()
            if not path.is_file():
                for prefix in prefixes:
                    if name.startswith(prefix):
                        path = (root / "assets" / name.removeprefix(prefix)).resolve()
                        break
            if not path.is_relative_to(root) or not path.is_file():
                errors.add(f"{source} -> {href}: missing file in site/")
                continue
            name = path.relative_to(root).as_posix()
            if name in pages:
                if navigable:
                    graph[source].add(name)
                    inbound[name].add(source)
                if url.fragment and unquote(url.fragment) not in pages[name].anchors:
                    errors.add(f"{source} -> {href}: unknown fragment")
    for name in pages.keys() - reachable(graph) - {"404.html"}:
        errors.add(f"{name}: unreachable from {HOME}")
    for name in pages.keys() - reachable(inbound):
        errors.add(f"{name}: no route back to {HOME}")
    return len(pages), local_references, errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", type=Path, default=Path(__file__).resolve().parents[1] / "site")
    args = parser.parse_args()
    count, references, errors = audit(args.site)
    if errors:
        for error in sorted(errors):
            print(error)
        return 1
    print(f"Checked {count} pages and {references} internal references. All content pages connect to and from home.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
