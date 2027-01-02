"""Track stamps on all reviewed objects including samples with zero Calanus."""

from pull import years
from eco import get, batch, ids
import time


def stamps(project):
    samples = get("s" + str(project), "")
    count = 0
    for n, group in enumerate(batch(sorted(s["sampleid"] for s in samples), 10)):
        result = get(
            f"clocks{project}_{n}",
            f"object_set/{project}/query",
            dict(
                fields="obj.objdate,obj.objtime,obj.depth_max,obj.latitude,obj.longitude,obj.classif_when,obj.classif_id",
                statusfilter="V",
                samples=ids(group),
            ),
        )
        assert set(result["sample_ids"]) <= set(group) and result["total_ids"] == len(
            result["details"]
        )
        count += len(result["details"])
        time.sleep(0.22)
    assert count == sum(t["nb_validated"] for t in get("tot" + str(project), ""))
    print(project, count, flush=True)


if __name__ == "__main__":
    for y in [2021, 2022, 2023, 2019, 2020]:
        stamps(years[y])
