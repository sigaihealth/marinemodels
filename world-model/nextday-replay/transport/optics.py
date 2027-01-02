"""Routes and detection histories for an independent same-instrument check."""

import numpy as np
import pandas as pd
from make_survey import TZ, history, load


def optical_design(a):
    a = a[a.img.dt.year.between(2024, 2026)].copy()
    a["date"] = a.img.dt.tz_convert(TZ).dt.strftime("%Y-%m-%d")
    a["iy"] = np.floor(a.imglat * 10).astype(int)
    a["ix"] = np.floor(a.imglon * 8).astype(int)
    cells = []
    h = []
    truth = []
    for (cr, date), g in a.groupby(["cruise", "date"]):
        now = (
            (pd.Timestamp(date) - pd.Timedelta(hours=6))
            .tz_localize(TZ)
            .tz_convert("UTC")
        )
        p = history(a, cr, now)
        if len(p) < 2:
            continue
        assert p.img.max() < now and p.ifcb.nunique() == 1
        b = g[g.ifcb == p.ifcb.iloc[0]].copy()
        b = b[b.groupby(["iy", "ix"]).pid.transform("size") >= 2]
        if b.groupby(["iy", "ix"]).ngroups < 4:
            continue
        assert set(b.pid).isdisjoint(p.pid)
        h.append(
            p[["cruise", "img", "ifcb", "pid", "imglat", "imglon", "n", "ml"]].assign(
                date=date, issue=now, source="Optical"
            )
        )
        for (i, j), t in b.groupby(["iy", "ix"]):
            cid = f"{cr}_{date}_{i}_{j}"
            cells.append(
                dict(
                    cruise=cr,
                    date=date,
                    issue=now,
                    id=cid,
                    ifcb=p.ifcb.iloc[0],
                    lat=(i + 0.5) / 10,
                    lon=(j + 0.5) / 8,
                )
            )
            truth.append(
                dict(
                    id=cid,
                    n_bins=len(t),
                    observed=float(np.median(np.log1p(t.n / t.ml))),
                    pids=" ".join(t.pid),
                )
            )
    return pd.DataFrame(cells), pd.concat(h, ignore_index=True), pd.DataFrame(truth)


if __name__ == "__main__":
    _, a = load()
    c, h, t = optical_design(a)
    c.to_csv("sources/optical_candidates.csv", index=False)
    h.to_csv("sources/optical_history.csv", index=False)
    t.to_csv("sources/optical_targets.csv", index=False)
    print(
        "Optical cells, days, cruises, samples",
        len(c),
        c.date.nunique(),
        c.cruise.nunique(),
        len(h),
    )
    print(c.groupby("cruise").date.nunique().to_dict())
