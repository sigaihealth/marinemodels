"""Match independent EcoMon bongo tows to local shipboard IFCB samples. Never read catches here."""

import numpy as np
import pandas as pd


def km(y, x, lat, lon):
    dlat, dlon = np.radians(lat - y), np.radians(lon - x)
    h = (
        np.sin(dlat / 2) ** 2
        + np.cos(np.radians(lat)) * np.cos(np.radians(y)) * np.sin(dlon / 2) ** 2
    )
    return 12742 * np.arcsin(np.minimum(1, np.sqrt(h)))


def towdata():
    cols = ["CRUISE_NAME", "STATION", "ZOO_GEAR", "DATE", "TIME", "LAT", "LON"]
    t = pd.read_csv(
        "input/ecomon.csv", encoding="latin1", usecols=cols, dtype={"STATION": str}
    )
    t["row"] = np.arange(len(t))
    t["tow"] = pd.to_datetime(
        t.DATE + " " + t.TIME, format="%d-%b-%y %H:%M", errors="coerce", utc=True
    )
    return t.rename(
        columns={
            "CRUISE_NAME": "cruise",
            "STATION": "station",
            "LAT": "lat",
            "LON": "lon",
        }
    )


def stations():
    a = pd.read_csv("input/broad.csv", low_memory=False)
    a["img"] = pd.to_datetime(a.sample_time, utc=True)
    tags = a.filter(regex="^tag").fillna("").apply(lambda x: x.str.strip().str.lower())
    bad = tags.isin(
        [
            "bad_flow",
            "incomplete_syringe",
            "daq_error",
            "bad_ml_analyzed",
            "less_than_10_rois",
            "qc_stopped_early",
            "bad_focus",
            "bad_ypos",
            "laser_alignment_issue",
            "junk",
            "empty",
            "injected_air",
            "skipped_volume",
            "low_ypos",
            "extreme_ypos",
            "air_bubbles",
            "xpos_shift",
        ]
        + ["xpos shift"]
    ).any(axis=1)
    use = (
        (a["skip"] == 0)
        & (a.sample_type == "underway")
        & (a.trigger_selection == 3)
        & a.ml_analyzed.between(0.1, 5)
        & (a.n_images >= 10)
        & a.latitude.between(33, 46)
        & a.longitude.between(-78, -63)
        & ~bad
        & tags.eq("ecomon").any(axis=1)
    )
    a = a[use & a.img.dt.year.between(2018, 2023)].copy()
    t = towdata()
    t = t[
        t.cruise.isin(a.cruise)
        & t.tow.notna()
        & t.lat.between(33, 46)
        & t.lon.between(-78, -63)
        & (t.ZOO_GEAR == "6B3")
    ].copy()
    t = t.sort_values(["tow", "row"]).drop_duplicates(["cruise", "tow", "lat", "lon"])
    candidates = []
    for cruise, v in t.groupby("cruise"):
        z = a[a.cruise == cruise]
        for row in v.itertuples():
            mins = (z.img - row.tow).dt.total_seconds().to_numpy() / 60
            d = km(row.lat, row.lon, z.latitude.to_numpy(), z.longitude.to_numpy())
            for k in np.where((abs(mins) <= 60) & (d <= 5))[0]:
                candidates.append(
                    (
                        float(np.hypot(mins[k] / 60, d[k] / 5)),
                        row.row,
                        z.index[k],
                        mins[k],
                        d[k],
                    )
                )
    paired = []
    seen = set()
    bins = set()
    # Process the ship's stops in order. Once the one-hour matching window closes, no later station can displace a pair.
    order = dict(zip(t.row, range(len(t))))
    for score, row, which, mins, d in sorted(
        candidates, key=lambda r: (order[r[1]], r[0], r[2])
    ):
        z = a.loc[which]
        if row in seen or z.pid in bins:
            continue
        seen.add(row)
        bins.add(z.pid)
        paired.append(
            {
                "row": row,
                "pid": z.pid,
                "img": z.img,
                "ifcb": z.ifcb,
                "imglat": z.latitude,
                "imglon": z.longitude,
                "n": int(z.n_images),
                "ml": z.ml_analyzed,
                "minutes": mins,
                "km": d,
            }
        )
    return (
        t.merge(pd.DataFrame(paired), on="row", how="left", validate="one_to_one")
        .sort_values("tow")
        .reset_index(drop=True)
    )


if __name__ == "__main__":
    t = stations()
    t.to_csv("input/stations.csv", index=False)
    print(
        t.groupby("cruise").agg(
            tows=("tow", "size"),
            pairs=("pid", "count"),
            days=("DATE", "nunique"),
            n=("n", "sum"),
            dist=("km", "median"),
        )
    )
    print(t.groupby("cruise").tow.min().dt.date.to_dict())
    print("available", t.pid.count(), len(t))
    assert not t.duplicated(["cruise", "station"]).any()
