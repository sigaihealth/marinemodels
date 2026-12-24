#!/usr/bin/env python3
"""Bring the newest three-day wave forecast into the site.

The forecast is issued on the project's server four times a day (marine-pipeline, wave_short.py live). Two steps:

  python3 scripts/sync_wave_forecast.py --pack <live folder> <wave-forecast.json> [--issue <issued parquet>]

runs where the forecast is made (it needs pandas) and cuts the newest issue down to one small public file: every third
hour of each buoy's forecast, what the buoy measured in the day before, and how the issued forecasts have done so far.

  python3 scripts/sync_wave_forecast.py <wave-forecast.json>

checks that file, copies it to site/assets/wave-forecast.json (a stable address, read by assets/wave-forecast.js) and
rewrites the blocks between the markers in site/wave-forecast.html, which is what a reader without JavaScript and a
search engine see. --check only compares the page with the stored file.

Visitors get newer forecasts without a release: publish_wave_forecast.sh runs --pack on the server after each issue and
commits the file to a public repository, which the page reads. The stored copy is what the page falls back on.
"""
import argparse
import datetime as dt
import html
import json
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "site" / "assets" / "wave-forecast.json"
PAGE = ROOT / "site" / "wave-forecast.html"
START, END = "<!-- wave-forecast:start -->", "<!-- wave-forecast:end -->"
PACIFIC = ZoneInfo("America/Los_Angeles")
STEP, HORIZON, FEET = 3, 72, 3.28084
# id: name, where, part of the page; in the order they are shown (north to south in each part)
BUOYS = {
    "46041": ("Cape Elizabeth", "off northern Washington", "shelf"),
    "cdip036": ("Grays Harbor", "off Westport, Washington", "shelf"),
    "cdip179": ("Astoria Canyon", "west of the Columbia River", "shelf"),
    "cdip162": ("Clatsop Spit", "near the Columbia River mouth", "shelf"),
    "46029": ("Columbia River Bar", "west of the Columbia River mouth", "shelf"),
    "46050": ("Stonewall Bank", "off Newport, Oregon", "shelf"),
    "cdip139": ("Umpqua Offshore", "off Reedsport, Oregon", "shelf"),
    "46015": ("Port Orford", "off southern Oregon", "shelf"),
    "46089": ("Tillamook", "beyond the shelf, northern Oregon", "ocean"),
    "46005": ("West Washington", "open ocean, far west of Washington", "ocean"),
    "46002": ("West Oregon", "open ocean, far west of Oregon", "ocean"),
    "46006": ("Southeast Papa", "open ocean, west of northern California", "ocean"),
    "cdip166": ("Ocean Station Papa", "Gulf of Alaska", "ocean"),
}
PARTS = {"shelf": "Along the coast", "ocean": "Open ocean"}
SERIES = ("hs", "hs_error", "te", "te_error", "noaa_hs", "noaa_te")
GROUPS = ((1, 6), (7, 24), (25, 48), (49, 72))


def stamp(text):
    return dt.datetime.strptime(text, "%Y-%m-%dT%H:%MZ").replace(tzinfo=dt.timezone.utc)


def pack(live, target, issue=None):
    """The newest issue in the live folder as one small file of plain numbers."""
    import numpy as np
    import pandas as pd

    path = issue or max((live / "issued").glob("*.parquet"))
    f = pd.read_parquet(path).sort_values(["buoy", "h"])
    start = f.start.iloc[0]
    iso = lambda t: t.strftime("%Y-%m-%dT%H:%MZ")
    number = lambda x, digits: None if pd.isna(x) else round(float(x), digits)
    graded = pd.read_parquet(live / "graded.parquet") if (live / "graded.parquet").exists() else None
    buoys = []
    for buoy, g in f.groupby("buoy"):
        g = g.set_index("h").reindex(range(0, HORIZON + 1, STEP))
        first = g.iloc[0]
        row = {"id": buoy, "latest": None}
        if pd.notna(first.hs_latest):
            row["latest"] = {"time": iso(first.latest_time), "hs": number(first.hs_latest, 1), "te": number(first.te_latest, 1)}
        row["measured"] = []
        if graded is not None:
            m = graded[(graded.buoy == buoy) & (graded.valid <= start) & (graded.valid >= start - pd.Timedelta("24h"))]
            m = m.dropna(subset=["hs_o"]).drop_duplicates("valid").sort_values("valid")
            row["measured"] = [[int((t - start) / pd.Timedelta("1h")), number(x, 1)] for t, x in zip(m.valid, m.hs_o) if (t - start) / pd.Timedelta("1h") % 2 == 0]
        for name, column, digits in (("hs", "hs", 1), ("hs_error", "hs_error", 2), ("te", "te", 1), ("te_error", "te_error", 2),
                                     ("noaa_hs", "hs_raw", 1), ("noaa_te", "te_raw", 1)):
            row[name] = [number(x, digits) for x in g[column]]
        row["beyond"] = [int(h) for h in g.index[g.beyond.fillna(False).astype(bool)]] if "beyond" in g else []
        buoys.append(row)
    record = None
    if graded is not None and len(graded):
        e = graded.dropna(subset=["hs", "hs_o", "hs_raw", "hs_error"])
        rms = lambda x: round(float(np.sqrt(np.mean(np.square(x)))), 2)
        rows = []
        for a, b in GROUPS:
            s = e[(e.h >= a) & (e.h <= b)]
            if len(s):
                rows.append({"from": a, "to": b, "values": len(s), "forecasts": int(s.issue.nunique()), "ours": rms(s.hs - s.hs_o),
                             "noaa": rms(s.hs_raw - s.hs_o), "stated": rms(s.hs_error)})
        record = {"forecasts": int(e.issue.nunique()), "from": iso(e.start.min()), "to": iso(e.valid.max()), "rows": rows}
    data = {"schema": 1, "cycle": iso(f.issue.iloc[0]), "start": iso(start), "made": iso(f.made.iloc[0]), "fit": f.fit.iloc[0],
            "error_by": f.error_by.iloc[0] if "error_by" in f else "all weather", "step_hours": STEP, "buoys": buoys, "record": record}
    check(data)
    target.write_text(dump(data))
    print(f"packed {path.name}: {len(buoys)} buoys, {target.stat().st_size:,} bytes")


def dump(data):
    """One line for each buoy, so that two issues can be compared by eye."""
    head = json.dumps({k: v for k, v in data.items() if k not in ("buoys", "record")}, separators=(",", ":"))
    rows = ",\n".join(json.dumps(b, separators=(",", ":")) for b in data["buoys"])
    return f'{head[:-1]},"record":{json.dumps(data["record"], separators=(",", ":"))},"buoys":[\n{rows}\n]}}\n'


def check(data):
    """Stop on anything a reader should not be shown."""
    def need(ok, why):
        if not ok:
            raise ValueError(f"wave forecast: {why}")
    need(data.get("schema") == 1, "unknown schema")
    cycle, start, made = (stamp(data[k]) for k in ("cycle", "start", "made"))
    need(start - cycle == dt.timedelta(hours=6), "the start is not six hours after NOAA's cycle")
    need(dt.timedelta(0) <= made - start < dt.timedelta(hours=24), "made before its start or more than a day after it")
    need(data["step_hours"] == STEP, "unexpected step")
    # before fit-20261224 the stated error took no account of the height: 11.2 ± 0.4 m where past storms missed by three times that
    need(data["error_by"] == "forecast height", "its stated errors do not grow with the forecast height")
    ids = [b["id"] for b in data["buoys"]]
    need(len(ids) == len(set(ids)) and set(ids) <= set(BUOYS) and len(ids) >= 8, f"unexpected buoys: {ids}")
    for b in data["buoys"]:
        for name in SERIES:
            low, high = (0, 25) if "hs" in name else (0, 30)
            need(len(b[name]) == HORIZON // STEP + 1, f"{b['id']} {name}: wrong length")
            need(all(isinstance(x, (int, float)) and low < x < high for x in b[name]), f"{b['id']} {name}: a value is missing or impossible")
        need(all(-24 <= h <= 0 and 0 < x < 25 for h, x in b["measured"]), f"{b['id']}: impossible measurement")
        if b["latest"]:
            need(dt.timedelta(0) <= made - stamp(b["latest"]["time"]) < dt.timedelta(hours=12), f"{b['id']}: latest reading is not recent")
            need(0 < b["latest"]["hs"] < 25, f"{b['id']}: impossible latest reading")
        need(set(b["beyond"]) <= set(range(0, HORIZON + 1, STEP)), f"{b['id']}: unknown lead in beyond")


def clock(t, day=True):
    """Thursday 10 a.m., in Pacific time (the same words as hourText in wave-forecast.js)."""
    t = t.astimezone(PACIFIC)
    hour = {0: "midnight", 12: "noon"}.get(t.hour) if t.minute == 0 else None
    hour = hour or f"{t.hour % 12 or 12}" + (f":{t.minute:02d}" if t.minute else "") + (" a.m." if t.hour < 12 else " p.m.")
    return f"{t:%A} {hour}" if day else hour


def height(x, error=None):
    metres = f"{x:.1f}" + (f"&nbsp;±&nbsp;{error:.1f}" if error is not None else "") + "&nbsp;m"
    return f"{metres} <span>({x * FEET:.0f}&nbsp;ft)</span>"


def block(data):
    """The forecast as a table that needs no script. assets/wave-forecast.js replaces it with one that starts now."""
    start = stamp(data["start"])
    local = start.astimezone(PACIFIC)
    # every buoy, also one that this forecast lacks: the script draws newer forecasts into the same page
    order = json.dumps([{"id": i, "name": name, "where": where, "part": of} for part in PARTS for i, (name, where, of) in BUOYS.items() if of == part])
    lines = [f'<div id="wf-now" data-start="{data["start"]}" data-buoys="{html.escape(order)}">',
             f'      <p class="wf-status" id="wf-status">Forecast from {clock(start, False)} Pacific time on {local:%A}, {local.day} {local:%B %Y} ({start:%H:%M} UTC), for three days.</p>',
             '      <div class="table-scroll">', '      <table>',
             "        <caption>Highest forecast wave height at each buoy</caption>",
             '        <thead><tr><th scope="col">Buoy</th><th scope="col">Last measured</th><th scope="col">First 24 hours</th><th scope="col">All 3 days</th><th scope="col">When it peaks</th></tr></thead>']
    by_id = {b["id"]: b for b in data["buoys"]}
    for part, title in PARTS.items():
        lines += ["        <tbody>", f'          <tr class="wf-part"><th scope="rowgroup" colspan="5">{title}</th></tr>']
        for buoy, (name, where, of) in BUOYS.items():
            if of != part or buoy not in by_id:
                continue
            b = by_id[buoy]
            day, all_ = (max(range(n // STEP + 1), key=lambda k: b["hs"][k]) for n in (24, HORIZON))
            mark = lambda k: '<sup>†</sup>' if k * STEP in b["beyond"] else ""
            latest = height(b["latest"]["hs"]) if b["latest"] else "none in time"
            lines.append(f'          <tr><th scope="row">{html.escape(name)} <span>{html.escape(where)}</span></th><td>{latest}</td>'
                         f'<td>{height(b["hs"][day], b["hs_error"][day])}{mark(day)}</td><td>{height(b["hs"][all_], b["hs_error"][all_])}{mark(all_)}</td>'
                         f'<td>{clock(start + dt.timedelta(hours=all_ * STEP))}</td></tr>')
        lines.append("        </tbody>")
    lines += ["      </table>", "      </div>"]
    hidden = "" if any(b["beyond"] for b in data["buoys"]) else " hidden"
    lines.append(f'      <p class="wf-note"{hidden}><sup>†</sup> Very high seas, with few past cases to judge by: the ± may be too small.</p>')
    lines.append("    </div>")
    r = data["record"]
    if r and r["rows"]:
        a, z = stamp(r["from"]).astimezone(PACIFIC), stamp(r["to"]).astimezone(PACIFIC)
        lines += ['    <div class="table-scroll after-text" id="wf-record">', "      <table>",
                  f'        <caption>Typical height error of the {r["forecasts"]} forecasts scored so far, {a.day} {a:%B} to {z.day} {z:%B %Y}</caption>',
                  '        <thead><tr><th scope="col">Hours ahead</th><th scope="col">Values scored</th><th scope="col">NOAA’s forecast</th><th scope="col">Ours</th><th scope="col">The ± we stated</th></tr></thead>', "        <tbody>"]
        lines += [f'          <tr><th scope="row">{x["from"]}–{x["to"]}</th><td>{x["values"]:,}</td><td>{x["noaa"]:.2f} m</td><td>{x["ours"]:.2f} m</td><td>{x["stated"]:.2f} m</td></tr>' for x in r["rows"]]
        lines += ["        </tbody>", "      </table>", "    </div>"]
        hidden = "" if stamp(r["to"]) - stamp(r["from"]) < dt.timedelta(days=30) else " hidden"
        lines.append(f'    <p id="wf-record-note"{hidden}>These first scores rest on a few days that share the same storms, so they will move a lot.</p>')
    return lines


def render(page, data):
    """The page with both generated blocks: the forecast table, and the record in its own section."""
    lines = block(data)
    cut = next((i for i, x in enumerate(lines) if 'id="wf-record"' in x), len(lines))
    for (first, last), part in (((START, END), lines[:cut]), (("<!-- wave-record:start -->", "<!-- wave-record:end -->"), lines[cut:])):
        if page.count(first) != 1 or page.count(last) != 1:
            raise ValueError(f"expected one pair of {first} markers in {PAGE.name}")
        before, rest = page.split(first)
        page = before + first + "\n    " + "\n".join(part).strip() + "\n    " + last + rest.split(last)[1]
    return page


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    cli.add_argument("paths", nargs="*", type=Path)
    cli.add_argument("--pack", action="store_true")
    cli.add_argument("--issue", type=Path)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args(argv)
    if args.pack:
        return pack(args.paths[0], args.paths[1], args.issue)
    source = DATA if args.check else args.paths[0]
    text = source.read_text()
    data = json.loads(text)
    check(data)
    page = render(PAGE.read_text(), data)
    if args.check:
        if page != PAGE.read_text():
            sys.exit(f"{PAGE.name} does not match {DATA.name}: run scripts/sync_wave_forecast.py {DATA.relative_to(ROOT)}")
        return print("Wave forecast page matches its data.")
    if DATA.exists() and source.resolve() != DATA.resolve() and stamp(json.loads(DATA.read_text())["start"]) > stamp(data["start"]):
        sys.exit("the site already has a newer forecast")
    DATA.write_text(text)
    PAGE.write_text(page)
    print(f"synced the forecast from {data['start']}")


if __name__ == "__main__":
    main()
