"""Retrieve a separate Celtic Sea GLORYS subset. No station outcomes or user material."""

from pathlib import Path
import hashlib
import json
import time

import xarray as xr
import copernicusmarine as cm

root = Path("ocean")
root.mkdir(exist_ok=True)
BOX = dict(
    minimum_longitude=-8.0,
    maximum_longitude=-0.75,
    minimum_latitude=48.0,
    maximum_latitude=53.25,
)
spec = {
    "static": dict(
        dataset_id="cmems_mod_glo_phy_my_0.083deg_static",
        dataset_part="bathy",
        variables=["deptho"],
    )
}
for y in [2021, 2019, 2020, 2017, 2018, 2022, 2023, 2016]:
    spec[str(y)] = dict(
        dataset_id="cmems_mod_glo_phy_my_0.083deg_P1D-m",
        variables=["thetao", "so", "uo", "vo", "zos", "mlotst", "bottomT"],
        minimum_depth=0,
        maximum_depth=1,
        start_datetime=str(y) + ("-03-08" if y == 2023 else "-09-20"),
        end_datetime=str(y) + ("-03-19" if y == 2023 else "-11-15"),
    )


def check(path, params):
    with xr.open_dataset(path) as ds:
        assert set(params["variables"]) <= set(ds.data_vars)
        assert ds.sizes["latitude"] >= 60 and ds.sizes["longitude"] >= 84
        if "time" in ds.dims:
            assert ds.sizes["time"] >= 11 and ds.sizes["depth"] == 1
        return {
            **params,
            **BOX,
            "size": path.stat().st_size,
            "dims": dict(ds.sizes),
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        }


done = {}
for key, params in spec.items():
    path = root / (key + ".nc")
    for n in range(2):
        try:
            if not path.exists():
                tmp = root / ("part-" + key + ".nc")
                cm.subset(
                    **params,
                    **BOX,
                    output_directory=str(root),
                    output_filename=tmp.name,
                    overwrite=True,
                    coordinates_selection_method="inside",
                )
                check(tmp, params)
                tmp.rename(path)
            done[key] = check(path, params)
            print("verified", key, done[key]["size"], flush=True)
            (root / "catalog.json").write_text(json.dumps(done, indent=2))
            break
        except Exception as exc:
            print(
                "incomplete",
                key,
                type(exc).__name__,
                str(exc).splitlines()[0][:115],
                flush=True,
            )
            if n == 1 or "Credential" in type(exc).__name__:
                raise
            time.sleep(4)
print("Ocean subset complete", len(done), flush=True)
