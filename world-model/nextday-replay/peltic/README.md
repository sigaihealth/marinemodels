# Next-day sampling with depth-matched Calanus scans

The third field test asks whether recently reviewed images change which two stations a vessel should sample tomorrow. The unit is a station visited on one UTC day. [DESIGN.md](DESIGN.md) records the primary protocol. [FOLLOWUP.md](FOLLOWUP.md) describes a timing sensitivity chosen after looking at the misses. The fresh unit for the primary analysis is PELTIC CEND 16/21. The 2022 restricted route and March 2023 split-fraction survey are supplemental.

This directory contains research methods and synthetic checks. It includes no source images, human reviewer identities, credentials, private models or active forecasts. Preserve source attribution and check provider terms before any redistribution. Run in a private directory.

## Measurement boundary

Cefas scanned preserved 80 µm ring-net catches ashore. An experienced taxonomist reviewed the image classes on EcoTaxa. Each paired scan and tow therefore shares a physical sample. The maximum CTD depth is the reported endpoint proxy. The EcoTaxa upper endpoint can be missing. Never infer a surface boundary or an organism's depth from it.

The outcome is the reported density of Calanus spp. from a different future tow. Its abundance estimate uses the same image enumeration process. This pilot does not test an independently counted future tow, species-specific finmarchicus detection or the availability of verified labels at sea. Clocked label availability is a separate control. The alternative assumes an onboard process with two-hour turnaround.

Two practical distinctions matter. The candidate menu uses the stations the crew actually visited, which assumes advance knowledge of a feasible list. Each counterfactual strategy uses images only from stops it would have selected itself. Earlier training surveys supply the full historical track. Survey year and station number do not enter the classifier. Historical physical conditions are reanalysis fields. The earlier US shelf emulator does not cover this region.

## Reproduction

Use Python 3.13, curl, Bash, sha256sum and the packages in requirements.txt. The original OOI numerical environment used NumPy 2.5.4, pandas 3.0.6 and scikit-learn 1.9.1. The Copernicus client requires an existing authenticated environment. Do not place account details in source, data or shell history. The Python programs use assertions to enforce the study design. Run with assertions enabled.

Copy the methods into a clean private directory. The live catalogs can change. An exact historical check should use a preserved snapshot. The fetcher checks the Cefas and PANGAEA files against their original digests. EcoTaxa records are mutable. A source change requires a new comparison and fresh checksums.

```sh
umask 077
python -m unittest -v test_replay.py
python pull.py
python stamps.py
python crops.py
python pair.py
python ocean_get.py
sha256sum DESIGN.md run.sh predict.py ocean.py input/*.csv > protocol.sha256
HOME="$PWD" bash run.sh
```

The acquisition step uses only public survey endpoints. It may take several minutes. It fetches object records for the validated Calanus lineage and all-object time and depth summaries including negative samples. Keep the local EcoTaxa cache private. The image check decodes and hashes each crop. The model uses validated object counts and exported measurements, with no raw-pixel model training.

For a stricter split, move only the protocol files, the three input CSVs and the ocean subset into the prediction directory. That is how the OOI test was run. Confirm the ranked outputs and receipt before moving any test catch fields to the scoring machine. The retrospective design permits earlier image observations from the same survey only after the cutoff rules are met. The prediction code never opens the answer key.

```sh
sha256sum -c ranks-receipt.sha256
python pair.py score
python score.py > score.log
sha256sum score.py answers.csv grade/* > grade.sha256
HOME="$PWD" bash twonights.sh
python validate.py
```

The shell wrappers also save exchange archives under HOME. The inline setting directs them into the study directory. With split machines, generate the answer key on the preparation machine after copying the verified receipt back, then transfer the answer key for grading. Run the final cross-checks on the machine with the raw files. The PS78 side check sums paired stages C4, C5, female and male for the finmarchicus/glacialis grouping across exact event, date, position and depth bounds. Several intervals come from each event.

## Reading the files

- `pair_audit.csv` explains each eligible or rejected source pair. The separate tracking table uses chronological bounds from both collection stamps, including samples with no Calanus objects.
- `input/menu.csv` contains only the station identifier, date, cruise and position. `input/scans.csv` contains potentially available evidence. `input/train.csv` holds the pre-2021 responses.
- `fields.csv` holds daily ocean predictions and the wet cell distances. The two-day ridge fit learns departures from persistence from the 2016–20 autumn daily grids.
- `ranks/history.csv` records previous sampled keys and selections for each route. `ranks/choices.csv` has probabilities or ranking scores without outcomes. The paired seed check always uses the same model settings.
- `grade/summary.csv`, `grade/days.csv`, `grade/stations.csv` and `grade/seed_check.csv` contain the graded decisions. A false stop is a selected station below the training threshold. Reachable hits sum the smaller of two and the number of dense stations on each date.
- `two-nights/` is the post hoc sensitivity. The script verifies identical ocean ranks across seeds. `crosscheck/` checks original stamps and catches, the repeat-site subset and the independent Arctic interval matches.

Do not treat repeated fits, depths or selected stops as independent replicated cruises. A zero-width paired block range with identical choices does not bound the effect on future voyages. Keep the OOI receipts authoritative when comparing across CPU platforms. In a separate local fit, one supplemental seed changed one pick in both arms on a spring day with no dense tow. All primary picks and hit differences were unchanged.

## Sources

- Almeida et al. (2025), [Cefas PELTIC abundance tables and survey lineage](https://doi.org/10.14466/CefasDataHub.161), holding 21495 and record sets 12914–12920. The 2018 geographic coordinates fail the regional latitude check.
- EcoTaxa projects [1596](https://ecotaxa.obs-vlfr.fr/prj/1596), [4382](https://ecotaxa.obs-vlfr.fr/prj/4382), [3841](https://ecotaxa.obs-vlfr.fr/prj/3841), [5259](https://ecotaxa.obs-vlfr.fr/prj/5259), [7313](https://ecotaxa.obs-vlfr.fr/prj/7313) and [9459](https://ecotaxa.obs-vlfr.fr/prj/9459). Project IDs identify surveys. The Calanus taxonomy query uses 80126 and descendants, with the observed genus identity checked in the export.
- [Copernicus Marine Service, Global Ocean Physics Reanalysis GLORYS12](https://data.marine.copernicus.eu/product/GLOBAL_MULTIYEAR_PHY_001_030/description). Derived fields contain modified Copernicus Marine Service information, 2016–2023.
- Cornils et al. (2022), [PS78 microscopy](https://doi.pangaea.de/10.1594/PANGAEA.943570) and [PS78 ZooScan](https://doi.pangaea.de/10.1594/PANGAEA.943571). Dolinkiewicz et al., [Fram Strait series](https://doi.pangaea.de/10.1594/PANGAEA.992948).
