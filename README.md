# Marine Models

[Review the ROV transect trial](https://ocean.sig.ai/visual-transect.html) or [reproduce the Qwen, Ecotype and SAM 2 comparison](transect/README.md).

Marine Models explores how open ocean observations can support local models and digital twins. The first pilot replays Winter Storm Gianna at OOI's Pioneer Mid-Atlantic Bight Central Surface Mooring (`CP10CNSM`) off North Carolina. The [research brief](docs/ocean_digital_twin_research.md) covers five model ideas, complementary datasets, and the validation questions each project would need to answer.

The [SIG.AI Ocean platform](https://ocean.sig.ai/) offers scientific task workspaces, model trials and research contributions. The [Pioneer storm study](https://ocean.sig.ai/pioneer-storm.html) is the first use case. See the [Pioneer evaluation plan](docs/pioneer_roadmap.md) and the [collaboration and compute design](docs/research_collaboration.md).

| Workspace | What runs or opens |
| --- | --- |
| [Ocean world model](https://ocean.sig.ai/world-model.html) | Explore environmental conditions, marine life and the processes that link them, with observations from the Pioneer and MBARI studies, and the Northeast US shelf emulator's skill out to 90 days. [Emulator results](docs/shelf_emulator_skill.md) |
| [Whale habitat study](https://ocean.sig.ai/whale-habitat.html) | Habitat models for right, humpback, fin, sei and minke whales from NOAA's aerial surveys, a test of the right whale's 2010 shift, and habitat outlooks from the shelf emulator. [Full results](docs/whale_habitat_study.md) |
| [Axial Seamount study](https://ocean.sig.ai/axial-seamount.html) | Earthquake location, fin whale calls and slow uplift from the OOI cabled array at Axial Seamount: a brain-model pretraining recipe compared with five other approaches on the same held-out earthquakes. |
| [Waves off Oregon and Washington](https://ocean.sig.ai/waves.html) | Wave height, period and power for 2012–2025 from a buoy-corrected reanalysis, and wave forecasts from 3 hours to 6 months ahead, each scored on data the method had not seen. |
| [Three-day wave forecast](https://ocean.sig.ai/wave-forecast.html) | Experimental. NOAA's wave forecast at 13 Northeast Pacific buoys corrected with what the buoys have just measured, with the error to expect and the scores of the issued forecasts. |
| [Razor clam closures study](https://ocean.sig.ai/razor-clams.html) | How long a Washington razor clam beach stays closed for domoic acid: a model fitted to 7,143 state toxin tests since 1991, scored on years it had not seen, with a research forecast for Long Beach. Not an official status. |
| [Ocean stories](https://ocean.sig.ai/ocean-stories.html) | Eleven photo-led stories for a general audience: right whales, fish that follow their temperature and fish that stay put, lobsters, fish stocks, salmon, a plankton bloom, a winter storm, the sea floor's memory, choosing a site for wave power, and how long a razor clam beach stays closed for toxin. Each separates the data, our model's output and a labelled hypothesis with its next test, illustrated by a clearly labelled AI image (the razor clam story uses photographs only). |
| [Plankton lab](https://ocean.sig.ai/plankton-lab.html) | Try the WHOI or morphology model in your browser. Compare WHOI, MobileNetV3 and PML image/text rankings on OOI JupyterHub. [Methods, training and validation](docs/plankton_training_lab.md) |
| [SIG.AI Plankton Classifier](https://ocean.sig.ai/sigai-plankton.html) | Send a single microscope crop for private server-side inference and inspect three suggestions across 101 categories. |
| [SIG.AI IFCB Classifier](https://ocean.sig.ai/ifcb-classifier.html) | Classify an IFCB image on SIG.AI's server with the 168-class classifier (version 9.1), and read its model card and test results. Researchers can request the weights from ocean@sig.ai. [Full results and training collections](docs/ifcb_classifier_v9.md) |
| [PlankScope integration](https://ocean.sig.ai/plankscope.html) | Pairs a local PlankScope prediction export with WHOI's public pilot or a local WHOI file by image checksum. |
| [Satellite ocean color](https://ocean.sig.ai/try-ocean-color.html) | Runs NASA's published MODIS OC3M band-ratio calculation with editable reflectance inputs. |
| [Ocean physics](https://ocean.sig.ai/try-forecast.html) | Explores two archived GLONET forecast runs with matched GLO12 persistence at three sites and three depths. |
| [Model workspace](https://ocean.sig.ai/model-catalog.html) | Nine task lanes with model and benchmark records, scoped licenses, compute evidence, evaluation protocols and a sortable workbook. |
| [Agent access](mcp/README.md) | Search the workspace, read storm observations and scores, compare archived forecast series, read the whale habitat study and the shelf emulator's skill, estimate chlorophyll and run the hosted classifiers through MCP. |
| [Research contributions](https://ocean.sig.ai/collaborate.html) | Public, opt-in research links, replication requests and corrections via a structured GitHub issue. |

The public site is served from `site/`. Run `python3 -m http.server 8000 --directory site` and open `http://localhost:8000` to preview it. Task definitions and model records live in `site/assets/model-catalog.json`. The browser-only plankton trials process images locally. The SIG.AI classifiers run on the server. With the uploader's agreement, SIG.AI keeps each uploaded image to train and evaluate its models, and deletes it on request ([data and privacy](https://ocean.sig.ai/data-and-privacy.html#uploads)). OOI GPU batch execution is a proposed backend for authorized research jobs.

The site navigation groups the [world model](https://ocean.sig.ai/world-model.html), model workspace, plankton lab, [field studies](https://ocean.sig.ai/field-studies.html), and contributions. When adding a public page, register its title and parent in `scripts/sync_navigation.py`, copy the navigation markers and stylesheet link from a sibling page, and link it from its parent. Run `python3 scripts/sync_navigation.py` to update the site and standalone report templates. Give each published page a title ending in “· SIG.AI Ocean” and a meta description. Run `python3 scripts/sync_site_metadata.py` to update canonical URLs, social previews and the sitemap. Regenerate the model workspace after changing its catalog with `python3 scripts/sync_model_catalog.py`. Each sync command accepts `--check`. Run `python3 scripts/check_site_links.py` to check page reachability and internal links. The [source atlas](https://ocean.sig.ai/ocean-sources.html) reads `site/assets/ocean-sources.json`; run `python3 scripts/check_ocean_sources.py` to re-check every source's link and record the date, then `python3 scripts/sync_ocean_sources.py` to render the list and its schema.org data into the page for search engines and AI assistants, and `python3 scripts/sync_model_catalog.py` so each workspace lane links to its atlas lane with the current count. `site/llms.txt` lists the main pages, data files and MCP tools for AI assistants. Pages with their own share card or article dates are listed in `PAGE_SHARING` in `scripts/sync_site_metadata.py`, which also writes breadcrumb structured data on every page and image entries in the sitemap. Article dates there are ISO 8601 date-times with a timezone. Structured data uses absolute `https://ocean.sig.ai/` URLs, because the release versions relative asset paths; `check_site_links.py`, which the release runs, rejects relative ones; `site/ocean-stories.md` is the Markdown twin of the stories page, generated with it.

For the existing Vercel project, run `python3 scripts/prepare_site_release.py --release /path/to/linked/staging-project` before deployment. This stages the public files, writes content-versioned asset URLs and bundles the MCP function with Node 22.12+ and npm. Use the linked hosting project containing the private inference service. HTML can revalidate on each visit, while the versioned assets and content-hashed report media can be cached for a year.

The release script replaces the entire staging project's `public/` directory on each successful build. Keep source files in `site/`. Only files whose contents change during versioning need a second copy under `_static/`. Vercel serves the remaining versioned URLs from `/assets/` through a rewrite specific to the current version. Deploy the generated `vercel.json` with the site so those URLs resolve.

To reproduce the archived forecast used by the physics explorer, run `uv run extract_glonet_subset.py --output forecast.json --audit-manifest forecast-audit.json` from the repository root. The script retrieves the selected OceanBench chunks and records their URLs and checksums. Compare the result with `site/assets/glonet-midatlantic-2024.json`. The explorer displays practical salinity as a dimensionless value. The download retains OceanBench’s original `1e-3` units string in `archiveUnits` for provenance.

## Run the Pioneer event replay

The sensor download and offline playback builder use Python 3.10 or newer. The image sampler also uses Pillow. To execute the analysis notebook, use a Python 3 kernel with pandas and Matplotlib, and install Jupyter nbconvert. Run these commands in a local shell or the OOI JupyterHub terminal.

```sh
git clone https://github.com/sigaihealth/marinemodels.git
cd marinemodels
run_dir="$HOME/data/pioneer-gianna"
python3 ooi_replay.py --output-dir "$run_dir"
python3 pioneer_images.py --output-dir "$run_dir/ifcb"
python3 pioneer_playback.py "$run_dir"
PIONEER_REPLAY_DIR="$run_dir" jupyter nbconvert --to notebook --execute \
  --output-dir "$run_dir" --output pioneer_storm_replay.ipynb pioneer_storm_replay.ipynb
```

Open `pioneer_playback.html` from the output directory in a browser. The file embeds its observations and image crops, so it also works offline. Use the slider to select an hour or the two sample buttons to inspect imagery. In JupyterLab, open the executed `pioneer_storm_replay.ipynb` in the data directory for the source-resolution comparison, sampling offsets, and four-panel figure.

To update a public report, run `python3 scripts/publish_report.py pioneer_playback "$run_dir/pioneer_playback.html"` from the repository root. The same command accepts `visual-transect` and `v4277` with their corresponding offline HTML files. It writes the page and separately cacheable media into `site/`. Then run `python3 scripts/sync_navigation.py` and `python3 scripts/sync_site_metadata.py`.

The default window runs from January 29, 2026 at 00:00 UTC up to February 4 at 00:00 UTC. The two download commands expect new output directories. If a completed download is already present, proceed with the remaining commands. The sensor downloader also accepts `--start` and `--end` for other windows up to 31 days. The image sampler and the event comparisons in the notebook are specific to February 1.

The pilot brings together IFCB image-region counts and sampled volume, fluorometer chlorophyll, CTD salinity, and buoy air pressure. It uses recovered observations and telemetry to align measurements in time for a historical replay. IFCB image regions per milliliter can include particles. Images are available after recovery through OOI’s IFCB archive for visual comparison and future image models. [OOI’s Gianna case study and image links](https://oceanobservatories.org/2026/09/ooi-plankton-imagery-and-co-located-environmental-data-now-ready-for-analysis/)

- `plims.csv`, `fluorometer.csv`, `ctd.csv`, and `meteorology.csv` contain source observations, timestamps, and aggregate QC flags.
- `replay.csv` contains hourly UTC medians, counts of contributing observations, and counts of contributing flag-2 observations. Values with flag 1 (pass) or 2 (not evaluated) can contribute. Missing observations produce blank values and are never interpolated.
- `summary.json` records the exact source queries, units, coverage, QC counts, platform DOI, and retrieval time. A window with no observations eligible for the replay returns an error.
- `ifcb/` contains 24 unclassified image crops, a contact sheet, and a manifest with the original URLs, sample volumes, selection method, and SHA-256 checksums. Twelve crops were selected at evenly spaced positions within each sample's sorted list of image targets. The contact sheet resizes each crop independently.
- `pioneer_storm.png` shows the six-day time series. IFCB observations are available in 42 of the 144 hourly bins in this replay.

## What happened on February 1

The 00:25:46 UTC sample contained 1,065 image regions in 4.615 mL (231 ROIs/mL). At 15:25:45 UTC there were 5,164 in 3.005 mL (1,718 ROIs/mL), a 7.45-fold difference. The buoy recorded its lowest pressure that day at 08:34 UTC, 995.02 mbar. The nearest CTD measurements to the two image samples showed practical salinity falling from 35.061 to 34.582. Both ROI concentrations and the pressure minimum carried aggregate QC flag 2 (not evaluated). The matched salinity values carried flag 1 (pass).

The higher count coincided with fresher water at the mooring. ROI counts include plankton, aggregates, and other suspended particles. Distinguishing a community shift from changes in transported or resuspended material requires classifying a larger image sample. [OOI event description and original samples](https://oceanobservatories.org/2026/09/ooi-plankton-imagery-and-co-located-environmental-data-now-ready-for-analysis/)

## Research directions

### Classify the recovered gallery

The pilot uses the frozen WHOI Northeast Shelf IFCB classifier on CPU. Its suggestions require a local expert audit before they can support estimates of plankton composition. Run from the repository directory with NumPy, Pillow 9.1 or newer, and ONNX Runtime installed. The script verifies the model, labels, and gallery image checksums.

```sh
weights="$HOME/data/models/whoi-nes-v2.4"
run_dir="$HOME/data/pioneer-gianna"
base="https://huggingface.co/sosiklab/NES-plankton-IFCB-classifier-2022/resolve/71bc362e8c75014c27692a8f10637d36f411962e"
mkdir -p "$weights"
curl -fL "$base/20220209_Jan2022_NES_2.4.onnx" -o "$weights/20220209_Jan2022_NES_2.4.onnx"
curl -fL "$base/labels.json" -o "$weights/labels.json"
python3 pioneer_classify_gallery.py --ifcb-dir "$run_dir/ifcb" --weights-dir "$weights" \
  --output "$run_dir/pioneer_whoi_predictions_rerun.csv"
```

Each row gives the three highest-scoring labels for one original image. The output path must be new. [WHOI model card](https://huggingface.co/sosiklab/NES-plankton-IFCB-classifier-2022)

### Compare WHOI and PlankScope predictions

With access to the PlankScope classifier, run its standalone crop classifier on the same original images. Pair the two prediction files by SHA-256 using Python's standard library. Choose a new, private output path.

```sh
python3 pioneer_compare_classifiers.py \
  --whoi "$run_dir/pioneer_whoi_predictions_rerun.csv" \
  --plankscope "$run_dir/plankscope_predictions.csv" \
  --output "$run_dir/pioneer_classifier_comparison.csv"
```

Each output row preserves both models’ first choices and raw scores. To compare broad groups, pass `--crosswalk` with an expert-reviewed CSV containing `source,label,group` (`source` is `whoi` or `plankscope`). Without a crosswalk, group comparisons stay pending. A label missing from a supplied crosswalk stays unmapped. Accuracy requires independent human labels, and scores require calibration before comparing confidence across models. See the [evaluation plan](docs/pioneer_roadmap.md).

### Model ideas

- [Pioneer plankton recognition and scientific interpretation](docs/pioneer_plankton_models.md) outlines a local image-label audit, volume-normalized community estimates, cited event reports, and three follow-on experiments.
- Compare persistence against sensor-only predictions and then test whether earlier image features improve accuracy on held-out deployments. Use data availability timestamps before evaluating a live forecast.
- Use the Oregon or Washington shelf for a separate near-bottom oxygen forecast. Validate against OOI measurements and compare with regional forecasts and gliders where time and depth overlap.
- Use CoastWatch, NASA PACE, NDBC, IOOS, and regional model products for spatial and weather context. The research brief links the source datasets and explains where their footprints and time coverage differ.

## License and citation

SIG.AI's own models and code are free for academic research and teaching. Cite them and credit SIG.AI: sig.ai inc. (2026). SIG.AI Ocean models and code. https://ocean.sig.ai (see [CITATION.cff](CITATION.cff)). For commercial use, email ocean@sig.ai. The terms are in [LICENSE](LICENSE). Data, images and models from other organizations keep their own licenses, which are cited next to them.

## Data attribution

The source data are from the NSF Ocean Observatories Initiative, funded under NSF Cooperative Agreement No. 2244833 and managed by the Woods Hole Oceanographic Institution OOI Program Office. The Pioneer station platform DOI is `10.58046/OOI-CP10CNSM`. Cite the instrument or product, date range, repository, and access date for each analysis. External datasets have their own access and reuse terms. [OOI citation guidance](https://oceanobservatories.org/how-to-use-acknowledge-and-cite-data/)
