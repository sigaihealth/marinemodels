#!/usr/bin/env python3
"""The three-day wave forecast: what may be shown, the generated table, and the page's own clock (with node, if present)."""
import copy
import datetime as dt
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_live_site  # noqa: E402
import prepare_site_release as release  # noqa: E402
import sync_wave_forecast as wf  # noqa: E402

STEPS = wf.HORIZON // wf.STEP + 1


def made_up(start="2026-12-24T18:00Z"):
    """An invented forecast with the shape of the real one. Never for the site."""
    t = wf.stamp(start)
    text = lambda hours: (t + dt.timedelta(hours=hours)).strftime("%Y-%m-%dT%H:%MZ")
    buoys = []
    for i, buoy in enumerate(wf.BUOYS):
        hs = [round(4 + i * .3 + 2.5 * math.sin((k + i) / 5), 1) for k in range(STEPS)]
        buoys.append({"id": buoy, "latest": None if buoy == "46006" else {"time": text(-.5), "hs": 4.2, "te": 11.3},
                      "measured": [[h, round(4 + i * .3 + .4 * math.sin(h / 6), 1)] for h in range(-24, 0, 2)],
                      "hs": hs, "hs_error": [round(.1 + .04 * k, 2) for k in range(STEPS)], "te": [11.0] * STEPS, "te_error": [.6] * STEPS,
                      "noaa_hs": [round(x + .2, 1) for x in hs], "noaa_te": [11.4] * STEPS, "beyond": [48] if buoy == "46005" else []})
    record = {"forecasts": 9, "from": text(-60), "to": text(-2), "rows": [
        {"from": a, "to": b, "values": 500, "forecasts": 9, "ours": .3, "noaa": .35, "stated": .28} for a, b in wf.GROUPS]}
    return {"schema": 1, "cycle": text(-6), "start": start, "made": text(.75), "fit": "fit-test", "error_by": "forecast height", "step_hours": 3,
            "buoys": buoys, "record": record}


WRONG = {
    "a missing value": lambda d: d["buoys"][0]["hs"].__setitem__(3, None),
    "an impossible height": lambda d: d["buoys"][0]["hs"].__setitem__(3, 45.0),
    "a short series": lambda d: d["buoys"][2]["te"].pop(),
    "an unknown buoy": lambda d: d["buoys"][0].update(id="99999"),
    "the same buoy twice": lambda d: d["buoys"][0].update(id=d["buoys"][1]["id"]),
    "a start that is not the cycle's": lambda d: d.update(cycle="2026-12-24T18:00Z"),
    "made before its start": lambda d: d.update(made="2026-12-24T17:00Z"),
    "an old latest reading": lambda d: d["buoys"][0]["latest"].update(time="2026-12-22T17:30Z"),
    "a measurement from the future": lambda d: d["buoys"][0]["measured"].append([3, 4.0]),
    "errors that ignore the height": lambda d: d.update(error_by="all weather"),
    "few buoys": lambda d: d.update(buoys=d["buoys"][:5]),
}


class Check(unittest.TestCase):
    def test_a_whole_forecast_passes(self):
        wf.check(made_up())

    def test_what_a_reader_must_not_be_shown_is_refused(self):
        def change(f):
            data = copy.deepcopy(made_up())
            f(data)
            return data
        for why, f in WRONG.items():
            with self.subTest(why), self.assertRaises(ValueError):
                wf.check(change(f))


class Table(unittest.TestCase):
    def test_times_are_pacific_in_winter_and_summer(self):
        self.assertEqual(wf.clock(wf.stamp("2026-12-24T18:00Z")), "Thursday 10 a.m.")
        self.assertEqual(wf.clock(wf.stamp("2026-07-01T19:00Z")), "Wednesday noon")
        self.assertEqual(wf.clock(wf.stamp("2026-12-25T08:00Z"), False), "midnight")
        self.assertEqual(wf.clock(wf.stamp("2026-12-25T01:30Z"), False), "5:30 p.m.")

    def test_each_row_holds_the_highest_of_its_own_buoy(self):
        data = made_up()
        text = "\n".join(wf.block(data))
        rows = [x for x in text.split("\n") if x.strip().startswith("<tr><th scope=\"row\">") and "±" in x]
        self.assertEqual(len(rows), 13)
        for b in data["buoys"]:
            row = next(x for x in rows if ">" + wf.BUOYS[b["id"]][0] + " <" in x)
            k = b["hs"].index(max(b["hs"]))
            self.assertIn(f"{max(b['hs']):.1f}&nbsp;±&nbsp;{b['hs_error'][k]:.1f}&nbsp;m", row)
            self.assertIn(wf.clock(wf.stamp(data["start"]) + dt.timedelta(hours=3 * k)), row)
        self.assertIn("none in time", next(x for x in rows if "Southeast Papa" in x))

    def test_the_very_high_seas_note_only_when_a_buoy_has_them(self):
        data = made_up()
        self.assertIn('class="wf-note"><sup>', "\n".join(wf.block(data)))
        for b in data["buoys"]:
            b["beyond"] = []
        self.assertIn('class="wf-note" hidden><sup>', "\n".join(wf.block(data)))


class Record(unittest.TestCase):
    def test_a_short_record_says_so_and_a_long_one_does_not(self):
        data = made_up()
        self.assertIn('id="wf-record-note">These first scores', "\n".join(wf.block(data)))
        data["record"]["from"] = "2026-10-01T18:00Z"
        self.assertIn('id="wf-record-note" hidden>These first scores', "\n".join(wf.block(data)))


class Sync(unittest.TestCase):
    def test_page_and_data_go_in_together_and_an_older_forecast_is_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            page, data, source = folder / "wave-forecast.html", folder / "wave-forecast.json", folder / "new.json"
            shutil.copy(wf.PAGE, page)
            with mock.patch.multiple(wf, PAGE=page, DATA=data, ROOT=folder), mock.patch("builtins.print"):
                source.write_text(wf.dump(made_up()))
                wf.main([str(source)])
                wf.main(["--check"])
                self.assertIn('data-start="2026-12-24T18:00Z"', page.read_text())
                self.assertEqual(json.loads(data.read_text()), made_up())
                source.write_text(wf.dump(made_up("2026-12-24T12:00Z")))
                with self.assertRaises(SystemExit):
                    wf.main([str(source)])
                data.write_text(wf.dump(made_up("2026-12-25T00:00Z")))
                with self.assertRaises(SystemExit):
                    wf.main(["--check"])


class Live(unittest.TestCase):
    def test_a_changed_page_or_data_file_and_a_missing_one_are_found(self):
        with tempfile.TemporaryDirectory() as folder:
            public = Path(folder)
            (public / "assets").mkdir()
            for i in range(20):
                (public / f"page{i}.html").write_text(str(i))
            (public / "assets/data.json").write_text("{}")
            served = {**{f"page{i}.html": str(i).encode() for i in range(20)}, "assets/data.json": b"{}"}
            self.assertEqual(check_live_site.differences(public, served.get)[1], [])
            served.update({"page3.html": b"other", "assets/data.json": b"[]"})
            del served["page7.html"]
            self.assertEqual(check_live_site.differences(public, served.get)[1], ["page3.html", "page7.html", "assets/data.json"])


class Address(unittest.TestCase):
    def build(self, rewrites):
        with tempfile.TemporaryDirectory() as folder:
            config = {"rewrites": rewrites}
            prefix = release.build_public(Path(folder) / "public", config)
            return prefix, config["rewrites"]

    def test_the_page_reads_the_address_that_a_release_routes(self):
        self.assertIn(f'data-source="{release.LIVE_ROUTE["source"]}"', wf.PAGE.read_text())
        other = {"source": "/other", "destination": "/page.html"}
        prefix, first = self.build([other])
        self.assertEqual(first[1:], [release.LIVE_ROUTE, other])
        self.assertEqual(self.build(first), (prefix, first))  # a second release leaves one of each
        with self.assertRaises(ValueError):
            self.build([{**release.LIVE_ROUTE, "destination": "https://example.com/x.json"}])


@unittest.skipUnless(all(map(shutil.which, ("bash", "git", "flock", "timeout"))), "needs bash, git, flock and timeout")
class Publish(unittest.TestCase):
    def test_only_a_newer_forecast_that_passes_goes_out(self):
        with tempfile.TemporaryDirectory(prefix="with space ") as folder:
            folder = Path(folder)
            live, work, remote, seed = (folder / x for x in ("live", "work", "remote.git", "seed"))
            live.mkdir(), work.mkdir()
            git = lambda *a: subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *map(str, a)], check=True, capture_output=True, text=True).stdout
            git("init", "--bare", "-b", "main", remote), git("clone", remote, seed)
            (seed / "README.md").write_text("made up")
            git("-C", seed, "add", "."), git("-C", seed, "commit", "-m", "first"), git("-C", seed, "push", "origin", "HEAD:main")
            # in place of --pack, which needs pandas and the forecast's own files
            (work / "sync_wave_forecast.py").write_text("import pathlib, sys\nt = (pathlib.Path(sys.argv[2]) / 'x').read_text()\nassert 'bad' not in t, 'refused'\npathlib.Path(sys.argv[3]).write_text(t)\n")
            env = {**os.environ, "REMOTE": remote.as_uri(), "WAIT": "0", "PYTHON": sys.executable}

            def run(start, extra=""):
                (live / "x").write_text(json.dumps({"start": start, "note": extra}))
                r = subprocess.run([str(wf.ROOT / "scripts/publish_wave_forecast.sh"), str(live), str(work)], env=env, capture_output=True, text=True)
                shown = subprocess.run(["git", f"--git-dir={remote}", "show", "main:wave-forecast.json"], capture_output=True, text=True).stdout
                return r.returncode, json.loads(shown)["start"][8:13], int(git(f"--git-dir={remote}", "rev-list", "--count", "main"))

            self.assertEqual(run("2026-12-24T18:00Z"), (0, "24T18", 2))
            self.assertEqual(run("2026-12-24T18:00Z", "again"), (0, "24T18", 2))
            self.assertEqual(run("2026-12-25T00:00Z"), (0, "25T00", 3))
            self.assertEqual(run("2026-12-24T18:00Z"), (0, "25T00", 3))
            self.assertEqual(run("2026-12-25T06:00Z", "bad"), (1, "25T00", 3))
            git("-C", seed, "pull", "origin", "main"), (seed / "README.md").write_text("changed by hand")
            git("-C", seed, "commit", "-am", "readme"), git("-C", seed, "push", "origin", "HEAD:main")
            self.assertEqual(run("2026-12-25T06:00Z"), (0, "25T06", 5))
            (work / "STOP").touch()
            self.assertEqual(run("2026-12-25T12:00Z"), (0, "25T06", 5))


@unittest.skipUnless(shutil.which("node"), "needs node")
class Clock(unittest.TestCase):
    def run_node(self, code):
        module = (wf.ROOT / "site/assets/wave-forecast.js").as_uri()
        r = subprocess.run(["node", "--input-type=module", "-e", f"import {{state, highest, clock, usable, newest, recordCaption}} from {json.dumps(module)};\n"
                            f"const start = Date.parse('2026-12-24T18:00Z'), at = h => state(start, start + h * 3600e3);\nconsole.log(JSON.stringify({code}));"],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)

    def test_the_forecast_ages(self):
        self.assertEqual(self.run_node("[-1, 0, 5, 35.9, 36, 47.9, 48, 500].map(h => at(h).kind)"),
                         ["early", "current", "current", "current", "old", "old", "past", "past"])

    def test_the_next_24_hours_start_now_and_never_run_past_the_end(self):
        self.assertEqual(self.run_node("[0, 1, 3, 10, 47].map(h => [at(h).first, at(h).last24])"), [[0, 8], [1, 8], [1, 9], [4, 11], [16, 23]])
        self.assertEqual(self.run_node("[highest([9, 1, 3, 2], 1, 3), highest([1, 5, 5], 0, 2)]"), [2, 1])

    def test_script_and_page_name_a_time_the_same_way(self):
        times = ["2026-12-24T18:00Z", "2026-07-01T19:00Z", "2026-12-25T08:00Z", "2026-12-25T01:30Z", "2026-11-01T09:00Z"]
        self.assertEqual(self.run_node(f"{json.dumps(times)}.map(t => clock(Date.parse(t)))"), [wf.clock(wf.stamp(t)) for t in times])

    def test_the_page_refuses_what_the_script_refuses(self):
        # The page does not compare times inside a file; the server's check does that before a file is published.
        left_to_the_server = {"a start that is not the cycle's", "made before its start", "an old latest reading", "errors that ignore the height",
                              "the same buoy twice", "an unknown buoy"}
        files = [made_up()]
        for why, f in WRONG.items():
            if why not in left_to_the_server:
                files.append(made_up())
                f(files[-1])
        files += [None, [], {}, {"schema": 1}, {**made_up(), "start": "soon"}, {**made_up(), "record": {"rows": 3}}, {**made_up(), "buoys": [None] * 13}]
        shown = self.run_node(f"{json.dumps(files)}.map(data => usable(data, {json.dumps(list(wf.BUOYS))}))")
        self.assertEqual(shown, [True] + [False] * (len(files) - 1))
        self.assertTrue(self.run_node(f"usable({json.dumps({**made_up(), 'record': None})}, {json.dumps(list(wf.BUOYS))})"))

    def test_the_newest_good_forecast_is_shown(self):
        old, new, bad = made_up("2026-12-24T12:00Z"), made_up("2026-12-25T00:00Z"), made_up("2026-12-26T00:00Z")
        bad["buoys"][3]["hs"][0] = None
        self.assertEqual(self.run_node(f"(files => [newest(files, {json.dumps(list(wf.BUOYS))}).start, newest([files[2], null], []) ?? 'none'])({json.dumps([old, new, bad])})"),
                         [new["start"], "none"])

    def test_script_and_page_say_the_same_about_the_record(self):
        data = made_up()
        self.assertIn(f"<caption>{self.run_node('recordCaption(' + json.dumps(data['record']) + ')')}</caption>", "\n".join(wf.block(data)))


if __name__ == "__main__":
    unittest.main()
