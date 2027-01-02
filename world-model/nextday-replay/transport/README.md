# Carrying yesterday’s camera samples with forecast currents

This follow-up to the [station replay](../README.md) asks whether moving older surface measurements changes which two stations a crew would choose tomorrow. The [design](DESIGN.md) fixes the clock, the comparison groups and the measurements. This directory contains methods and synthetic tests. Recorded forecasts, grants of data access, model weights and study results stay separate.

## What is compared

- Ocean uses the archived shelf forecast and station context. Stationary adds local image features at acquisition positions.
- Forward applies surface transport before both fitting and prediction. ForwardOnly keeps the stationary fit and moves observations only at inference. Reverse fits and predicts with the velocity signs reversed. The latter two help distinguish a directional signal from sensitivity to fitting.
- All groups see the same candidate locations, taken from the realized itinerary. The target is the *Calanus finmarchicus* concentration in the net. A particle in a surface microscope image need not be a copepod. Neither target tow time nor target image measurements enter the ranker. We cannot reconstruct the ship’s planned route or real-time delivery delays.
- The earlier EcoMon outcomes were already known. The extra transects are separate cruises with some overlapping years. Paired and Underway use the same transect observations twice with different histories. Never pool those rows as independent tows. Report three-candidate days separately.
- The 2024–26 optical check targets the median log of one plus image regions per mL, on a fixed grid. It asks whether drift helps locate dense particle observations. Keep its hits separate from net hits.

## Check an archived run

Use Python 3.11 or newer with a time-zone database and assertions enabled. The independent audit uses only the standard library. Point TOOLS at this folder, STUDY at the extracted field-review package, and RAW at the source directory. The packet includes the two OOI receipts and a frozen source snapshot for private verification. The second command scores a 335 µm unstaged file against the two reserved dates. Missing, duplicate, mistimed or flagged observations leave the entire day unscored. Never fill a missing animal record with zero.

```sh
python "$TOOLS/verify_drift.py" "$STUDY/graded" "$RAW" "$RAW/ecomon.csv"
python "$TOOLS/score_pending.py" "$STUDY/graded" "$RAW/nets.csv"
```

The audit reads the pre-score checksums and orders the prediction records independently. It reconstructs each target from the NOAA or NES-LTER counts, checks the time windows and reconstructs optical cell measurements from individual acquisition IDs. It does not rerun the neural forecast. To grade a later release, pass a new unstaged table only to score_pending.py and preserve the original source directory.

## Refit using the archived velocity fields

Use Python 3.13 with NumPy 2.5.4, pandas 3.0.6 and scikit-learn 1.9.1. Use a new directory for each run. EARLIER must refer to the earlier replay directory with its original output lock and features. GRID is the original flow/current.npz from OOI. The local forecast export adapter is retained for its checksum only. There is no need to run it for this replay.

```sh
(cd "$TOOLS" && python -B -m unittest test_drift test_pending)
mkdir refit && cd refit
cp "$TOOLS"/{predict,transport,score_drift,make_survey}.py "$TOOLS/DESIGN.md" .
cp "$STUDY/graded/export_fields.py" .
cp -R "$STUDY/graded/flow" "$STUDY/graded/sources" .
cp "$GRID" flow/current.npz
mkdir withheld
move_to=withheld/optical_targets.csv
mv sources/optical_targets.csv "$move_to"
export EARLIER
python -B predict.py
# Preserve predictions/lock.json before introducing the outcomes.
cp "$RAW/nets.csv" sources/
mv "$move_to" sources/optical_targets.csv
python -B score_drift.py
```

The grid covers daily east and north surface velocities in m/s at 0.49 m. Its three fields are centered at 12 UTC on D−2, D−1 and D. The older physical input cache lacks a raw-data fingerprint. Keep the original batch membership and ordering for GPU regeneration. Floating point changes may shift close ranks. A failed baseline match should stop the primary analysis. CROSS_PLATFORM_CHECK=1 permits a labeled sensitivity run with the archived baseline ranks. Never choose a seed using the test cruises.

## Building independent routes

In another clean directory populate sources/ with the three recorded inputs below. Their SHA-256 values are pinned in make_survey.py. Run the scripts in order. The image summary download uses curl and a throttled cache. The metadata export changes over time. For a new snapshot, start a new evaluation with its own cutoffs and digests. Do not silently replace historical files.

```sh
python "$TOOLS/make_survey.py"
python "$TOOLS/get_features.py"
python "$TOOLS/optics.py"
python "$TOOLS/pending_routes.py"
```

Use only rows with two good quality flags and consistent timestamps. Pair at most one distinct camera bin per tow from the same cruise, within 5 km and 60 minutes. The file screen.csv includes rejected and unpaired records for audit. Only observations before 18:00 Eastern on the prior day can inform the next decision. The external paired variant uses a closed tow window. The underway variant selects an instrument from earlier availability. A missing history keeps the ocean choices.

## Data credit

- NOAA NEFSC [EcoMon](https://www.fisheries.noaa.gov/inport/item/9286) and WHOI [broadscale IFCB](https://ifcb-data.whoi.edu/timeline?dataset=NESLTER_broadscale) follow the [previous source notes](../README.md).
- Cabanelas, Llopiz, Richardson, Walsh and Sosik. [NES-LTER zooplankton abundance, version 2](https://doi.org/10.6073/pasta/15ef526d7e6c92ba551d31327625654c). Save the 335 µm unstaged per-100-m³ CSV as nets.csv. Divide by 100 for individuals per m³.
- Cabanelas, Ferguson, Llopiz and Sato. [NES-LTER tow metadata, version 2](https://doi.org/10.6073/pasta/8ff3d6baebd5e10cf59c527da0081e4b). Save the tow metadata CSV as tows.csv. The abundance table uses [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The tow metadata uses [CC0](https://creativecommons.org/publicdomain/zero/1.0/). We filter, pair and rescale records.
- Heidi Sosik and colleagues, WHOI [NES-LTER transect IFCB](https://ifcb-data.whoi.edu/timeline?dataset=NESLTER_transect). Save the [instrument metadata](https://ifcb-data.whoi.edu/api/export_metadata/NESLTER_transect) as transect.csv. Image feature tables retain their original attribution and usage terms.

## Additional depth coverage check

After the main comparison, we screened the shared cruise identifiers in [Carin Ashjian’s VPR data](https://www.bco-dmo.org/dataset/2331) and [Edward Durbin’s MOCNESS records](https://www.bco-dmo.org/dataset/2333), U.S. GLOBEC Georges Bank, distributed through BCO-DMO. These data never enter the shelf scores.

Run `python "$TOOLS/screen_depth.py"` separately. The script retrieves the relevant columns for EN259 and EN262, captures the URLs and file digests, and tests how many net events contain any numerical target counts. A possible pairing requires a video record within 5 km of the reported tow position during the tow or within an hour of either end. This is an initial screen before checking depth overlap. It also counts target stations per local day and records the distance to any prior video within the forecast window. Video identifies Calanus at genus level. The net target is species-specific. Empty taxon fields do not establish absence.
