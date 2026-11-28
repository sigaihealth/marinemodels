"""Render the public task lanes and model records from assets/model-catalog.json.

Also copies each lane's workflow, protocol and reference into the "Evaluation design" sheet of the downloadable
workbook (assets/ocean-model-catalog.xlsx), so the download says what the page says.
"""

import argparse
import json
import os
import re
import zipfile
from html import escape, unescape
from pathlib import Path

SITE = Path(__file__).resolve().parents[1] / "site"
START = "<!-- model-catalog:start -->"
END = "<!-- model-catalog:end -->"
WORKBOOK = SITE / "assets/ocean-model-catalog.xlsx"
DESIGN_SHEET = "xl/worksheets/sheet2.xml"  # the workbook's "Evaluation design" sheet
DESIGN_COLUMNS = {"Input workflow": "workflow", "Comparison protocol": "protocol", "Reference": "reference"}
# One inline-string cell: <x:c r="B6" s="9" t="str"><x:v>text</x:v></x:c>
CELL = re.compile(r'(<x:c r="([A-Z]+)(\d+)"[^>]*><x:v>)(.*?)(</x:v></x:c>)', re.S)
ROW = re.compile(r'<x:row r="(\d+)" ht="([\d.]+)"')
COLUMN = re.compile(r'<x:col min="(\d+)" max="(\d+)" width="([\d.]+)"')
FIELDS = (
    ("input", "Input"), ("output", "Output"), ("accessGroup", "Access type"),
    ("access", "Availability"), ("license", "License scope"), ("compute", "Compute"),
    ("benchmark", "Evaluation"), ("notes", "Notes"),
)


def link(label, href, class_name=None):
    style = f' class="{class_name}"' if class_name else ""
    return f'<a href="{escape(href)}"{style}>{escape(label)}</a>'


def model_card(model):
    links = []
    if model.get("actionUrl"):
        links.append(link(model["action"], model["actionUrl"]))
    links.append(link("Primary source", model["source"]))
    if model.get("artifact") and model["artifact"] != model["source"]:
        links.append(link("Repository or release", model["artifact"]))
    fields = [f'        <dt>{label}</dt><dd>{escape(model[key])}</dd>'
              for key, label in FIELDS if model.get(key)]
    return "\n".join([
        f'    <details class="model-card" data-access="{escape(model["accessGroup"])}">',
        f'      <summary><span><strong>{escape(model["name"])}</strong><small>{escape(model["task"])}</small></span></summary>',
        '      <dl>', *fields, '      </dl>',
        f'      <p class="catalog-links">{" ".join(links)}</p>',
        '    </details>',
    ])


def task_lane(lane, models, atlas):
    slug = escape(lane["slug"])
    actions = [link(entry["action"], entry["actionUrl"], "primary") for entry in (lane, *models)
               if entry.get("actionUrl")]
    lines = [
        f'<section class="catalog-lane" id="{slug}" aria-labelledby="{slug}-title">',
        f'  <h2 id="{slug}-title">{escape(lane["name"])}</h2>',
        f'  <p class="lane-description">{escape(lane["workflow"])}</p>',
    ]
    # Count entries merged in from another lane too, as the atlas lane section and its lane button do.
    atlas_slug = next((s["lane_slug"] for s in atlas if s.get("lane_name") == lane["name"]), None)
    sources = [s for s in atlas if atlas_slug and atlas_slug in (s["lane_slug"], *s.get("other_lane_slugs", []))]
    if sources:
        lines.append(f'  <p class="lane-atlas"><a href="ocean-sources.html#{escape(atlas_slug)}">'
                     f'Browse {len(sources)} datasets, models and services for this task in the source atlas</a></p>')
    if actions:
        lines.append(f'  <div class="lane-actions">{" ".join(actions)}</div>')
    lines.extend([
        '  <div class="comparison">',
        '    <h3>How to compare</h3>',
        f'    <p>{escape(lane["protocol"])}</p>',
    ])
    if lane.get("reference"):
        lines.append("    " + link(lane["reference_name"], lane["reference"]))
    noun = "record" if len(models) == 1 else "records"
    lines.extend([
        '  </div>', f'  <div class="list-tools"><span>{len(models)} {noun}</span></div>',
        '  <div class="model-list">', *(model_card(model) for model in models), '  </div>',
        '</section>',
    ])
    return "\n".join(lines)


def render(data, atlas):
    lanes = data["lanes"]
    lines = [
        '<aside aria-label="Task selection">',
        '  <p class="eyebrow" id="task-label">Task lanes</p>',
        '  <select id="lane-select" class="lane-select" aria-labelledby="task-label" hidden></select>',
        '  <nav id="lanes" aria-labelledby="task-label">',
        *("    " + link(lane["name"], "#" + lane["slug"]) for lane in lanes),
        '  </nav>', '</aside>', '<div id="lane-content">',
        *(task_lane(lane, [m for m in data["models"] if m["lane"] == lane["id"]], atlas) for lane in lanes),
        '</div>',
    ]
    return "\n".join(lines)


def design_sheet(sheet, lanes):
    """Return the Evaluation design sheet XML with its lane cells taken from the catalog, plus any lane names
    that have no row there. The workbook has no generator of its own, so only those cells are rewritten and
    every other byte of the file is kept."""
    cells = {(col, int(row)): unescape(text) for _, col, row, text, _ in CELL.findall(sheet)}
    header = next(row for (col, row), text in cells.items() if text == "Task lane")
    columns = {col: DESIGN_COLUMNS[text] for (col, row), text in cells.items() if row == header and text in DESIGN_COLUMNS}
    by_name = {lane["name"]: lane for lane in lanes}
    lane_rows = {row: by_name[text] for (col, row), text in cells.items() if col == "A" and row > header and text in by_name}

    def replace(match):
        start, col, row, text, end = match.groups()
        lane, key = lane_rows.get(int(row)), columns.get(col)
        if not lane or not key or not lane.get(key) or unescape(text) == lane[key]:
            return match[0]
        return f"{start}{escape(lane[key], quote=False)}{end}"

    updated = CELL.sub(replace, sheet)
    # The rows have fixed heights, so a longer text would be cut off on screen. Raise a lane row's height to
    # fit its wrapped text (about one 15 pt line per column width of characters); never lower it.
    widths = {chr(64 + n): float(width) for low, high, width in COLUMN.findall(sheet)
              for n in range(int(low), int(high) + 1) if n <= 26}

    def fit(match):
        row, height = int(match[1]), float(match[2])
        lane = lane_rows.get(row)
        if not lane:
            return match[0]
        lines = max(-(-len(lane.get(key) or "") // int(widths.get(col, 60))) for col, key in columns.items())
        needed = 15 * lines + 10
        return f'<x:row r="{row}" ht="{needed}"' if needed > height else match[0]

    missing = sorted(set(by_name) - {lane["name"] for lane in lane_rows.values()})
    return ROW.sub(fit, updated), missing


def sync_workbook(lanes, check):
    with zipfile.ZipFile(WORKBOOK) as book:
        entries = [(info, book.read(info)) for info in book.infolist()]
    sheet = next(data for info, data in entries if info.filename == DESIGN_SHEET).decode("utf-8")
    updated, missing = design_sheet(sheet, lanes)
    for name in missing:
        print(f"Warning: {WORKBOOK.name} has no Evaluation design row for the lane {name!r}; add one by hand.")
    if updated == sheet:
        return 0
    if check:
        print("The workbook's Evaluation design sheet is out of date. Run python3 scripts/sync_model_catalog.py.")
        return 1
    temporary = WORKBOOK.with_name(WORKBOOK.name + ".tmp")
    with zipfile.ZipFile(temporary, "w") as book:
        for info, data in entries:  # same order, names, dates and compression as before
            book.writestr(info, updated.encode("utf-8") if info.filename == DESIGN_SHEET else data)
    os.replace(temporary, WORKBOOK)
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    data = json.loads((SITE / "assets/model-catalog.json").read_text(encoding="utf-8"))
    atlas = json.loads((SITE / "assets/ocean-sources.json").read_text(encoding="utf-8"))
    page = SITE / "model-catalog.html"
    source = page.read_text(encoding="utf-8")
    if source.count(START) != 1 or source.count(END) != 1:
        raise ValueError(f"Expected one pair of catalog markers in {page}")
    before, section = source.split(START)
    _, after = section.split(END)
    result = f"{before}{START}\n{render(data, atlas)}\n{END}{after}"
    if result != source:
        if args.check:
            print("Catalog HTML is out of date. Run python3 scripts/sync_model_catalog.py.")
            return 1
        page.write_text(result, encoding="utf-8")
    return sync_workbook(data["lanes"], args.check)


if __name__ == "__main__":
    raise SystemExit(main())
