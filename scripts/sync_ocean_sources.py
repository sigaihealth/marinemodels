"""Normalize the source atlas data and render it into the page as static HTML and schema.org JSON-LD.

Crawlers and AI assistants that do not run JavaScript read the rendered list. The page script
filters the same markup in place. Run after editing site/assets/ocean-sources.json or re-checking
links with scripts/check_ocean_sources.py. The run also fails when another page or the MCP
description states an atlas size that differs from the data, so the numbers cannot drift.
"""
import argparse
from collections import Counter
from html import escape
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "site/assets/ocean-sources.json"
PAGE = ROOT / "site/ocean-sources.html"
SERVER = ROOT / "mcp/server.cjs"
URL = "https://ocean.sig.ai/ocean-sources.html"
OWN_MCP = "https://ocean.sig.ai/api/mcp"
# Labels say what the automated request saw, not more: a 403 can be a login wall or a bot filter.
STATUS = {
    "ok": ("Link answered", "ok"),
    "needs login": ("Account needed or access refused", "login"),
    "blocked": ("Automated check blocked", "login"),
    "rate limited": ("Rate limited, not checked", "warn"),
    "api": ("API endpoint", "api"),
    "refused": ("Refused automated request", "warn"),
    "broken": ("Not found", "bad"),
    "error": ("Server error", "warn"),
    "unreachable": ("No answer", "warn"),
    "no link": ("Not a web link", "warn"),
}
SIGN_UP = {"none": "No sign-up", "account": "Free account", "restricted": "Application or restricted", "unknown": "Unknown"}

# Licence groups, as corrected in the 2026-11-28 review; catalog-page/ocean-sources.html uses the same rules.
# A hand-set licence_group_override wins, for terms the text cannot express (OOI's user terms, a derivative of
# gated weights). Notes about a secondary source, such as a STAC label or a compilation that disagrees, are
# removed first, because the primary record governs. Text that starts "unclear" or "per dataset" stays Unclear
# unless it names a non-commercial condition. No-derivatives licences count as restricted, and word boundaries
# stop "rate-limited" from reading as MIT.
RESTRICTED = "Non-commercial or restricted"
LICENCE_GROUPS = ("Open", "Share-alike", RESTRICTED, "Unclear")
SECONDARY_NOTES = (r"\(stac:[^)]*\)", r"\([^)]*planktonzilla[^)]*conflicting[^)]*\)")
VARIES = r"(unclear|per[- ](dataset|record|collection|project|image|source|paper|repository|checklist|document|volume))\b"
NONCOMMERCIAL = r"-nc\b|-nc-|\bnc-|non-?commercial|not commercial|academic"
RESTRICTIONS = (NONCOMMERCIAL + r"|all rights|proprietary|permission|-nd\b|-nd-|\bby nd\b|no[- ]?deriv|\bnda\b"
                r"|under copyright|^restricted")
SHARE_ALIKE = r"-sa\b|-sa-|share-?alike|(?<!l)gpl"
OPEN = (r"cc0|public domain|\bcc-?by\b|\bcc by\b|\bmit\b|apache|\bbsd\b|eupl|copernicus|us government"
        r"|open government|unrestricted|no restrictions")

# JSON-LD carries a licence only when the text is exactly a licence identifier or a licence URL. Free text
# such as "unclear" or "CC-BY-4.0 (ERA5 terms)" is left out rather than published as the licence of record.
CC = re.compile(r"cc-(by(?:-nc)?(?:-nd|-sa)?)-(\d\.\d)(?:-([a-z]{2}))?")
SPDX = {"mit": "MIT", "apache-2.0": "Apache-2.0", "bsd-2-clause": "BSD-2-Clause", "bsd-3-clause": "BSD-3-Clause",
        "gpl-2.0": "GPL-2.0", "gpl-3.0": "GPL-3.0", "agpl-3.0": "AGPL-3.0", "lgpl-3.0": "LGPL-3.0",
        "mpl-2.0": "MPL-2.0", "eupl-1.2": "EUPL-1.2", "odbl-1.0": "ODbL-1.0", "cdla-permissive-2.0": "CDLA-Permissive-2.0"}
# Places outside the generated blocks that state the atlas size. sync checks them; it does not rewrite them,
# because mcp/server.json goes to the MCP Registry and its length limit was set by hand.
COUNT_CLAIM = re.compile(r"\b(\d{3,})(?=[- ](?:entry source atlas|marine datasets|datasets and models))")
COUNT_FILES = ("site/index.html", "site/llms.txt", "site/model-catalog.html", "site/ocean-sources.html",
               "mcp/server.json", "mcp/README.md")


def licence_group(text, override=None):
    if override:
        if override not in LICENCE_GROUPS:
            raise ValueError(f"unknown licence group {override!r}")
        return override
    t = str(text or "").lower().strip()
    for note in SECONDARY_NOTES:
        t = re.sub(note, "", t)
    if re.match(VARIES, t):
        return RESTRICTED if re.search(NONCOMMERCIAL, t) else "Unclear"
    if re.match(r"copernicus marine service licen[cs]e", t):
        return "Open"  # free for any purpose, commercial included, with the credit line and DOIs
    if re.search(RESTRICTIONS, t):
        return RESTRICTED
    if re.search(SHARE_ALIKE, t):
        return "Share-alike"
    if re.search(OPEN, t):
        return "Open"
    return "Unclear"


def sign_up(registration, access_method=""):
    t = str(registration or "").lower().strip()
    # "On request" means someone has to approve the request, whatever the registration field says.
    if re.search(r"on request|request form|by request|upon request", str(access_method or "").lower()):
        return "restricted"
    if not t or re.match(r"unclear|unknown", t):
        return "unknown"
    return "none" if t.startswith("none") else "restricted" if re.search(r"application|restricted", t) else "account"


def lane_name(lane):
    return re.sub(r"^New lane:\s*", "", str(lane or "Other"), flags=re.I)


def slug(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def own_server_description():
    # The atlas entry for this site's MCP server is generated from the tools the server registers, so a new tool
    # cannot leave the entry stale.
    tools = re.findall(r'^\s*tool\("([a-z_]+)"', SERVER.read_text(encoding="utf-8"), flags=re.M)
    return ("The workspace's own remote MCP server, with " + str(len(tools)) + " tools: " + ", ".join(tools)
            + ". The tools/list call returns the current schemas. The classify tools keep an image a caller sends, with"
            " the person's agreement.")


def normalize(rows):
    for r in rows:
        r["lane_name"] = lane_name(r.get("lane"))
        r["lane_slug"] = slug(r["lane_name"])
        others = [slug(lane_name(l)) for l in r.get("other_lanes") or []]
        if others:
            r["other_lane_slugs"] = [s for s in dict.fromkeys(others) if s != r["lane_slug"]]
        else:
            r.pop("other_lane_slugs", None)
        r["licence_group"] = licence_group(r.get("license"), r.get("licence_group_override"))
        r["sign_up"] = sign_up(r.get("registration"), r.get("access_method"))
        if r.get("access_url") == OWN_MCP:
            r["description"] = own_server_description()
    return rows


def web(url):
    # This site's own API endpoints are not pages, so they are listed as text rather than links.
    return url if re.match(r"https?://", str(url or "")) and not str(url).startswith("https://ocean.sig.ai/api/") else ""


def entry(r, index, names):
    check = r.get("check") or {}
    status = check.get("status") or "unchecked"
    label, cls = STATUS.get(status, ("Not checked", "warn"))
    url, source = web(r.get("access_url")), web(r.get("source_url"))
    name = f'<a href="{escape(url)}" rel="noopener">{escape(r["name"])}</a>' if url else escape(r["name"])
    detail = lambda key, value, attr="": f"<dt>{key}</dt><dd{attr}>{value}</dd>" if value else ""
    lanes = [r["lane_slug"], *r.get("other_lane_slugs", [])]
    # data-id lets the page count an entry once when it is listed under several lanes. data-s marks the fields
    # the page searches, which are the fields the MCP search_sources tool searches.
    data = (f'data-id="{index}" data-lanes="{escape(" ".join(lanes))}" data-kind="{escape(r["kind"])}" '
            f'data-licence="{escape(r["licence_group"])}" data-signup="{escape(r["sign_up"])}" '
            f'data-status="{escape(status)}" data-status-label="{escape(label)}"')
    checked = (label + (f" (HTTP {check['code']})" if check.get("code") else "")
               + (f", {check['date']}" if check.get("date") else "") + (f". {check['note']}" if check.get("note") else "")
               + (f". A re-check on {check['rate_limited_on']} was rate limited" if check.get("rate_limited_on") else ""))
    return "".join([
        f'<article class="source" {data}><div>',
        f"<h3>{name}</h3>",
        f'<p class="meta">{escape(" · ".join(x for x in (r.get("operator"), r.get("country_or_region")) if x))}</p>',
        f'<p class="desc">{escape(r.get("description") or "")}</p></div>',
        f'<div class="tags"><span class="tag">{escape(r["kind"])}</span><span class="tag">{escape(r["licence_group"])}</span>',
        f'<span class="tag {cls}">{escape(label)}</span></div>',
        "<details><summary>How to get it</summary><dl>",
        detail("Licence", escape(r.get("license") or "Unclear"), " data-s"),
        detail("Sign-up", escape(r.get("registration") or "Unknown")),
        detail("Access", escape(r.get("access_method") or ""), " data-s"),
        detail("Try it", f"<code>{escape(r['example_access'])}</code>" if r.get("example_access") else ""),
        detail("Link check", escape(checked)),
        detail("Also listed under", escape(", ".join(names.get(s, s) for s in lanes[1:]))),
        detail("Source", f'<a href="{escape(source)}" rel="noopener">{escape(source)}</a>' if source else ""),
        "</dl></details></article>",
    ])


def lane_members(rows):
    # A merged entry is listed under every lane it belongs to, so each lane section and its lane button count
    # the same entries. The totals elsewhere count each entry once.
    names = {r["lane_slug"]: r["lane_name"] for r in rows}
    groups = {}
    for index, r in enumerate(rows):
        for s in [r["lane_slug"], *r.get("other_lane_slugs", [])]:
            groups.setdefault(names.get(s, s), []).append((index, r))
    return names, groups


def render_list(rows):
    catalog = {l["name"]: l["slug"] for l in json.loads((ROOT / "site/assets/model-catalog.json").read_text(encoding="utf-8"))["lanes"]}
    names, groups = lane_members(rows)
    return "\n".join(
        f'<section class="sources-lane" id="{escape(slug(name))}"><h2>{escape(name)} <span>{len(items)}</span></h2>'
        + (f'<p class="lane-tested"><a href="model-catalog.html#{escape(catalog[name])}">Tested models for this task in the model workspace</a></p>' if name in catalog else "")
        + "".join(entry(r, index, names) for index, r in items) + "</section>"
        for name, items in sorted(groups.items()))


def render_stats(rows):
    kinds = Counter(r["kind"] for r in rows)
    cells = [(len(rows), "Sources"), *[(n, k + "s") for k, n in kinds.most_common()],
             (sum((r.get("check") or {}).get("status") == "ok" for r in rows), "Links answered"),
             (sum(r["licence_group"] == "Open" for r in rows), "Open licence"),
             (sum(r["sign_up"] == "none" for r in rows), "No sign-up")]
    return "".join(f"<div><b>{n:,}</b><span>{escape(label)}</span></div>" for n, label in cells)


def licence_url(text):
    t = str(text or "").strip()
    if re.fullmatch(r"https?://\S+", t):
        return t
    cc = CC.fullmatch(t.lower())
    if cc:
        return f"https://creativecommons.org/licenses/{cc[1]}/{cc[2]}/" + (f"{cc[3]}/" if cc[3] else "")
    if t.lower() in ("cc0-1.0", "cc0"):
        return "https://creativecommons.org/publicdomain/zero/1.0/"
    if t.lower() in SPDX:
        return f"https://spdx.org/licenses/{SPDX[t.lower()]}.html"
    return None


def dataset_description(r):
    # Google asks for at least 50 characters. Short entries are extended with their own fields, never filler.
    text = (r.get("description") or "").strip()
    if len(text) < 50:
        place = f" ({r['country_or_region']})" if r.get("country_or_region") else ""
        text = (text + " " if text else "") + f"{r['kind'].capitalize()} from {r.get('operator') or 'an unnamed operator'}{place}."
    return text if len(text) >= 50 else None


def json_ld(rows):
    date = next(((r.get("check") or {}).get("date") for r in rows if (r.get("check") or {}).get("date")), None)
    datasets = []
    for r in rows:
        description = dataset_description(r)
        if r["kind"] not in ("dataset", "benchmark") or not description:
            continue
        item = {"@type": "Dataset", "name": r["name"], "description": description}
        if web(r.get("access_url")):
            item["url"] = r["access_url"]
        if web(r.get("source_url")) and r.get("source_url") != r.get("access_url"):
            item["sameAs"] = r["source_url"]
        licence = None if r.get("licence_group_override") else licence_url(r.get("license"))
        if licence:
            item["license"] = licence
        if r.get("operator"):
            item["creator"] = {"@type": "Organization", "name": r["operator"]}
        if r["sign_up"] in ("none", "account"):
            item["isAccessibleForFree"] = True  # free of charge; left out where access terms are unknown or gated
        datasets.append(item)
    data = {"@context": "https://schema.org", "@type": "DataCatalog", "@id": URL, "url": URL,
            "name": "SIG.AI Ocean source atlas",
            "description": f"{len(rows)} marine datasets, AI models, benchmarks and data services with licences, sign-up requirements and dated link checks.",
            "publisher": {"@type": "Organization", "name": "SIG.AI", "url": "https://sig.ai"},
            "distribution": {"@type": "DataDownload", "encodingFormat": "application/json",
                             "contentUrl": "https://ocean.sig.ai/assets/ocean-sources.json"},
            **({"dateModified": date} if date else {}), "dataset": datasets}
    # Escape every <, > and & so no data string can open a comment or a script tag inside the element. They only
    # occur inside JSON strings, where the \u escapes decode to the same characters.
    text = (json.dumps(data, ensure_ascii=False, separators=(",", ":"))
            .replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026"))
    return f'<script type="application/ld+json">{text}</script>'


def replace(source, marker, content):
    start, end = f"<!-- {marker}:start -->", f"<!-- {marker}:end -->"
    if source.count(start) != 1 or source.count(end) != 1:
        raise ValueError(f"Expected one {marker} block in {PAGE.name}")
    head, rest = source.split(start)
    return head + start + "\n" + content + "\n" + end + rest.split(end, 1)[1]


def stale_counts(total):
    problems = []
    for name in COUNT_FILES:
        text = (ROOT / name).read_text(encoding="utf-8")
        if name == "site/ocean-sources.html":
            text = text.split("</head>", 1)[0]  # the rendered list holds third-party descriptions
        for n in sorted(set(COUNT_CLAIM.findall(text)) - {str(total)}):
            problems.append(f"{name} says {n}")
    return problems


def main():
    cli = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    cli.add_argument("--check", action="store_true", help="fail if the data or page would change")
    args = cli.parse_args()
    raw = DATA.read_text(encoding="utf-8")
    rows = normalize(json.loads(raw))
    data = json.dumps(rows, ensure_ascii=False, separators=(",", ":"))
    page = PAGE.read_text(encoding="utf-8")
    rendered = replace(replace(replace(page, "ocean-sources-stats", render_stats(rows)),
                               "ocean-sources-list", render_list(rows)), "ocean-sources-jsonld", json_ld(rows))
    if args.check:
        stale = [name for name, old, new in ((DATA.name, raw, data), (PAGE.name, page, rendered)) if old != new]
        if stale:
            print("Out of date: " + ", ".join(stale) + ". Run python3 scripts/sync_ocean_sources.py.")
            return 1
    else:
        DATA.write_text(data, encoding="utf-8")
        PAGE.write_text(rendered, encoding="utf-8")
    counts = stale_counts(len(rows))
    if counts:
        print(f"The atlas has {len(rows)} entries, but " + "; ".join(counts) + ". Update those sentences by hand.")
        return 1
    print(f"Source atlas in sync: {len(rows)} sources rendered into {PAGE.name} ({len(rendered.encode()) // 1024} KB).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
