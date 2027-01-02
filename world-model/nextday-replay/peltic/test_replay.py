"""Small artificial cases. No network or source survey required."""

import unittest
import numpy as np
import pandas as pd
from predict import Window, PHYS, CONTENT, eligible, sortp
from score import blocks


def fake():
    frame = pd.DataFrame({k: np.ones(4) for k in PHYS})
    frame["year"] = 2021
    frame["day"] = "2021-10-13"
    frame["key"] = ["a", "b", "c", "d"]
    frame["plan"] = [30, 10, 20, 200]
    hist = pd.DataFrame({k: [0.1, 2.0, 0.3, 0.5] for k in CONTENT})
    hist["year"] = [2021, 2021, 2021, 2020]
    hist["key"] = ["past1", "past2", "future", "foreign"]
    hist["lat"] = [1.0, 1.01, 1.0, 1.0]
    hist["lon"] = 1.0
    hist["tow_z"] = [30.0, 20.0, 50.0, 50.0]
    issue = pd.Timestamp("2021-10-12 18:00:00Z")
    hist["start"] = issue - pd.to_timedelta([36, 2, -8, 4], unit="h")
    hist["collected"] = hist.start
    hist["ready"] = hist.start + pd.Timedelta(days=20)
    return frame, hist


class FieldTest(unittest.TestCase):
    def test_clock(self):
        f, h = fake()
        rows, t = eligible(h, "2021-10-13", 2021)
        self.assertEqual(rows.key.tolist(), ["past1", "past2"])
        self.assertEqual(t.hour, 18)
        h.loc[0, "start"] -= pd.Timedelta(seconds=1)
        h.loc[1, "collected"] += pd.Timedelta(seconds=1)
        self.assertTrue(eligible(h, "2021-10-13", 2021)[0].empty)

    def test_unvisited_and_lag(self):
        f, h = fake()
        w = Window(f, h)
        self.assertEqual(w.allowed({"past1"}, "images"), (0,))
        self.assertFalse(w.evidence((0,))[1])
        self.assertEqual(w.allowed({"past1", "past2"}, "actual"), ())
        self.assertTrue(w.evidence((0, 1))[1])
        self.assertFalse(w.evidence((0, 1), "overlap")[1])

    def test_future_invariance(self):
        f, h = fake()
        a = Window(f, h).evidence((0, 1))[0]
        h.loc[2, CONTENT] = 100000.0
        b = Window(f, h).evidence((0, 1))[0]
        c = Window(f, h.iloc[:2]).evidence((0, 1))[0]
        np.testing.assert_array_equal(a, b)
        np.testing.assert_array_equal(a, c)
        h.loc[0, CONTENT] = 1.5
        self.assertGreater(np.abs(a - Window(f, h).evidence((0, 1))[0]).max(), 0.01)

    def test_order(self):
        keys = np.array(["z", "a", "c", "y"])
        rank = sortp(np.ones(4), np.zeros(4), np.zeros(4), keys)
        self.assertEqual(keys[rank <= 2].tolist(), ["a", "c"])
        self.assertEqual(blocks([0] * 12), [0, 0])


if __name__ == "__main__":
    unittest.main()
