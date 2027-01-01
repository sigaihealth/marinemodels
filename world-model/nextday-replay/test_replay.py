"""Small offline checks for record matching, forecast cutoffs and daily budgets."""

import unittest
from contextlib import chdir
from pathlib import Path
from tempfile import TemporaryDirectory

import pandas as pd

from pairs import stations
from rank import PARTICLE, history, make_features, outcomes, rank


class ReplayTest(unittest.TestCase):
    def test_matching_and_replicates(self):
        with TemporaryDirectory() as base, chdir(base):
            Path("input").mkdir()
            Path("input/ecomon.csv").write_text(
                "CRUISE_NAME,STATION,ZOO_GEAR,DATE,TIME,LAT,LON,CALFIN_100M3\n"
                "A,1,6B3,02-Jan-22,12:01,41,-71,1000\n"
                "A,2,6B3,02-Jan-22,12:01,41,-71,2000\n"
                "A,3,6B3,02-Jan-22,12:09,41,-71,3000\n"
                "A,4,XYZ,02-Jan-22,13:00,41,-71,4000\n"
            )
            Path("input/broad.csv").write_text(
                "cruise,pid,sample_time,ifcb,skip,sample_type,trigger_selection,ml_analyzed,n_images,latitude,longitude,tag1,tag2\n"
                "A,used,2022-01-02 12:09:00+00:00,102,0,underway,3,1,10,41,-71,ecomon,\n"
                "A,poor,2022-01-02 12:00:00+00:00,102,0,underway,3,1,10,41,-71,ecomon,bad_flow\n"
                "A,late,2022-01-02 13:10:00+00:00,102,0,underway,3,1,10,41,-71,ecomon,\n"
                "A,far,2022-01-02 12:09:00+00:00,102,0,underway,3,1,10,40,-71,ecomon,\n"
            )
            t = stations()
            self.assertEqual(t.pid.fillna("none").tolist(), ["used", "none"])
            self.assertNotIn("density", t)
            y = outcomes(t)
            self.assertEqual(y.replicates.tolist(), [2, 1])
            self.assertEqual(y.density.tolist(), [15, 30])

    def test_history_and_no_future(self):
        now = pd.Timestamp("2023-11-04 22:00Z")
        ages = [1, 36, 0.9, 3, 36.1, 3, -1]
        lags = [2, 36, 2, 1.99, 36, 3, -1]
        t = pd.DataFrame(
            {
                "cruise": ["A"] * 5 + ["B", "A"],
                "row": list(range(7)),
                "img": now - pd.to_timedelta(ages, unit="h"),
                "tow": now - pd.to_timedelta(lags, unit="h"),
                "good": 8,
                "imglat": 41,
                "imglon": -71,
                "n_roi": 10,
                "pid": list("abcdefg"),
                "station": list("1234567"),
            }
        )
        for feature in PARTICLE:
            t[feature] = [1, 1, 99, 99, 99, 99, 99]
        self.assertEqual(history(t, now, "A").pid.tolist(), ["a", "b"])
        planned = pd.DataFrame(
            {
                "row": [10],
                "date": [pd.Timestamp("2023-11-05")],
                "issue": [now],
                "tow": [now + pd.Timedelta(hours=10)],
                "cruise": ["A"],
                "lat": [41.0],
                "lon": [-71.0],
            }
        )
        f, _, links, _ = make_features(t, planned)
        self.assertEqual(len(links), 2)
        self.assertAlmostEqual(f.img_log_conc.iloc[0], 1.0)
        self.assertAlmostEqual(f.delta_log_conc.iloc[0], 0.0)
        less, _, _, _ = make_features(t.iloc[:1], planned)
        self.assertFalse(less.usable.iloc[0])

    def test_daily_reset_and_stable_ties(self):
        df = pd.DataFrame(
            {"cruise": ["A"] * 6 + ["B"] * 2, "date": [1, 1, 1, 1, 2, 2, 2, 2]}
        )
        order = rank(df, [0.5, 0.5, 0.6, 0.4, 0.3, 0.2, 0.5, 0.6])
        self.assertEqual(order.tolist(), [2, 3, 1, 4, 1, 2, 2, 1])


if __name__ == "__main__":
    unittest.main()
