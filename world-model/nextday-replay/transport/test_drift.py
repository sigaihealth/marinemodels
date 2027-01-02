"""Small, deterministic offline tests for the advection and ranking routines."""

import unittest
import numpy as np
import pandas as pd
from transport import integrate, weighted, M_PER_DEGREE
from predict import ranks


class DriftTests(unittest.TestCase):
    def setUp(self):
        self.grid = {
            "lat": np.arange(39.0, 43.0),
            "lon": np.arange(-72.0, -68.0),
            "uv": np.zeros((1, 3, 2, 4, 4)),
            "wet": np.ones((4, 4), bool),
        }

    def calc(self, sign=1):
        return integrate(
            self.grid,
            np.array([0]),
            np.array([40.25]),
            np.array([-70.5]),
            np.array([0.0]),
            np.array([24.0]),
            sign,
        )

    def test_stationary(self):
        y, x, z = self.calc()
        self.assertEqual((y[0], x[0], z[0]), (40.25, -70.5, True))

    def test_east_west(self):
        self.grid["uv"][:, :, 0] = 0.15
        for k in (1, -1):
            y, x, z = self.calc(k)
            self.assertTrue(z[0])
            self.assertAlmostEqual(
                (x[0] + 70.5) * M_PER_DEGREE * np.cos(np.radians(y[0])),
                k * 0.15 * 86400,
                6,
            )

    def test_time_varying_north(self):
        self.grid["uv"][:, 1, 1] = 0.3
        y, x, z = self.calc()
        self.assertTrue(z[0])
        self.assertAlmostEqual((y[0] - 40.25) * M_PER_DEGREE, 0.15 * 86400, 6)

    def test_land(self):
        self.grid["uv"][:, :, 0] = 0.2
        self.grid["wet"][1, 1] = False
        y, x, z = self.calc()
        self.assertEqual((y[0], x[0], z[0]), (40.25, -70.5, False))

    def test_no_future_sample(self):
        t = pd.Timestamp("2023-11-04 22:00Z")
        h = pd.DataFrame(
            {
                "issue": [t, t],
                "img": [t - pd.Timedelta(hours=1), t + pd.Timedelta(hours=1)],
                "pid": ["one", "two"],
                "imglat": [41, 41],
                "imglon": [-71, -71],
                "log_conc": [1, 2],
            }
        )
        g = pd.DataFrame({"lat": [41.1], "lon": [-71.1]})
        with self.assertRaises(AssertionError):
            weighted(g, h, "stationary", ["log_conc"])

    def test_budgets(self):
        g = pd.DataFrame(
            {
                "study": ["A"] * 3 + ["B"] * 3,
                "cruise": ["X"] * 6,
                "date": ["2000-01-01"] * 6,
            }
        )
        self.assertEqual(
            ranks(g, [0.1, 0.1, 0.3, 0.7, 0.6, 0.9]).tolist(), [2, 3, 1, 2, 3, 1]
        )


if __name__ == "__main__":
    unittest.main()
