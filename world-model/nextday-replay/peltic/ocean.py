"""Reconstruct two-day forecasts from completed GLORYS days in the Celtic Sea."""

from pathlib import Path
from hashlib import sha256
import json
import numpy as np
import pandas as pd
import xarray as xr

ROOT = Path("ocean")
FIELDS = ["thetao", "so", "uo", "vo", "bottomT", "mlotst", "zos"]


def dist(y, x, lat, lon):
    a = (
        np.sin(np.deg2rad(y - lat) * 0.5) ** 2
        + np.cos(np.deg2rad(y))
        * np.cos(np.deg2rad(lat))
        * np.sin(np.deg2rad(x - lon) * 0.5) ** 2
    )
    return 12742 * np.arcsin(np.sqrt(a))


def features(now, before, xy, phase):
    return np.column_stack(
        (now, now - before, xy, np.broadcast_to(phase, (len(now), 2)))
    )


def reconstruct():
    cat = json.loads((ROOT / "catalog.json").read_text())
    assert set(cat) == set(["static"] + list(map(str, range(2016, 2024))))
    for name, ref in cat.items():
        assert sha256((ROOT / (name + ".nc")).read_bytes()).hexdigest() == ref["sha256"]
    with xr.open_dataset(ROOT / "static.nc") as static:
        x, y = np.meshgrid(static.longitude.values, static.latitude.values)
        loc = np.column_stack(
            [y.ravel(), x.ravel(), static.deptho.values.ravel()]
        ).astype(float)
    menu = pd.read_csv("input/menu.csv")
    coef = None
    records = []
    rows = 0
    for year in range(2016, 2024):
        with xr.open_dataset(ROOT / f"{year}.nc") as ds:
            assert np.array_equal(ds.longitude.values, x[0]) and np.array_equal(
                ds.latitude.values, y[:, 0]
            )
            assert np.all(np.diff(ds.time.values) == np.timedelta64(1, "D"))
            a = np.stack(
                [ds[k].values.reshape(len(ds.time), -1) for k in FIELDS], axis=-1
            ).astype(float)
            dates = pd.DatetimeIndex(ds.time.values)
        angle = dates.day_of_year.to_numpy() * 2 * np.pi / 365.25
        phases = np.column_stack([np.sin(angle), np.cos(angle)])
        if year <= 2020:
            for t in range(3, len(dates)):
                f = features(a[t - 2], a[t - 3], loc, phases[t])
                joint = np.column_stack([f, a[t] - a[t - 2], np.ones(len(f))])
                joint = joint[np.isfinite(joint).all(axis=1)]
                if coef is None:
                    coef = np.zeros((joint.shape[1],) * 2)
                coef += joint.T @ joint
                rows += len(joint)
        else:
            for day in menu[menu.year == year].day.unique():
                t = dates.get_loc(pd.Timestamp(day))
                assert t >= 3
                f = features(a[t - 2], a[t - 3], loc, phases[t])
                good = np.isfinite(f).all(axis=1)
                assert good.any()
                for r in menu[menu.day == day].itertuples():
                    ds = dist(r.lat, r.lon, loc[:, 0], loc[:, 1])
                    ind = np.argmin(np.where(good, ds, np.inf))
                    records.append((r.key, day, dates[t - 2].date(), ds[ind], f[ind]))
        if year == 2020:
            p = f.shape[1]
            avg = coef[-1, :-1] / rows
            cov = coef[:-1, :-1] / rows - np.outer(avg, avg)
            scale = np.sqrt(cov.diagonal()[:p])
            w = np.linalg.solve(cov[:p, :p] + np.diag(scale**2) * 0.001, cov[:p, p:])
            bias = avg[p:] - avg[:p] @ w
            np.savez(
                "ridge.npz",
                w=w,
                bias=bias,
                training_cells=rows,
                train_end=str(dates[-1].date()),
            )
            print(
                "Ocean ridge trained to",
                dates[-1].date(),
                rows,
                "cell days",
                flush=True,
            )
    # Predict historical tow features with the same pre-2021 physical fit.
    for year in sorted(menu[menu.year <= 2020].year.unique()):
        with xr.open_dataset(ROOT / f"{year}.nc") as ds:
            dates = pd.DatetimeIndex(ds.time.values)
            a = np.stack(
                [ds[k].values.reshape(len(ds.time), -1) for k in FIELDS], axis=-1
            ).astype(float)
        for day in menu[menu.year == year].day.unique():
            t = dates.get_loc(pd.Timestamp(day))
            assert t >= 3
            angle = dates[t].day_of_year * 2 * np.pi / 365.25
            f = features(a[t - 2], a[t - 3], loc, [np.sin(angle), np.cos(angle)])
            good = np.isfinite(f).all(axis=1)
            assert good.any()
            for r in menu[menu.day == day].itertuples():
                d = dist(r.lat, r.lon, loc[:, 0], loc[:, 1])
                idx = np.argmin(np.where(good, d, np.inf))
                records.append((r.key, day, dates[t - 2].date(), d[idx], f[idx]))
    export = []
    for key, day, init, offset, f in records:
        assert pd.Timestamp(day) - pd.Timestamp(init) == pd.Timedelta(days=2)
        pred = f[:7] + bias + f @ w
        export.append([key, str(init), offset, *f[-5:], *pred, *f[:7]])
    df = pd.DataFrame(
        export,
        columns=["key", "init", "km", "cell_lat", "cell_lon", "bathy", "sin", "cos"]
        + FIELDS
        + ["initial_" + k for k in FIELDS],
    )
    assert df.key.is_unique and len(df) == len(menu) and not df.isna().any().any()
    print(
        "Wet cells",
        len(df),
        "beyond 20km",
        sum(df.km > 20),
        "max km",
        round(df.km.max(), 2),
        flush=True,
    )
    df.sort_values("key").to_csv("fields.csv", index=False, float_format="%.9f")


if __name__ == "__main__":
    reconstruct()
