# SIG.AI Ocean MCP

Connect a research agent to **https://ocean.sig.ai/api/mcp** using Streamable HTTP. The public server requires no account or API key. In Codex, run the following command and start a new session.

```sh
codex mcp add sigai-ocean --url https://ocean.sig.ai/api/mcp
```

Other MCP clients can use the same URL in their remote-server configuration. Clients negotiate the protocol version during initialization. Native clients can connect directly. Requests made by browser scripts must originate from the Ocean site.

The official MCP Registry lists the server as `io.github.sigaihealth/ocean`. [Registry listing](https://registry.modelcontextprotocol.io/?q=io.github.sigaihealth%2Focean)

## Research tools

| Tool | Example arguments | What the agent receives |
| --- | --- | --- |
| `list_datasets` | `{"query":"IFCB"}` | Matching collections, instruments, source links and available tool names. The same directory is available at the MCP resource `ocean://workspace/datasets`. |
| `search_sources` | `{"query":"IFCB","kind":"dataset","licence":"open"}` | Records from the 641-entry source atlas with licence, sign-up requirement, access method, a command or URL to try and a dated link check. Filter by lane, kind, licence, sign-up (`none`, `account`, `restricted` or `unknown`) and link status. An entry merged from several lanes matches each of them. A summary is available at the MCP resource `ocean://workspace/sources`. |
| `search_models` | `{"lane":"ocean-physics","query":"GLONET"}` | Model records with inputs, licenses, evaluation protocols, access status and trial links where available. |
| `get_pioneer_observations` | `{"utc_date":"2026-02-01","limit":1}` | Co-located measurements and IFCB acquisition times from the Gianna replay, with units, quality flags and source archive links. |
| `get_glonet_forecast` | `{"reference_date":"2024-07-02","site":"central","depth_m":0.494025,"variable":"so"}` | Ten daily GLONET values at the selected grid cell and depth beside GLO12 persistence, from archived 2024 runs. The response adds a `lead_pattern` summary and an `interpretation` note: the difference from persistence is departure from the starting state, not accuracy, and some archived series alternate between odd and even lead days. |
| `get_whale_habitat_results` | `{"species":"right"}` | SIG.AI's whale habitat study for right, humpback, fin, sei and minke whales on the Northeast US shelf: held-out AUC of survey models trained on NOAA's 2006-2015 aerial surveys, the 2010 shift with the reanalysis bottom temperature corrected or left out, and habitat forecasts and outlooks from the shelf emulator out to 90 days, with sources and an interpretation note. Without `species`, a summary for all five. [Study page](https://ocean.sig.ai/whale-habitat.html) |
| `get_shelf_emulator_skill` | `{"model":"original","variable":"bottom_temperature"}` | The Northeast US shelf emulator's errors from 1 to 90 days against GLORYS (issue days from 2021) beside damped persistence and the climatology, the share of its anomaly worth keeping by lead, its bottom-temperature errors against NOAA's measurements by region, and (original model) the outlook recipe scored against OISST and NOAA's bottom temperatures. `model` is `original` or `heat_flux`. [Results](https://ocean.sig.ai/world-model.html#shelf-emulator) |
| `get_shelf_outlook` | `{depth_m?}` | The latest research outlook for the Northeast US shelf: mean surface and bottom temperature anomalies over the shelf box at 7 to 90 days against the 2006-2020 day-of-year climatology, how it was started, the age of the weather it holds, the recipe's errors against observations, and how past weekly outlooks did against NOAA's satellite analysis and eMOLT's bottom sensors. `below_surface` gives the mid-depth outlook at eight levels from 5 to 222 m (started from the analysis corrected towards research gliders' profiles, then damped by lead) with the recipe's errors at gliders, OOI Pioneer moorings and Argo floats; `depth_m` returns the nearest level in full. Updated with each site release. |
| `get_cold_pool` | `{year?}` | The Mid-Atlantic Cold Pool: the June-September bottom temperature anomaly index for every summer since 2006, rebuilt from GLORYS in the shelf cube, beside NOAA's index; the 1 June outlook from the April-May bottom anomaly with its leave-one-year-out errors; this summer's outlook once issued (each 1 June); and measured minus GLORYS on the inshore edge. Name `year` for one summer. |
| `get_pioneer_storm_scores` | `{}` | The latest published six-hour salinity verification, including model hash, observation cutoffs, paired hours, pending data and the published report. |
| `estimate_chlorophyll` | `{"rrs443":0.006,"rrs488":0.008,"rrs547":0.004}` | The NASA MODIS OC3M band-ratio estimate in mg/m³, coefficients and source. The inputs here are illustrative. |
| `classify_plankton` | `{"sample":"whoi"}` | The hosted 101-class model's three candidates, scores, model version, input checksum and source. This tool uses the shared ranking. To send your own PNG (`png_base64`), also pass `"agree_to_storage": true`: SIG.AI keeps images sent for classification, with no expiry, to train and evaluate its classifiers. Ask the person who supplied the image first. [Data and privacy](https://ocean.sig.ai/data-and-privacy.html#uploads) |
| `classify_ifcb` | `{"sample":"whoi"}` | Five candidates from SIG.AI's latest model, the [SIG.AI IFCB Classifier](https://ocean.sig.ai/ifcb-classifier.html) (version 9.1, 168 classes), with scores averaged over 8 flips and quarter turns, plus one `answer`: the most specific class or WoRMS group whose summed probability reaches 0.7. Before classifying, a scale-bar strip along the bottom edge is cut off, white padding is trimmed and a scale bar drawn inside the image is painted out; the result says which of these happened. Also returns the model version, input checksum and source. It runs on SIG.AI's server and its weights are not public. Samples: `whoi`, `early`, `late`. Your own PNG needs `"agree_to_storage": true`, as above. |

Source, model and observation searches support `offset` and `limit`, with `next_offset` when more results are available. The schemas returned by `tools/list` include the supported lanes, forecast dates, depths, sites and variables.

For an image you have permission to process, pass `png_base64` instead of `sample`. Use plain padded base64 of one opaque grayscale or RGB PNG up to 2 MiB. The public examples are `early`, `late`, `whoi` and `pelgas`. Classification sends the image to SIG.AI for in-memory prediction. The agent client can retain its inputs or outputs. Training contributions are available separately through the browser. Model weights and private research storage stay on the hosting service. [Data and privacy](https://ocean.sig.ai/data-and-privacy.html#uploads)

## Run locally

From this directory, use Node 22.12 or later and npm.

```sh
npm ci
npm test
npm start
```

The local endpoint is `http://127.0.0.1:8787/api/mcp`. Catalogs, science calculations, archived forecasts and Gianna observations use the repository's published data. The classifier calls the fixed SIG.AI prediction endpoint. Storm verification reads the public results branch on each call and includes the retrieved record's SHA-256. Deploy the hosted function with the site's existing staging command in the [repository guide](../README.md).

For example, ask your agent to find the first February 1 Gianna sample, report its practical salinity and quality flag, and link its original IFCB bin. Or ask it to read July GLONET salinity beside GLO12 persistence at the central surface grid cell, report the interpretation note and cite the dated source arrays.

## License

The server code is free for academic research and teaching under the [SIG.AI Ocean Academic License](../LICENSE): cite it as in [CITATION.cff](../CITATION.cff) and credit SIG.AI. For commercial use, email ocean@sig.ai. Records and data that the tools return keep each source's own license, which the records name.
