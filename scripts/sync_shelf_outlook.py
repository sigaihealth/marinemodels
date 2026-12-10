#!/usr/bin/env python3
"""Bring the latest shelf outlook into the site and the MCP server.

The hub issues it each week (marine-pipeline wm_outlook_weekly.sh -> cube/outlook_latest/latest.json and latest.png).
Copy those two files here, then:

  python3 scripts/sync_shelf_outlook.py <folder with latest.json [, latest.png, scores.json]>

writes world-model/shelf-emulator/latest_outlook.json (read by mcp/server.cjs, get_shelf_outlook), rewrites the block
between the shelf-latest-outlook markers in site/world-model.html, and copies the maps (shown under the table) to
site/assets/shelf-outlook-latest.png (made smaller when Pillow is installed). scores.json (wm_outlook.py obs-score: how
past outlooks did against OISST at the surface and eMOLT's hauls at the bottom) goes to world-model/shelf-emulator/outlook_scores.json and the "How past outlooks
did" part of the same block. It then reruns sync_site_metadata.py (the sitemap lists the page's images). Run it with --check to only validate.
Publishing still goes through prepare_site_release.py and a deploy.
"""
import argparse
import datetime as dt
import html
import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT_JSON = ROOT / "world-model" / "shelf-emulator" / "latest_outlook.json"
PAGE = ROOT / "site" / "world-model.html"
PNG = ROOT / "site" / "assets" / "shelf-outlook-latest.png"
SCORES_JSON = ROOT / "world-model" / "shelf-emulator" / "outlook_scores.json"
SCORE_KEYS = ["scored_utc", "oisst_through", "next_check", "issues_scored", "units", "region", "method", "by_lead", "rows"]
BOTTOM_KEYS = ["emolt_through", "window_days", "issues_scored", "method", "by_lead", "by_issue_lead"]  # optional block
START, END = "<!-- shelf-latest-outlook:start", "<!-- shelf-latest-outlook:end -->"
KEYS = ["issue", "issue_day", "start", "weather_held_from", "weather_age_days", "surface_shift_to_oisst_c",
        "noaa_bottom_measurements_used", "region", "anomaly_reference", "units", "box_mean_anomalies", "note"]


def check(o):
    missing = [k for k in KEYS if k not in o]
    if missing:
        sys.exit(f"latest.json lacks {missing}")
    rows = o["box_mean_anomalies"]
    if [r["lead"] for r in rows] != [7, 14, 30, 45, 60, 90]:
        sys.exit(f"unexpected leads {[r['lead'] for r in rows]}")
    day = dt.date.fromisoformat(o["issue_day"])
    for r in rows:
        if dt.date.fromisoformat(r["day"]) != day + dt.timedelta(days=r["lead"]):
            sys.exit(f"lead {r['lead']}: day {r['day']} does not match the issue day")
        for k in ("surface_anom", "bottom_anom"):
            if not (isinstance(r[k], (int, float)) and abs(r[k]) < 10):
                sys.exit(f"lead {r['lead']}: {k} = {r[k]!r} is not a plausible anomaly")
    if o["region"] != {"latitude": [34, 44], "longitude": [-76, -64]}:
        sys.exit(f"unexpected region {o['region']}")


def check_scores(sc):
    missing = [k for k in SCORE_KEYS if k not in sc]
    if missing:
        sys.exit(f"scores.json lacks {missing}")
    if sc["region"] != {"latitude": [34, 44], "longitude": [-76, -64]}:
        sys.exit(f"scores.json: unexpected region {sc['region']}")
    for r in sc["by_lead"]:
        for k in ("forecast_box_error", "persistence_box_error", "forecast_rmse", "persistence_rmse", "climatology_rmse"):
            if not (isinstance(r[k], (int, float)) and 0 <= r[k] < 10):
                sys.exit(f"scores.json lead {r.get('lead')}: {k} = {r[k]!r} is not a plausible error")
    b = sc.get("bottom_against_emolt")
    if b is not None:
        missing = [k for k in BOTTOM_KEYS if k not in b]
        if missing:
            sys.exit(f"scores.json bottom_against_emolt lacks {missing}")
        for r in b["by_lead"]:
            if not (isinstance(r.get("n"), int) and r["n"] > 0):
                sys.exit(f"scores.json bottom lead {r.get('lead')}: n = {r.get('n')!r}")
            for k in ("forecast_mae", "persistence_mae", "climatology_mae"):
                if r[k] is not None and not (isinstance(r[k], (int, float)) and 0 <= r[k] < 10):
                    sys.exit(f"scores.json bottom lead {r.get('lead')}: {k} = {r[k]!r} is not a plausible error")


def count(n):
    return ["No", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine"][n] if n < 10 else str(n)


def mae(x):
    return "–" if x is None else f"{x:.2f}"


def bottom_record(b):
    """The bottom part of "How past outlooks did": errors by lead at eMOLT's hauls."""
    intro = ("At the bottom, each outlook is checked against the fishermen’s eMOLT sensors on lobster traps and trawls: "
             f"every haul after the issue day within {b['window_days']} days of a lead’s day, one value per model cell "
             "and day. The gear fishes mostly near the coast in under 100 m, so these checks cover only part of the box.")
    if not b["by_lead"]:
        return f"    <p>{intro} No haul has reached a check day yet; eMOLT’s data run through {long_date(b['emolt_through'])}.</p>\n"
    total = sum(r["n"] for r in b["by_lead"])
    few = (" With this few measurements the numbers will move a lot from week to week." if total < 100 else "")
    rows = "".join(f"<tr><th scope=\"row\">{r['lead']} days</th><td>{r['n']}</td><td>{r['issues']}</td>"
                   f"<td>{mae(r['forecast_mae'])}</td><td>{mae(r['persistence_mae'])}</td>"
                   f"<td>{mae(r['climatology_mae'])}</td></tr>" for r in b["by_lead"])
    return (f"    <p>{intro} Persistence keeps the outlook’s corrected start anomaly, and climatology forecasts no "
            f"anomaly. {count(b['issues_scored'])} outlook{'s' if b['issues_scored'] != 1 else ''} checked so far, with eMOLT’s "
            f"data through {long_date(b['emolt_through'])}.{few}</p>\n"
            f"    <table><caption>Bottom temperature error at eMOLT’s hauls (°C, mean absolute)</caption><thead><tr>"
            f"<th scope=\"col\">Lead</th><th scope=\"col\">Measurements</th><th scope=\"col\">Outlooks checked</th>"
            f"<th scope=\"col\">Outlook</th><th scope=\"col\">Persistence</th><th scope=\"col\">Climatology</th>"
            f"</tr></thead><tbody>{rows}</tbody></table>\n")


def record(sc):
    """The "How past outlooks did" part: errors by lead against OISST (or when the first check is due), then against
    eMOLT at the bottom when scores.json has that block."""
    head = '    <h4 id="shelf-outlook-record">How past outlooks did</h4>\n'
    b = sc.get("bottom_against_emolt") if sc else None
    tail = bottom_record(b) if b else ""
    intro = ("At the surface, each weekly outlook is checked against NOAA’s satellite analysis (OISST) once its days "
             "arrive." if b else "Each weekly outlook is checked against NOAA’s satellite analysis (OISST) once its "
             "days arrive, at the surface only for now.")
    if not sc or not sc["by_lead"]:
        nxt = sc and sc.get("next_check")
        when = (f" None has reached a check day yet. The first check is the {nxt['lead']}-day lead of the outlook issued "
                f"{long_date(nxt['issue'][:10])}, for {long_date(nxt['day'])}; NOAA’s analysis runs through "
                f"{long_date(sc['oisst_through'])}." if nxt else " None has reached a check day yet.")
        return head + f"    <p>{intro}{when}</p>\n" + tail
    rows = "".join(f"<tr><th scope=\"row\">{r['lead']} days</th><td>{r['issues']}</td>"
                   f"<td>{r['forecast_box_error']:.2f}</td><td>{r['persistence_box_error']:.2f}</td>"
                   f"<td>{r['forecast_rmse']:.2f}</td><td>{r['persistence_rmse']:.2f}</td>"
                   f"<td>{r['climatology_rmse']:.2f}</td></tr>" for r in sc["by_lead"])
    return (head + f"    <p>{intro} Two simple forecasts set the bar: persistence keeps the anomaly of the issue day, "
            f"and climatology forecasts no anomaly. Lower is better. {sc['issues_scored']} outlook"
            f"{'s' if sc['issues_scored'] != 1 else ''} checked so far, with NOAA’s analysis through "
            f"{long_date(sc['oisst_through'])}.</p>\n"
            f"    <table><caption>Surface temperature error (°C): of the box mean, and across the box’s cells (RMSE)"
            f"</caption><thead><tr><th scope=\"col\">Lead</th><th scope=\"col\">Outlooks checked</th>"
            f"<th scope=\"col\">Outlook, box mean</th><th scope=\"col\">Persistence, box mean</th>"
            f"<th scope=\"col\">Outlook, across the box</th><th scope=\"col\">Persistence, across the box</th>"
            f"<th scope=\"col\">Climatology, across the box</th></tr></thead><tbody>{rows}</tbody></table>\n" + tail)


def signed(x):
    return ("+" if x >= 0 else "−") + f"{abs(x):.2f}"


def long_date(d):
    d = dt.date.fromisoformat(d)
    return f"{d.day} {d:%B %Y}"


def block(o, maps, sc=None):
    glo12 = o["issue"].endswith("-glo12")
    start = ("Copernicus Marine’s GLO12 analysis (with its mean difference from GLORYS removed)" if glo12
             else "the GLORYS reanalysis")
    weather = (f"The weather is held from {long_date(o['weather_held_from'])}, the last day of ERA5 in our data"
               + (f", {o['weather_age_days']} days before the issue day." if o["weather_age_days"] > 1 else "."))
    rows = "".join(f"<tr><th scope=\"row\">{r['lead']} days</th><td>{html.escape(r['day'])}</td>"
                   f"<td>{signed(r['surface_anom'])}</td><td>{signed(r['bottom_anom'])}</td></tr>"
                   for r in o["box_mean_anomalies"])
    issued = long_date(o["issue_day"])
    links = (f'<figure style="margin:1.2rem 0"><a href="assets/shelf-outlook-latest.png"><img src="assets/shelf-outlook-latest.png" '
             f'width="1920" height="640" loading="lazy" style="display:block;width:100%;height:auto" alt="Maps of the shelf '
             f'outlook issued {issued}: surface temperature anomaly in the top row and bottom temperature anomaly in the '
             f'bottom row, at 7, 14, 30, 45, 60 and 90 days. Red is warmer and blue cooler than the 2006–2020 climatology."></a>'
             f'<figcaption style="margin-top:.4rem;font-size:.86rem;line-height:1.45">Surface (top) and bottom (bottom) '
             f'temperature anomaly at each lead, from −3 to +3 °C. Red is warmer than the 2006–2020 climatology and blue '
             f'cooler; land is white. Select the maps to enlarge them.</figcaption></figure>\n') if maps else ""
    return (f"{START} (written by scripts/sync_shelf_outlook.py) -->\n"
            f"    <h4 id=\"shelf-latest-outlook\">Latest outlook, issued {long_date(o['issue_day'])}</h4>\n"
            f"    <p>The latest outlook uses that recipe. It starts from {start} and moves the surface to NOAA’s "
            f"satellite analysis (OISST). {weather} Anomalies are means over the shelf box, against the 2006–2020 "
            f"day-of-year climatology. A research outlook, not an operational forecast.</p>\n"
            f"    <table><caption>Mean temperature anomaly over the shelf box (°C) · issued {html.escape(o['issue_day'])}"
            f"</caption><thead><tr><th scope=\"col\">Lead</th><th scope=\"col\">Day</th><th scope=\"col\">Surface</th>"
            f"<th scope=\"col\">Bottom</th></tr></thead><tbody>{rows}</tbody></table>\n"
            + (f"    {links}" if links else "") + f"{record(sc)}    {END}")


def main():
    cli = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    cli.add_argument("folder", type=Path)
    cli.add_argument("--check", action="store_true", help="validate only")
    args = cli.parse_args()
    o = json.loads((args.folder / "latest.json").read_text())
    check(o)
    png = args.folder / "latest.png"
    page = PAGE.read_text()
    found = re.search(re.escape(START) + r".*?" + re.escape(END), page, re.S)
    if not found:
        sys.exit(f"{PAGE.name} has no shelf-latest-outlook markers")
    maps = png.exists() or PNG.exists()
    sfile = args.folder / "scores.json"
    sc = json.loads(sfile.read_text()) if sfile.exists() else (
        json.loads(SCORES_JSON.read_text()) if SCORES_JSON.exists() else None)
    if sc:
        check_scores(sc)
    if args.check:
        print(f"ok: {o['issue']}, maps {'yes' if maps else 'no'}, scores {sc['issues_scored'] if sc else 'none'}")
        return
    if sfile.exists():
        keep = {k: sc[k] for k in SCORE_KEYS}
        if sc.get("bottom_against_emolt"):
            keep["bottom_against_emolt"] = {k: sc["bottom_against_emolt"][k] for k in BOTTOM_KEYS}
        SCORES_JSON.write_text(json.dumps(keep, indent=1, ensure_ascii=False) + "\n")
    OUT_JSON.write_text(json.dumps({k: o[k] for k in KEYS}, indent=1, ensure_ascii=False) + "\n")
    if png.exists():
        try:
            from PIL import Image
            im = Image.open(png).convert("RGB")
            im = im.resize((im.width * 2 // 3, im.height * 2 // 3), Image.LANCZOS)
            im.quantize(colors=128).save(PNG, optimize=True)
        except ImportError:
            shutil.copyfile(png, PNG)
    PAGE.write_text(page[:found.start()] + block(o, maps, sc) + page[found.end():])
    import subprocess  # the page's images feed the sitemap, which prepare_site_release.py checks
    subprocess.run([sys.executable, str(ROOT / "scripts" / "sync_site_metadata.py")], check=True, stdout=subprocess.DEVNULL)
    print(f"synced {o['issue']}: {OUT_JSON.relative_to(ROOT)}, {PAGE.relative_to(ROOT)}"
          + (f", {PNG.relative_to(ROOT)}" if png.exists() else "")
          + (f", {SCORES_JSON.relative_to(ROOT)}" if sfile.exists() else ""))


if __name__ == "__main__":
    main()
