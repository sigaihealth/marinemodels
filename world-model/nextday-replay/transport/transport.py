"""Passively transport image locations with the surface forecast available at issue."""

from pathlib import Path
import numpy as np
import pandas as pd

from make_survey import TZ, distance

R = 6_371_000.0
M_PER_DEGREE = R * np.pi / 180


def sample(grid, day, y, x, t):
    """Interpolate east and north velocity (m/s) in space and time. Require a wet stencil."""
    lat, lon = grid["lat"], grid["lon"]
    inside = (lat[0] <= y) & (y <= lat[-1]) & (lon[0] <= x) & (x <= lon[-1])
    j = np.clip(np.searchsorted(lat, y, side="right") - 1, 0, len(lat) - 2)
    i = np.clip(np.searchsorted(lon, x, side="right") - 1, 0, len(lon) - 2)
    fy = (y - lat[j]) / (lat[j + 1] - lat[j])
    fx = (x - lon[i]) / (lon[i + 1] - lon[i])
    h = np.clip(t / 24.0, 0.0, 2.0)
    k = np.minimum(h.astype(int), 1)
    ft = h - k
    v = np.zeros((len(x), 2), dtype=float)
    ok = inside.copy()
    for a, b, w in [
        (0, 0, (1 - fy) * (1 - fx)),
        (1, 0, fy * (1 - fx)),
        (0, 1, (1 - fy) * fx),
        (1, 1, fy * fx),
    ]:
        ok &= grid["wet"][j + a, i + b]
        u0 = grid["uv"][day, k, :, j + a, i + b]
        u1 = grid["uv"][day, k + 1, :, j + a, i + b]
        v += w[:, None] * (u0 * (1 - ft[:, None]) + u1 * ft[:, None])
    ok &= np.isfinite(v).all(axis=1)
    v[~ok] = 0.0
    return v[:, 1] / M_PER_DEGREE, v[:, 0] / (M_PER_DEGREE * np.cos(np.radians(y))), ok


def integrate(grid, day, lat, lon, start, end, direction=1):
    """Second-order midpoint in geographic coordinates. Revert the entire path on failure."""
    assert direction in (-1, 0, 1)
    y = np.asarray(lat, dtype=float).copy()
    x = np.asarray(lon, dtype=float).copy()
    count = np.ceil(end - start).astype(int)
    assert count.min() >= 1 and count.max() <= 56
    dt = (end - start) / count
    ok = np.ones(len(lat), bool)
    for j in range(count.max()):
        ix = np.flatnonzero(ok & (count > j))
        if not len(ix):
            break
        d = day[ix]
        t = start[ix] + dt[ix] * j
        step = dt[ix] * 3600 * direction
        dy, dx, s = sample(grid, d, y[ix], x[ix], t)
        cy, cx, m = sample(
            grid, d, y[ix] + 0.5 * step * dy, x[ix] + 0.5 * step * dx, t + 0.5 * dt[ix]
        )
        y[ix] += cy * step
        x[ix] += cx * step
        ok[ix] &= s & m
    ok &= sample(grid, day, y, x, end)[2]
    y[~ok] = lat[~ok]
    x[~ok] = lon[~ok]
    return y, x, ok


def run_drift(h, folder=Path("flow")):
    with np.load(folder / "current.npz", allow_pickle=False) as compressed:
        g = {k: compressed[k] for k in compressed.files}
    ix = pd.Index(g["days"]).get_indexer(h.date)
    assert min(ix) >= 0
    day = pd.to_datetime(h.date)
    start = (day - pd.Timedelta(hours=36)).dt.tz_localize("UTC")
    target = (day + pd.Timedelta(hours=12)).dt.tz_localize(TZ).dt.tz_convert("UTC")
    issue = (day - pd.Timedelta(hours=6)).dt.tz_localize(TZ).dt.tz_convert("UTC")
    assert issue.eq(h.issue).all()
    assert (issue - h.img).between(pd.Timedelta(hours=1), pd.Timedelta(hours=36)).all()
    assert ((start + pd.Timedelta(hours=12)) < issue).all()
    first = ((h.img - start).dt.total_seconds() / 3600).to_numpy()
    last = ((target - start).dt.total_seconds() / 3600).to_numpy()
    lat = h.imglat.to_numpy()
    lon = h.imglon.to_numpy()
    result = h.copy()
    result["noon"] = target
    result["elapsed_h"] = last - first
    for name, direction in [("forward", 1), ("reverse", -1)]:
        y, x, ok = integrate(g, ix, lat, lon, first, last, direction)
        result[name + "_lat"] = y
        result[name + "_lon"] = x
        result[name + "_ok"] = ok
        result[name + "_km"] = distance(lat, lon, y, x)
    return result


def weighted(g, h, mode, columns):
    """Return the local mean and its contrast with the same time-weighted track."""
    assert len(h) >= 2 and h.pid.is_unique
    a, b = (
        ("imglat", "imglon") if mode == "stationary" else (mode + "_lat", mode + "_lon")
    )
    d = distance(
        g.lat.to_numpy()[:, None],
        g.lon.to_numpy()[:, None],
        h[a].to_numpy()[None, :],
        h[b].to_numpy()[None, :],
    )
    lag = (h.issue - h.img).dt.total_seconds().to_numpy() / 3600
    assert lag.min() >= 1 and lag.max() <= 36
    decay = np.exp(-lag / 18.0)
    w = np.exp(-d / 50.0) * decay
    w /= w.sum(axis=1, keepdims=True)
    matrix = np.vstack([w, w - decay[None, :] / decay.sum()])
    values = h[columns].to_numpy(float)
    return np.hstack(np.split(matrix @ values, 2)), d.min(axis=1)
