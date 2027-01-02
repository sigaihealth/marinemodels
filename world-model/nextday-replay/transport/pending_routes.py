"""Find unscored three-stop dates for a prospective check when new counts are released."""

from pathlib import Path
import pandas as pd
from make_survey import load, timed, history, distance, pair, KEY


def build():
    q, a = load()
    inv = pd.read_csv("sources/tows.csv", dtype={"cast": str})
    inv = inv[(inv.primary_flag == 1) & inv.NOAA_335.eq("Y")].copy()
    inv["tow"] = pd.to_datetime(inv.datetime_UTC_start, utc=True)
    inv = timed(inv)
    inv = inv[inv.tow.dt.year.gt(q.tow.dt.year.max())]
    inv = inv.rename(columns={"latitude_start": "lat", "longitude_start": "lon"})
    inv["id"] = inv.cruise + "_" + inv.station + "_" + inv.cast
    inv["good"] = True
    inv = pair(inv.sort_values("tow"), a)
    inv = inv[
        KEY
        + [
            "date",
            "issue",
            "tow",
            "id",
            "lat",
            "lon",
            "net_max_depth",
            "pid",
            "km",
            "minutes",
        ]
    ]
    h = []
    for (c, date), z in inv.groupby(["cruise", "date"]):
        before = history(a, c, z.issue.iloc[0])
        if len(before) < 2:
            continue
        for i, r in z.iterrows():
            v = distance(r.lat, r.lon, before.imglat, before.imglon)
            inv.at[i, "nearest_before_km"] = v.min()
            inv.at[i, "earlier_pid"] = before.loc[v.idxmin(), "pid"]
        if len(z) >= 3:
            h.append(before.assign(issue=z.issue.iloc[0], date=date))
    inv["stations"] = inv.groupby(["cruise", "date"]).id.transform("size")
    hh = pd.concat(h)
    t = inv[inv.stations.ge(3)]
    assert not set(t.id) & set(q.id) and not t.duplicated(["cruise", "station"]).any()
    print(
        t[["cruise", "station", "date", "nearest_before_km", "pid"]].to_string(
            index=False
        )
    )
    print(hh.groupby(["cruise", "ifcb"]).pid.nunique())
    p = Path("pending")
    p.mkdir(exist_ok=True)
    inv.to_csv(p / "inventory.csv", index=False)
    t.to_csv(p / "stations.csv", index=False)
    hh.to_csv(p / "history.csv", index=False)
    hh.drop_duplicates("pid").to_csv(p / "request.csv", index=False)


if __name__ == "__main__":
    build()
