"""Post-score feasibility only. Check cross-instrument coverage before using depth."""

import hashlib
import json
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd

from make_survey import TZ, distance


def extract(root, dataset, cruise, fields):
    link = (
        "https://erddap.bco-dmo.org/erddap/tabledap/bcodmo_dataset_"
        + str(dataset)
        + ".csv?"
        + fields
        + "&cruiseid=%22"
        + cruise
        + "%22"
    )
    kind = {2331: "vpr", 2333: "net"}[dataset]
    filename = root / f"{cruise}-{kind}.csv"
    if not filename.exists():
        raw = subprocess.run(
            ["curl", "-fsSL", "--compressed", "--max-time", "90", link],
            capture_output=True,
            check=True,
        ).stdout
        if not raw.startswith(fields.encode()):
            raise ValueError("Unexpected BCO-DMO response")
        filename.write_bytes(raw)
    table = pd.read_csv(filename, skiprows=[1])
    assert list(table) == fields.split(",") and set(table.cruiseid) == {cruise}
    return table, dict(
        url=link,
        sha256=hashlib.sha256(filename.read_bytes()).hexdigest(),
        rows=len(table),
    )


def times(t, side):
    stamp = t[[f"{k}_utc_{side}" for k in ["year", "month", "day", "time"]]].copy()
    stamp.columns = ["year", "month", "day", "hm"]
    return pd.to_datetime(stamp.drop(columns="hm"), utc=True) + pd.to_timedelta(
        stamp.hm // 100 * 60 + stamp.hm % 100, unit="min"
    )


def run(root):
    root.mkdir(exist_ok=True)
    total = {}
    events = []
    for cruise in ["EN259", "EN262"]:
        v, video = extract(
            root,
            2331,
            cruise,
            "cruiseid,year,yrday0_gmt,month_gmt,day_gmt,time_gmt,latitude,longitude,press,Calanus",
        )
        n, net = extract(
            root,
            2333,
            cruise,
            "cruiseid,station,event,inst,tow,latitude,longitude,year_utc_begin,month_utc_begin,day_utc_begin,time_utc_begin,year_utc_end,month_utc_end,day_utc_end,time_utc_end,allsort_flag,net,vol_net,depth,depth_end,gearcode,count_flag,taxon,taxon_code,stage,count",
        )
        # Only require evidence of any numerical target record. No imputed
        # absences, stage summation or cross-instrument conversion.
        assert set(v.year) == {1995}
        v["when"] = pd.Timestamp("1995-01-01", tz="UTC") + pd.to_timedelta(
            v.yrday0_gmt, unit="D"
        )
        t = n[
            (n.taxon == "Calanus_finmarchicus")
            & n["count"].notna()
            & n.count_flag.ne("none")
        ]
        bands = t.drop_duplicates(["event", "net"])
        total[cruise] = dict(
            video=video,
            net=net,
            events=n.event.nunique(),
            events_with_target=t.event.nunique(),
            strata=len(bands),
            first_video=str(v.when.min()),
            last_video=str(v.when.max()),
        )
        n["start"] = times(n, "begin")
        n["end"] = times(n, "end")
        assert n.end.ge(n.start).all()
        for name, g in n.groupby("event"):
            assert (
                len(g[["latitude", "longitude", "start", "end"]].drop_duplicates()) == 1
            )
            row = g.iloc[0]
            day = row.start.tz_convert(TZ).normalize()
            cutoff = day - pd.Timedelta(hours=6)
            prior = (cutoff - v.when).between(
                pd.Timedelta(hours=1), pd.Timedelta(hours=36)
            )
            km = distance(
                row.latitude,
                row.longitude,
                v.latitude.to_numpy(),
                v.longitude.to_numpy(),
            )
            gap = (
                np.maximum(
                    np.maximum(
                        (row.start - v.when).dt.total_seconds(),
                        (v.when - row.end).dt.total_seconds(),
                    ),
                    0,
                )
                / 3600
            )
            # Generous upper bound. Include the entire tow plus one hour on either side.
            allowed = (gap.to_numpy() <= 1) & (km <= 5)
            events.append(
                dict(
                    cruise=cruise,
                    event=name,
                    station=int(row.station),
                    local_day=str(day.date()),
                    tow_start_utc=row.start,
                    tow_end_utc=row.end,
                    lat=row.latitude,
                    lon=row.longitude,
                    calanus_strata=int((bands.event == name).sum()),
                    nearest_video_time_gap_h=gap.min(),
                    nearby_video_bins=allowed.sum(),
                    previous_video_bins=prior.sum(),
                    nearest_previous_km=km[prior].min() if prior.any() else np.nan,
                )
            )
    table = pd.DataFrame(events).sort_values(["cruise", "tow_start_utc"])
    table.to_csv(root / "coverage.csv", index=False)
    for cruise, details in total.items():
        s = table[table.cruise.eq(cruise) & table.calanus_strata.gt(0)]
        dates = s.groupby("local_day").station.nunique()
        details.update(
            matched_events=int((s.nearby_video_bins > 0).sum()),
            prior_history_events=int((s.previous_video_bins > 0).sum()),
            max_stations=int(dates.max()) if len(dates) else 0,
            days_at_least_four=int((dates >= 4).sum()),
        )
    print(json.dumps(total, indent=2))
    (root / "coverage.json").write_text(json.dumps(total, indent=2) + "\n")


if __name__ == "__main__":
    run(Path("depth"))
