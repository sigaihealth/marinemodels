"""Retrieve the specific PELTIC and Fram Strait sources used in the replay."""

import hashlib
from pathlib import Path
from eco import fetch, get, ids

years = {2017: 1596, 2019: 4382, 2020: 3841, 2021: 5259, 2022: 7313, 2023: 9459}
FIELDS = (
    "obj.objid,obj.classif_id,obj.classif_qual,obj.classif_who,obj.classif_when,"
    "obj.objdate,obj.objtime,obj.depth_min,obj.depth_max,obj.latitude,obj.longitude,"
    "img.file_name,fre.area,fre.major,fre.minor"
)


def download():
    for manifest in ["cefas.sha256", "pangaea.sha256"]:
        for row in Path(__file__).with_name(manifest).read_text().splitlines():
            fp, name = row.split()
            number = int(Path(name).stem)
            if manifest.startswith("cefas"):
                url = f"https://data-api.cefas.co.uk/api/export/{12914 + number - 2017}?format=csv"
            else:
                url = f"https://doi.pangaea.de/10.1594/PANGAEA.{number}?format=textfile"
            raw = fetch(name, url)
            if hashlib.sha256(raw).hexdigest() != fp:
                raise ValueError(
                    f"Source changed. Inspect {name} and record a new snapshot before using it."
                )
    for y, i in years.items():
        samples = get(f"s{i}", f"samples/search?project_ids={i}&id_pattern=%2A")
        records = get(
            f"v{i}",
            f"object_set/{i}/query",
            dict(fields=FIELDS, statusfilter="V", taxo="80126", taxochild="Y"),
        )
        assert records["total_ids"] == len(records["details"])
        sample_ids = [s["sampleid"] for s in samples]
        totals = get(f"tot{i}", "sample_set/taxo_stats?sample_ids=" + ids(sample_ids))
        assert sorted(sample_ids) == sorted(t["sample_id"] for t in totals)
        for k in sample_ids:
            item = get(f"st{k}", f"sample/{k}")
            assert item["sampleid"] == k and item["projid"] == i
        print(y, len(samples), len(records["details"]), flush=True)


if __name__ == "__main__":
    download()
