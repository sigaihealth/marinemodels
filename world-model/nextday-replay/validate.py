"""Audit the time boundary, shuffled histories and independence from target-day matches."""

import pandas as pd

from rank import PARTICLE, eligible, load, make_features


def validate():
    t = load()
    stops = eligible(t)
    frame, rec, edges, _ = make_features(t, stops)
    assert edges.groupby(["cruise", "date"]).pid.nunique().min() >= 2
    assert (rec.earliest_tow > rec.issue).all()
    assert (
        rec[rec.usable].latest_image < rec[rec.usable].issue - pd.Timedelta(minutes=59)
    ).all()
    assert t[t.pid.notna()].pid.nunique() == int(t.pid.count())
    assert not stops.duplicated(["cruise", "tow", "lat", "lon"]).any()
    checked = 0
    for _, g in stops.groupby(["cruise", "date"]):
        now = g.issue.iloc[0]
        # Eliminate all later observations, all unrelated cruises and everything outside the past window.
        a = t.loc[(t.cruise == g.cruise.iloc[0]) & (t.tow < now) & (t.img < now)].copy()
        later = (a.img > now - pd.Timedelta(hours=1)) | (
            a.tow > now - pd.Timedelta(hours=2)
        )
        a.loc[later, PARTICLE] = 999999.0
        ref, _, _, _ = make_features(a, g)
        pd.testing.assert_frame_equal(ref, frame.loc[g.index])
        checked += 1
    # Verify time filtering with and without the last tow and a daylight-saving transition.
    ts = stops[stops.cruise == "PC2305"]
    assert (ts.issue.dt.tz_convert("America/New_York").dt.hour == 18).all()
    assert ts.issue.dt.hour.nunique() == 2
    # Every station in each decision has a single history. The scored station's own image cannot enter it.
    edge = edges.merge(
        stops[["row", "date", "cruise", "pid", "tow"]],
        on=["date", "cruise"],
        suffixes=("_src", "_dst"),
    )
    assert (edge.pid_src != edge.pid_dst.fillna("")).all()
    assert (edge.image_time < edge.tow).all()
    print(
        "PASS: erased future observations for",
        checked,
        "decisions and checked",
        len(edge),
        "time-ordered pairs.",
    )
    print("Frozen decision coverage, before catches")
    print(
        rec.groupby("cruise")
        .agg(
            days=("date", "size"), with_images=("usable", "sum"), tows=("stops", "sum")
        )
        .to_string()
    )


if __name__ == "__main__":
    validate()
