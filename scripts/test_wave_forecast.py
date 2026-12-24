#!/usr/bin/env python3
"""The three-day wave forecast: what may be shown, the generated table, and the page's own clock (with node, if present)."""
import copy
import datetime as dt
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_live_site  # noqa: E402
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


class Check(unittest.TestCase):
    def test_a_whole_forecast_passes(self):
        wf.check(made_up())

    def test_what_a_reader_must_not_be_shown_is_refused(self):
        def change(f):
            data = copy.deepcopy(made_up())
            f(data)
            return data
        wrong = {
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
        for why, f in wrong.items():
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
        self.assertIn("wf-note", "\n".join(wf.block(data)))
        for b in data["buoys"]:
            b["beyond"] = []
        self.assertNotIn("wf-note", "\n".join(wf.block(data)))


class Record(unittest.TestCase):
    def test_a_short_record_says_so_and_a_long_one_does_not(self):
        data = made_up()
        self.assertIn("first scores", "\n".join(wf.block(data)))
        data["record"]["from"] = "2026-10-01T18:00Z"
        self.assertNotIn("first scores", "\n".join(wf.block(data)))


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


@unittest.skipUnless(shutil.which("node"), "needs node")
class Clock(unittest.TestCase):
    def run_node(self, code):
        module = (wf.ROOT / "site/assets/wave-forecast.js").as_uri()
        r = subprocess.run(["node", "--input-type=module", "-e", f"import {{state, highest, clock}} from {json.dumps(module)};\n"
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


if __name__ == "__main__":
    unittest.main()
