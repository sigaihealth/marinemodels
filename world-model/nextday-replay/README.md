# Next-day plankton sampling on the Northeast US shelf

The [field proposal](https://ocean.sig.ai/forecasting-life.html#vision) asks whether recent images can help a crew find more dense plankton patches with the same number of stops. This historical replay uses a surface Imaging FlowCytobot (IFCB) and independent bongo nets. It tests whether particle concentration, size and shape carry predictive information about *Calanus finmarchicus*. A direct test of PlankScope detections of the target copepod remains open.

The [fixed evaluation plan](PLAN.md) defines the time boundary, target, held-out cruises, models and two daily picks. Each stop is a proxy for a patch. A crew may visit the same water mass twice. Realized positions stand in for a list of planned stations. These are retrospective decisions within the sampled route. There is no evidence about unvisited positions or real-time data latency.

## How to reproduce a score

The research archive includes the forecasts, extracted image measurements, checksummed inputs, saved predictions, code, logs and SHA-256 checksums. It stays outside this public methods directory. Obtain the NOAA input separately. The original shelf weights, physical input cache and PlankScope service are not part of this package. The audit of a saved run uses standard Python 3.11 or later with a time-zone database.

Use a new working directory. Set `TOOLS` to this directory in the checkout and `RUN` to the directory where you extracted the original research archive, containing `output/lock.json` and `input/stations.csv`. Leave that archive intact.

```sh
curl --fail --location --output ecomon.csv \
  https://www.ncei.noaa.gov/data/oceans/archive/arc0143/0187513/4.4/data/0-data/EcoMon_Plankton_Data_v3_10.csv
python "$TOOLS/audit_receipt.py" "$RUN" ecomon.csv check-days.csv Matched-stations.csv
```

The audit verifies the pre-score hashes, candidate sets, time boundaries, eligible image histories, rank order and raw net concentrations. It independently recounts all seven models. The two optional CSV outputs summarize each decision day and link each pair to its image record. The latter has measured outcomes and is for inspection after scoring only. Keep assertions enabled.

## How to refit with the recorded forecasts

The OOI station model used Python 3.13, pandas 3.0.6, NumPy 2.5.4 and scikit-learn 1.9.1. A fresh fit may change near-ties across platforms. Use saved rankings for the original decisions.

```sh
mkdir -p refit/input refit/output
cp ecomon.csv refit/input/
cp "$RUN"/input/stations.csv "$RUN"/input/features.csv refit/input/
cp "$RUN"/output/ocean.csv "$RUN"/output/emulator.json refit/output/
cp "$TOOLS"/*.py "$TOOLS"/PLAN.md refit/
cd refit
python -m unittest test_replay
python validate.py
python rank.py
python score.py
python audit_receipt.py
```

The portable version checks the alignment of the image IDs with the recorded stations and records the emulator metadata digest in place of the OOI-specific adapter. The source archive preserves the exact adapter and earlier code. The forecast file includes the issue day, completed initial day, wet-cell offset, seven ocean variables, an unchanged-water reference and location information. Initial conditions come from retrospective GLORYS and ERA5 analyses. The legacy cache has no source fingerprint. The run preserves the model and forecast digests. [Shelf emulator notes](../shelf-emulator/README.md) describe the regional research program.

`validate.py` removes later observations and checks the feature vectors for every decision, including the autumn clock change. `rank.py` writes the ranking table without catch fields and locks its hash before scoring. `score.py` checks that lock, joins the held-out NOAA measurements and saves daily picks, exchanges, controls and a within-cruise three-day block bootstrap. This interval conditions on three cruises. It cannot measure between-cruise uncertainty for a new voyage.

## How to rebuild pairs from the original archives

The pairing and feature extraction steps work without the shelf model. Run these in a separate empty working directory with `curl`, pandas and NumPy. Create an `input/` directory and copy `ecomon.csv` into it first.

```sh
curl --fail --location --output input/broad.csv \
  https://ifcb-data.whoi.edu/api/export_metadata/NESLTER_broadscale
python "$TOOLS/pairs.py"
python "$TOOLS/image_features.py"
```

WHOI updates the metadata export. If its digest changes, record a new input version and check the pair identities before comparing runs. Extraction downloads many feature tables. It caches one summary and source digest per acquisition and checks the recorded image count. Particle diameter is in pixels. A multi-blob region need not be a colony. Particle counts include nonliving material. No class scores or manual image reviews are required.

Two optional post-score checks remain separate from the original plan. Run `python seed_check.py` in the refit directory to compare every additional paired fit using seeds 402 through 431. Run `python support_check.py --metadata /path/to/frozen/broad.csv` with the same metadata snapshot as the recorded forecast. This measures the distance to earlier paired samples and to qualifying underway samples, including samples between net tows. It only uses positions and metadata. Neither check selects a new model.

## Data credits and original input digests

- NOAA Northeast Fisheries Science Center, [EcoMon plankton data](https://www.fisheries.noaa.gov/inport/item/9286), [NCEI 0187513 archive v4.4](https://www.ncei.noaa.gov/data/oceans/archive/arc0143/0187513/4.4/data/0-data/), table v3.10 through 2023. Divide `CALFIN_100M3` by 100 for animals per cubic meter. Timestamps are GMT. The SHA-256 digest is `d4890fd5b2210bd9b6729041ba84c3f8912202a0c654ea7d99e0b94474916bac`.
- Heidi M. Sosik and colleagues, Woods Hole Oceanographic Institution, [NES-LTER broadscale IFCB](https://ifcb-data.whoi.edu/timeline?dataset=NESLTER_broadscale). The metadata SHA-256 digest is `3f979ef4385288dd1ccce8be0a78260bfb63494c6e4020af0b5cd5a71818f355`. Consult the source for current attribution and data-use terms.
- SIG.AI regional [shelf emulator](https://ocean.sig.ai/world-model.html#shelf-emulator). Recorded forecast SHA-256 digest `c016a524381f235e992ae626b414e32d732c63e782ad8f32b32827f9c8db61ff`.

The data providers retain their respective rights. This directory contains methods and synthetic tests only.
