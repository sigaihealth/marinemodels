"""Sync search and sharing metadata from each published page's title and description."""
import argparse
from html import escape
from html.parser import HTMLParser
import json
import re
import sys
from xml.etree import ElementTree

from sync_navigation import PAGES, SITE, replace_section

ORIGIN = "https://ocean.sig.ai"
START = "<!-- ocean-sharing:start -->"
END = "<!-- ocean-sharing:end -->"
IMAGE = ORIGIN + "/assets/ocean-share.jpg"
IMAGE_ALT = "SIG.AI Ocean research workspaces with an illustrated ocean cross-section."
IMAGE_NS = "http://www.google.com/schemas/sitemap-image/1.1"
# Pages with their own share card, or published as articles: when they were published and when their content last
# changed, as ISO 8601 date-times with a timezone (Google flags plain dates).
PAGE_SHARING = {
    "forecasting-life": {
        "type": "article", "published": "2027-01-01T21:03:00Z", "modified": "2027-01-01T21:03:00Z",
        "image": (ORIGIN + "/assets/stories/forecasting-life-share.jpg", "1200", "630",
                  "Forecasting life in a changing ocean. Illustration of a right whale, plankton and salmon below a buoy."),
    },
    "ocean-stories": {
        "type": "article", "published": "2026-12-01T22:41:40Z", "modified": "2026-12-26T22:00:00Z",
        "image": (ORIGIN + "/assets/stories/ocean-stories-share.jpg", "1200", "630",
                  "A North Atlantic right whale mother and calf seen from the air, under the title Ocean stories."),
    },
}
ORGANIZATION = {"@type": "Organization", "@id": ORIGIN + "/#organization", "name": "SIG.AI", "url": ORIGIN + "/",
                "email": "ocean@sig.ai", "sameAs": ["https://github.com/sigaihealth"]}
IMG = re.compile(r"<img\b[^>]*>", re.IGNORECASE)


# Offline report builders supply their own titles. Give the hosted editions descriptive metadata.
REPORT_PAGES = {
    "pioneer_playback": (
        "Pioneer storm playback",
        "Move through Pioneer water samples during Winter Storm Gianna and compare plankton imagery with measurements from the mooring.",
    ),
    "visual-transect": (
        "Underwater transect review",
        "Inspect underwater video frames, animal detections and segmentation masks, and follow individual tracks through a camera sequence.",
    ),
    "v4277": (
        "Ventana V4277 detector comparison",
        "Compare two animal detectors with expert annotations from an ROV Ventana dive and inspect missed animals in the original frames.",
    ),
}


class Head(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.in_title = False
        self.title = ""
        self.descriptions = []
        self.feed(source.split("</head>", 1)[0])

    def handle_starttag(self, tag, attrs):
        fields = dict(attrs)
        if tag == "title":
            self.in_title = True
        if tag == "meta" and fields.get("name") == "description":
            self.descriptions.append(fields.get("content", ""))

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False

    def handle_data(self, value):
        if self.in_title:
            self.title += value


def canonical(slug):
    return ORIGIN + ("/" if slug == "index" else f"/{slug}.html")


def structured_data(slug):
    """Site identity on the home page; elsewhere, the page's place in the navigation as a breadcrumb trail."""
    if slug == "index":
        graph = [{"@type": "WebSite", "@id": ORIGIN + "/#website", "name": "SIG.AI Ocean", "url": ORIGIN + "/",
                  "inLanguage": "en", "publisher": {"@id": ORGANIZATION["@id"]}}, ORGANIZATION]
        data = {"@context": "https://schema.org", "@graph": graph}
    else:
        trail, page = [], slug
        while page:
            trail.insert(0, page)
            page = PAGES[page][1]
        if trail[0] != "index":
            trail.insert(0, "index")
        items = [{"@type": "ListItem", "position": i + 1, "name": PAGES[page][0], "item": canonical(page)}
                 for i, page in enumerate(trail)]
        data = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": items}
    return json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")


def page_images(source):
    """Content images for the image sitemap: site assets with alt text (decorative images have an empty alt)."""
    found = []
    for tag in IMG.findall(source):
        src = re.search(r'\bsrc="([^"]+)"', tag)
        alt = re.search(r'\balt="([^"]*)"', tag)
        if src and alt and alt.group(1).strip() and src.group(1).startswith("assets/"):
            loc = ORIGIN + "/" + src.group(1)
            if loc not in found:
                found.append(loc)
    return found[:1000]


def render_page(slug, source):
    if slug in REPORT_PAGES:
        title, description = REPORT_PAGES[slug]
        before, after = source.split("</head>", 1)
        before, matches = re.subn(r"<title>.*?</title>", f"<title>{title} · SIG.AI Ocean</title>",
                                  before, count=1, flags=re.DOTALL)
        if matches != 1:
            raise ValueError(f"{slug} has no HTML title")
        if not Head(before).descriptions:
            before += f'<meta name="description" content="{escape(description, quote=True)}">\n'
        source = before + "</head>" + after
    head = Head(source)
    if not head.title.endswith(" · SIG.AI Ocean") or len(head.descriptions) != 1 or not head.descriptions[0]:
        raise ValueError(f"{slug} needs a branded title and one meta description")
    url = canonical(slug)
    extra = PAGE_SHARING.get(slug, {})
    image, width, height, alt = extra.get("image", (IMAGE, "1200", "630", IMAGE_ALT))
    tags = ['<link rel="icon" href="/favicon.ico" type="image/x-icon">',
            f'<link rel="canonical" href="{url}">']
    properties = {"og:type": extra.get("type", "website"), "og:site_name": "SIG.AI Ocean", "og:title": head.title,
                  "og:description": head.descriptions[0], "og:url": url, "og:image": image,
                  "og:image:width": width, "og:image:height": height, "og:image:alt": alt}
    if extra.get("type") == "article":
        properties["article:published_time"] = extra["published"]
        properties["article:modified_time"] = extra["modified"]
    properties.update({"twitter:card": "summary_large_image", "twitter:title": head.title,
                       "twitter:description": head.descriptions[0], "twitter:image": image,
                       "twitter:image:alt": alt})
    for key, value in properties.items():
        attr = "property" if key.startswith(("og:", "article:")) else "name"
        tags.append(f'<meta {attr}="{key}" content="{escape(value, quote=True)}">')
    tags.append('<script type="application/ld+json">' + structured_data(slug) + "</script>")
    if START not in source:
        source = source.replace("</head>", f"{START}\n{END}\n</head>", 1)
    return replace_section(source, "ocean-sharing", "\n".join(tags))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    ElementTree.register_namespace("image", IMAGE_NS)
    sitemap = ElementTree.Element("urlset", xmlns="http://www.sitemaps.org/schemas/sitemap/0.9")
    outputs = {}
    for slug in sorted(PAGES.keys() - {"404"}, key=lambda s: (s != "index", s)):
        page = SITE / f"{slug}.html"
        outputs[page] = render_page(slug, page.read_text())
        entry = ElementTree.SubElement(sitemap, "url")
        ElementTree.SubElement(entry, "loc").text = canonical(slug)
        if "modified" in PAGE_SHARING.get(slug, {}):
            ElementTree.SubElement(entry, "lastmod").text = PAGE_SHARING[slug]["modified"]
        images = page_images(outputs[page])
        if "image" in PAGE_SHARING.get(slug, {}):
            images.insert(0, PAGE_SHARING[slug]["image"][0])
        for loc in images:
            ElementTree.SubElement(ElementTree.SubElement(entry, f"{{{IMAGE_NS}}}image"), f"{{{IMAGE_NS}}}loc").text = loc
    ElementTree.indent(sitemap)
    outputs[SITE / "sitemap.xml"] = ElementTree.tostring(sitemap, encoding="unicode") + "\n"
    changes = [path for path, expected in outputs.items() if not path.exists() or path.read_text() != expected]
    if args.check and changes:
        sys.exit("Metadata needs regeneration: " + ", ".join(path.name for path in changes))
    for path in changes:
        path.write_text(outputs[path])
    print(f"Search and sharing metadata in sync for {len(sitemap)} canonical pages.")


if __name__ == "__main__":
    main()
