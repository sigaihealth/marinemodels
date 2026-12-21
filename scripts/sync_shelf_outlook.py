#!/usr/bin/env python3
"""Bring the latest shelf outlook into the site and the MCP server.

The hub issues it each week (marine-pipeline wm_outlook_weekly.sh -> cube/outlook_latest/latest.json and latest.png).
Copy those two files here, then:

  python3 scripts/sync_shelf_outlook.py <folder with latest.json [, latest.png, scores.json]>

writes world-model/shelf-emulator/latest_outlook.json (read by mcp/server.cjs, get_shelf_outlook), rewrites the block
between the shelf-latest-outlook markers in site/world-model.html, and copies the maps (shown under the table) to
site/assets/shelf-outlook-latest.png (made smaller when Pillow is installed). scores.json (wm_outlook.py obs-score: how
past outlooks did against OISST at the surface and eMOLT's hauls at the bottom) goes to world-model/shelf-emulator/outlook_scores.json and the "How past outlooks
did" part of the same block. mid.json (wm_levels.py, the same issue's mid-depth outlook at 8 levels from 5 to 222 m) goes to
world-model/shelf-emulator/latest_mid_outlook.json and the "Below the surface" part of the block, with mid_scores.json
(those outlooks against later glider values) in world-model/shelf-emulator/mid_outlook_scores.json; both are optional,
and a stored mid-depth outlook is shown only beside the issue it came with. cold_pool.json (wm_coldpool.py site: the Cold
Pool indices, the 1 June outlook's record and this year's outlook) goes to world-model/shelf-emulator/cold_pool.json and
the block between the shelf-cold-pool markers; optional too. It then reruns sync_site_metadata.py (the
sitemap lists the page's images). Run it with --check to only validate.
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
MID_JSON = ROOT / "world-model" / "shelf-emulator" / "latest_mid_outlook.json"
MID_SCORES_JSON = ROOT / "world-model" / "shelf-emulator" / "mid_outlook_scores.json"
MID_SKILL = ROOT / "world-model" / "shelf-emulator" / "mid_outlook_skill.json"
MID_KEYS = ["issue", "issue_day", "units", "method", "levels", "note"]
MID_SCORE_KEYS = ["scored_utc", "gliders_through", "issues_scored", "window_days", "method", "by_depth_lead"]
SCORE_KEYS = ["scored_utc", "oisst_through", "next_check", "issues_scored", "units", "region", "method", "by_lead", "rows"]
BOTTOM_KEYS = ["emolt_through", "window_days", "issues_scored", "method", "by_lead", "by_issue_lead"]  # optional block
START, END = "<!-- shelf-latest-outlook:start", "<!-- shelf-latest-outlook:end -->"
COLD_JSON = ROOT / "world-model" / "shelf-emulator" / "cold_pool.json"
COLD_START, COLD_END = "<!-- shelf-cold-pool:start", "<!-- shelf-cold-pool:end -->"
COLD_KEYS = ["updated", "units", "domain", "base_years", "cube_summers", "method", "agreement_with_noaa", "skill",
             "years", "outlook", "next_issue", "past_outlooks", "inshore", "sources"]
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


def check_mid(m, o):
    """mid.json must be the same issue as latest.json, at 8 levels from 5 to 222 m and the same leads."""
    missing = [k for k in MID_KEYS if k not in m]
    if missing:
        sys.exit(f"mid.json lacks {missing}")
    if m["issue"] != o["issue"] or m["issue_day"] != o["issue_day"]:
        sys.exit(f"mid.json is issue {m['issue']}, latest.json {o['issue']}")
    depths = [lv["depth_m"] for lv in m["levels"]]
    if len(depths) != 8 or depths != sorted(depths) or not (4 < depths[0] < 6 and 220 < depths[-1] < 225):
        sys.exit(f"mid.json: unexpected levels {depths}")
    day = dt.date.fromisoformat(m["issue_day"])
    for lv in m["levels"]:
        if [r["lead"] for r in lv["box_mean_anomaly"]] != [7, 14, 30, 45, 60, 90]:
            sys.exit(f"mid.json {lv['depth_m']} m: unexpected leads")
        if not (isinstance(lv["glider_cell_days_used"], int) and lv["glider_cell_days_used"] >= 0):
            sys.exit(f"mid.json {lv['depth_m']} m: glider_cell_days_used = {lv['glider_cell_days_used']!r}")
        for r in lv["box_mean_anomaly"]:
            if dt.date.fromisoformat(r["day"]) != day + dt.timedelta(days=r["lead"]):
                sys.exit(f"mid.json {lv['depth_m']} m lead {r['lead']}: day {r['day']} does not match the issue day")
            for k in ("anomaly", "offset", "signal"):
                if not (isinstance(r[k], (int, float)) and abs(r[k]) < 10):
                    sys.exit(f"mid.json {lv['depth_m']} m lead {r['lead']}: {k} = {r[k]!r} is not plausible")
        if not (isinstance(lv["start_anomaly"], (int, float)) and abs(lv["start_anomaly"]) < 10):
            sys.exit(f"mid.json {lv['depth_m']} m: start_anomaly = {lv['start_anomaly']!r}")


def check_mid_scores(sc):
    missing = [k for k in MID_SCORE_KEYS if k not in sc]
    if missing:
        sys.exit(f"mid_scores.json lacks {missing}")
    for r in sc["by_depth_lead"]:
        if not (isinstance(r.get("n"), int) and r["n"] > 0):
            sys.exit(f"mid_scores.json {r.get('depth')} m lead {r.get('lead')}: n = {r.get('n')!r}")
        for k in ("forecast_mae", "persistence_mae", "climatology_mae"):
            if not (isinstance(r.get(k), (int, float)) and 0 <= r[k] < 10):
                sys.exit(f"mid_scores.json {r.get('depth')} m lead {r.get('lead')}: {k} = {r.get(k)!r}")


def check_cold(c):
    """cold_pool.json (marine-pipeline wm_coldpool.py site): the Cold Pool indices, the 1 June outlook's record and
    this year's outlook."""
    missing = [k for k in COLD_KEYS if k not in c]
    if missing:
        sys.exit(f"cold_pool.json lacks {missing}")
    ys = [r["year"] for r in c["years"]]
    if not ys or ys[0] != 2006 or ys != list(range(ys[0], ys[-1] + 1)) or c["cube_summers"] != [ys[0], ys[-1]]:
        sys.exit(f"cold_pool.json: unexpected summers {ys[:1]}..{ys[-1:]}")
    for r in c["years"]:
        for k in ("spring_anomaly", "cpi", "cpi_outlook", "noaa_cpi", "noaa_cpi_outlook", "cpi_corrected"):
            if k in r and not (isinstance(r[k], (int, float)) and abs(r[k]) < 5):
                sys.exit(f"cold_pool.json {r['year']}: {k} = {r[k]!r}")
    if "cpi" not in c["skill"]:
        sys.exit("cold_pool.json has no skill for the Cold Pool index")
    for k, v in c["skill"].items():
        if not all(0 < v[m] < 5 for m in ("climatology_rmse", "persistence_rmse", "outlook_rmse")):
            sys.exit(f"cold_pool.json skill {k}: {v}")
    if not all(-1 <= v <= 1 for v in c["agreement_with_noaa"].values()):
        sys.exit(f"cold_pool.json agreement: {c['agreement_with_noaa']}")
    o = c["outlook"]
    if o is not None:
        f = o.get("cpi", {})
        if not (isinstance(o.get("year"), int) and o["year"] > ys[-1] and dt.date.fromisoformat(o["issued"])
                and f.get("low", 9) < f.get("forecast", 9) < f.get("high", -9) and abs(f["forecast"]) < 5):
            sys.exit(f"cold_pool.json outlook: {o}")
    dt.date.fromisoformat(c["next_issue"])
    for r in c["past_outlooks"]:
        if not (r["year"] in ys and abs(r.get("cpi_forecast", 9)) < 5):
            sys.exit(f"cold_pool.json past outlook: {r}")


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


def depth_label(d, levels=None):
    """A depth as the model level it names: 47 (rounded, as the score files give it) -> 47.4 m."""
    if levels:
        d = min(levels, key=lambda x: abs(x - d))
    return f"{d:g} m"


def mid_section(m, msc=None):
    """The "Below the surface" part: the issue's box-mean anomaly at each level and lead, the recipe's hindcast errors
    at the gliders, and (when any have arrived) how past mid-depth outlooks did against later glider values."""
    if not m:
        return ""
    head = ('    <h4 id="shelf-outlook-depth">Below the surface, 5 to 222 m</h4>\n'
            '    <p>The same issue also gives the temperature anomaly at eight depths. No emulator is used below the '
            'surface: each depth starts from the analysis, corrected towards the research gliders’ profiles from the '
            'previous 90 days, and the anomaly is then carried forward with a damping fitted by depth and lead. The '
            '45- and 60-day columns are the same because one damping is fitted for days 31 to 60. Part '
            'of each number is a fixed offset: where gliders measure, GLORYS’s climatology runs warmer than they do '
            'at 25–90 m and slightly cooler at 130–220 m, and the recipe keeps that difference at every lead. The '
            'glider count is how many glider cell-days from the last 90 days corrected each depth’s start.</p>\n')
    rows = "".join(f"<tr><th scope=\"row\">{depth_label(lv['depth_m'])}</th><td>{lv['glider_cell_days_used']:,}</td>"
                   f"<td>{signed(lv['start_anomaly'])}</td>"
                   + "".join(f"<td>{signed(r['anomaly'])}</td>" for r in lv["box_mean_anomaly"]) + "</tr>"
                   for lv in m["levels"])
    leads = "".join(f"<th scope=\"col\">{r['lead']} days</th>" for r in m["levels"][0]["box_mean_anomaly"])
    table = (f"    <table><caption>Mean temperature anomaly over the shelf box by depth (°C) · issued "
             f"{html.escape(m['issue_day'])}</caption><thead><tr><th scope=\"col\">Depth</th>"
             f"<th scope=\"col\">Glider cell-days</th><th scope=\"col\">Start</th>{leads}</tr></thead>"
             f"<tbody>{rows}</tbody></table>\n")
    sk = json.loads(MID_SKILL.read_text())
    g = {(r["depth_m"], r["lead_days"]): r for r in sk["rows"] if r["targets"].startswith("research gliders")}
    lv_m = sk["levels_m"]
    srows = "".join(f"<tr><th scope=\"row\">{depth_label(d, lv_m)}</th>"
                    + "".join(f"<td>{g[(d, b)]['recipe_rmse']:.2f} ({g[(d, b)]['uncorrected_rmse']:.2f})</td>"
                              for b in ("1-7", "15-30", "61-90")) + "</tr>"
                    for d in sorted({k[0] for k in g}))
    skill = ("    <p>Checked on 2021–2026 against glider measurements it was not fitted on, the correction helps most in the "
             "first week (for example 2.24 against 2.48 °C at 47 m) and little after a month. At OOI’s Pioneer moorings "
             "on the shelf break it also helps at 92 m (1.41 against 1.58 °C in the first week), not at 222 m. These "
             "errors are for single places along the glider lines, so they are larger than the error of a box mean.</p>\n"
             "    <table><caption>Mid-depth error at the gliders, 2021–2026 (°C, RMSE): recipe (uncorrected start)</caption>"
             "<thead><tr><th scope=\"col\">Depth</th><th scope=\"col\">1–7 days</th><th scope=\"col\">15–30 days</th>"
             f"<th scope=\"col\">61–90 days</th></tr></thead><tbody>{srows}</tbody></table>\n")
    past = ""
    if msc is not None:
        by = msc["by_depth_lead"]
        if not by:
            past = (f"    <p>Each weekly mid-depth outlook is checked against the glider values that arrive after its "
                    f"issue day, within {msc['window_days']} days of each lead’s day. None has reached a check day yet; the "
                    f"gliders’ data run through {long_date(msc['gliders_through'])}.</p>\n") if msc.get("gliders_through") else ""
        else:
            total = sum(r["n"] for r in by)
            prow = "".join(f"<tr><th scope=\"row\">{depth_label(r['depth'], lv_m)}</th><td>{r['lead']} days</td><td>{r['n']}</td>"
                           f"<td>{r['forecast_mae']:.2f}</td><td>{r['persistence_mae']:.2f}</td>"
                           f"<td>{r['climatology_mae']:.2f}</td></tr>" for r in by)
            past = (f"    <p>Each weekly mid-depth outlook is checked against the glider values that arrive after its issue "
                    f"day, within {msc['window_days']} days of each lead’s day: {count(msc['issues_scored']).lower()} "
                    f"outlook{'s' if msc['issues_scored'] != 1 else ''} so far, with glider data through "
                    f"{long_date(msc['gliders_through'])}."
                    + (" With this few measurements the numbers will move a lot from week to week." if total < 500 else "")
                    + "</p>\n"
                    f"    <table><caption>Mid-depth error at later glider values (°C, mean absolute)</caption><thead><tr>"
                    f"<th scope=\"col\">Depth</th><th scope=\"col\">Lead</th><th scope=\"col\">Measurements</th>"
                    f"<th scope=\"col\">Outlook</th><th scope=\"col\">Persistence</th><th scope=\"col\">Climatology</th>"
                    f"</tr></thead><tbody>{prow}</tbody></table>\n")
    return head + table + skill + past


def cold_section(c):
    """The Cold Pool: what it is, this year's 1 June outlook (or when the next comes), the outlook's record, the
    indices by summer beside NOAA's, and where GLORYS misses the inshore edge."""
    if not c:
        return ""
    sk, ag = c["skill"]["cpi"], c["agreement_with_noaa"]
    first, last = c["cube_summers"]
    o = c["outlook"]
    if o:
        f = o["cpi"]
        word = "warmer" if f["forecast"] > 0 else "colder"
        src = ("" if o["spring_source"] == "GLORYS" else
               f" April and May came partly from Copernicus Marine’s GLO12 analysis ({o['glo12_days']} days), shifted by "
               f"{signed(o['glo12_bias_added'])} °C to match GLORYS on the latest days both have.")
        now = (f'    <p><strong>Outlook for summer {o["year"]}, issued {long_date(o["issued"])}.</strong> The shelf’s bottom '
               f"in April and May was {signed(o['spring_anomaly'])} °C from normal, so this summer’s Cold Pool index is "
               f"expected near {signed(f['forecast'])} °C (likely range {signed(f['low'])} to {signed(f['high'])} °C): "
               + (f"leaning {word} than usual, though an ordinary summer is within the range."
                  if f["low"] < 0 < f["high"] else f"a {word} Cold Pool than usual.") + f"{src}</p>\n")
    else:
        now = (f"    <p>The next outlook is issued on {long_date(c['next_issue'])}, once the bottom temperatures of April "
               f"and May are in.</p>\n")
    n = c["skill"].get("noaa_cpi")
    skill = (f"    <p>Tested by leaving out each summer from {sk['years'][0]} to {sk['years'][1]} in turn, the 1 June outlook "
             f"missed the summer’s index by {sk['outlook_rmse']:.2f} °C (RMSE), against {sk['climatology_rmse']:.2f} °C for "
             f"assuming an ordinary summer. Simply carrying the spring anomaly into summer did almost as well "
             f"({sk['persistence_rmse']:.2f} °C)."
             + (f" Against NOAA’s own index the outlook missed by {n['outlook_rmse']:.2f} °C, against "
                f"{n['climatology_rmse']:.2f} °C for an ordinary summer and {n['persistence_rmse']:.2f} °C for carrying the "
                f"spring forward." if n else "") + " The spring tells which way a summer leans, not how far.</p>\n")
    rows = "".join(f"<tr><th scope=\"row\">{r['year']}</th><td>{signed(r['spring_anomaly'])}</td>"
                   f"<td>{signed(r['cpi_outlook'])}</td><td>{signed(r['cpi'])}</td>"
                   f"<td>{signed(r['noaa_cpi']) if 'noaa_cpi' in r else '–'}</td></tr>"
                   for r in c["years"][-12:][::-1])
    table = ("    <table><caption>Cold Pool index by summer (°C against 2006–2025; negative is colder) · the outlook "
             "column left that summer out</caption><thead><tr><th scope=\"col\">Summer</th>"
             "<th scope=\"col\">April–May bottom</th><th scope=\"col\">1 June outlook</th>"
             "<th scope=\"col\">Index (ours)</th><th scope=\"col\">NOAA’s index</th></tr></thead>"
             f"<tbody>{rows}</tbody></table>\n")
    past = ""
    if c["past_outlooks"]:
        prow = "".join(f"<tr><th scope=\"row\">{r['year']}</th><td>{long_date(r['issued'])}</td>"
                       f"<td>{signed(r['cpi_forecast'])}</td><td>{signed(r['cpi_measured'])}</td></tr>"
                       for r in c["past_outlooks"][::-1] if "cpi_measured" in r)
        past = ("    <table><caption>Issued outlooks against the summer that came (°C)</caption><thead><tr>"
                "<th scope=\"col\">Summer</th><th scope=\"col\">Issued</th><th scope=\"col\">Outlook</th>"
                f"<th scope=\"col\">Index</th></tr></thead><tbody>{prow}</tbody></table>\n") if prow else ""
    ins = ""
    if c["inshore"]:
        by = {r["source"]: r for r in c["inshore"]}
        parts = [f"{name} {signed(by[k]['summer'])} °C" for k, name in
                 (("NOAA surveys", "NOAA’s trawl surveys"), ("glider", "research gliders"), ("eMOLT", "fishermen’s eMOLT sensors"))
                 if k in by]
        rest = [abs(r["rest_of_year"]) for r in c["inshore"]]
        ins = ("    <p>Along the Cold Pool’s inshore edge, 20–40 m deep north of 40.5° N off Southern New England, GLORYS’s "
               f"summer bottom is too cold. From June to September the measurements there read warmer than GLORYS: "
               f"{', '.join(parts[:-1])} and {parts[-1]}. The rest of the year they agree with it to within "
               f"{max(rest):.1f} °C. NOAA’s index is built from GLORYS too, so it probably shows that edge of the Cold Pool "
               "colder than it is. The weekly outlook above corrects the bottom towards these measurements.</p>\n")
    return (f"{COLD_START} (written by scripts/sync_shelf_outlook.py) -->\n"
            "    <h4 id=\"shelf-cold-pool\">The Cold Pool, June to September</h4>\n"
            "    <p>Each summer a band of cold bottom water, the Cold Pool, stays on the Mid-Atlantic and Southern New "
            "England shelf between the 20 and 200 m depth lines, under the warm surface layer. It is cold-water habitat "
            "for fish and shellfish, and NOAA tracks it with a Cold Pool index: the June–September bottom temperature "
            "over that area, as an anomaly (<a href=\"https://noaa-edab.github.io/ecodata/\">NOAA ecodata</a>, du Pontavice "
            f"et al. 2022). We rebuild it from the GLORYS reanalysis in our shelf cube for {first}–{last}. Year to year it "
            f"matches NOAA’s index closely (correlation {ag['cpi']:.2f}). Each 1 June we issue an outlook for the coming "
            "summer from the bottom temperature of April and May. A research outlook, not an operational forecast.</p>\n"
            + now + skill + table + past + ins + f"    {COLD_END}")


def block(o, maps, sc=None, m=None, msc=None):
    glo12 = o["issue"].endswith("-glo12")
    start = ("Copernicus Marine’s GLO12 analysis (its temperatures as published, with salinity and currents at a few "
             "depths shifted by their mean difference from GLORYS)" if glo12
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
            + (f"    {links}" if links else "") + mid_section(m, msc) + f"{record(sc)}    {END}")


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
    # the mid-depth outlook: from the folder, else the stored one if it came with this issue; scores likewise
    mfile, msfile = args.folder / "mid.json", args.folder / "mid_scores.json"
    m = json.loads(mfile.read_text()) if mfile.exists() else (
        json.loads(MID_JSON.read_text()) if MID_JSON.exists() else None)
    if m and not mfile.exists() and m.get("issue") != o["issue"]:
        m = None
    if m:
        check_mid(m, o)
    msc = json.loads(msfile.read_text()) if msfile.exists() else (
        json.loads(MID_SCORES_JSON.read_text()) if MID_SCORES_JSON.exists() else None)
    if msc:
        check_mid_scores(msc)
    cfile = args.folder / "cold_pool.json"
    c = json.loads(cfile.read_text()) if cfile.exists() else (
        json.loads(COLD_JSON.read_text()) if COLD_JSON.exists() else None)
    if c:
        check_cold(c)
    cold = re.search(re.escape(COLD_START) + r".*?" + re.escape(COLD_END), page, re.S)
    if c and not cold:
        sys.exit(f"{PAGE.name} has no shelf-cold-pool markers")
    if args.check:
        print(f"ok: {o['issue']}, maps {'yes' if maps else 'no'}, scores {sc['issues_scored'] if sc else 'none'}, "
              f"mid-depth {'yes' if m else 'no'}, mid-depth scores {msc['issues_scored'] if msc else 'none'}, "
              f"Cold Pool {(c['cube_summers'][1] if c else 'none')}"
              + (f" (outlook {c['outlook']['year']})" if c and c["outlook"] else ""))
        return
    if cfile.exists():
        COLD_JSON.write_text(json.dumps({k: c[k] for k in COLD_KEYS}, indent=1, ensure_ascii=False) + "\n")
    if mfile.exists():
        MID_JSON.write_text(json.dumps({k: m[k] for k in MID_KEYS}, indent=1, ensure_ascii=False) + "\n")
    if msfile.exists():
        MID_SCORES_JSON.write_text(json.dumps({k: msc[k] for k in MID_SCORE_KEYS}, indent=1, ensure_ascii=False) + "\n")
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
    page = page[:found.start()] + block(o, maps, sc, m, msc) + page[found.end():]
    if cold:
        cold = re.search(re.escape(COLD_START) + r".*?" + re.escape(COLD_END), page, re.S)
        empty = f"{COLD_START} (written by scripts/sync_shelf_outlook.py) -->\n    {COLD_END}"
        page = page[:cold.start()] + (cold_section(c) if c else empty) + page[cold.end():]
    PAGE.write_text(page)
    import subprocess  # the page's images feed the sitemap, which prepare_site_release.py checks
    subprocess.run([sys.executable, str(ROOT / "scripts" / "sync_site_metadata.py")], check=True, stdout=subprocess.DEVNULL)
    print(f"synced {o['issue']}: {OUT_JSON.relative_to(ROOT)}, {PAGE.relative_to(ROOT)}"
          + (f", {PNG.relative_to(ROOT)}" if png.exists() else "")
          + (f", {SCORES_JSON.relative_to(ROOT)}" if sfile.exists() else "")
          + (f", {MID_JSON.relative_to(ROOT)}" if mfile.exists() else "")
          + (f", {MID_SCORES_JSON.relative_to(ROOT)}" if msfile.exists() else "")
          + (f", {COLD_JSON.relative_to(ROOT)}" if cfile.exists() else ""))


if __name__ == "__main__":
    main()
