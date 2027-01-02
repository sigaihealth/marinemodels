"""Synthetic future data checks. An absent or ambiguous record never implies zero."""

import unittest

from score_pending import find_density


class FutureCounts(unittest.TestCase):
    def setUp(self):
        self.sample = dict(tow="2024-01-02 01:20:00+00:00")
        self.match = dict(
            primary_flag="1",
            taxon_code="101",
            date_time_utc="2024-01-02T01:25:00Z",
            taxon_abundance_100m3="8900",
        )

    def test_valid(self):
        self.assertEqual(find_density(self.sample, [self.match]), 89)
        self.assertEqual(
            find_density(self.sample, [dict(self.match, taxon_abundance_100m3="0")]), 0
        )

    def test_missing_or_ambiguous(self):
        for records in ([], [self.match, self.match]):
            self.assertIsNone(find_density(self.sample, records))

    def test_invalid(self):
        for key, value in [
            ("primary_flag", "2"),
            ("taxon_code", "10"),
            ("date_time_utc", "2024-01-02T01:25:01Z"),
            ("date_time_utc", ""),
            ("taxon_abundance_100m3", "NaN"),
            ("taxon_abundance_100m3", "-5"),
        ]:
            self.assertIsNone(
                find_density(self.sample, [dict(self.match, **{key: value})])
            )
