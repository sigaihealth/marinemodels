# Northeast US shelf emulator skill

`skill.json` holds the published scores of SIG.AI's Northeast US shelf emulator from 1 to 90 days. The write-up is [docs/shelf_emulator_skill.md](../../docs/shelf_emulator_skill.md) and the summary is on [the world model page](https://ocean.sig.ai/world-model.html#shelf-emulator). The SIG.AI Ocean MCP server's `get_shelf_emulator_skill` tool reads this file.

Each entry in `runs[]` is one checkpoint: the original (`legacy-step256948`) and the heat-flux retrained model (`20261201T095128Z`).

- `against_glorys_issue_days_from_2021`, for surface temperature, bottom temperature and mixed-layer depth:
  - RMSE by lead for the emulator, the damped emulator, damped persistence, anomaly persistence and the climatology;
  - the emulator's bias and anomaly correlation;
  - the lead from which each method overtakes another;
  - the share of the anomaly kept by the damping.
- `bottom_temperature_against_noaa`: errors against 16,199 bottom temperatures NOAA measured, by region and lead, and the trend of the yearly mean anomaly.

Temperatures are in °C and mixed-layer depth in metres.

`latest_outlook.json` is the latest outlook from that recipe, issued on the hub (marine-pipeline `wm_outlook_weekly.sh`) and copied in with `scripts/sync_shelf_outlook.py`, which also updates the table on the world model page. It holds the issue day, how the outlook was started, how many NOAA, eMOLT and research glider bottom measurements corrected its start, the day its weather is held from, and mean surface and bottom temperature anomalies over the shelf box at 7, 14, 30, 45, 60 and 90 days, against the 2006-2020 day-of-year climatology. The MCP server's `get_shelf_outlook` tool reads it. It is a research outlook, not an operational forecast.

`outlook_scores.json` is the record of past weekly outlooks (marine-pipeline `wm_outlook.py obs-score`): each issue's surface anomaly, once its days have NOAA's OISST, against what OISST shows, next to persistence (the issue day's anomaly kept) and climatology (no anomaly), as the error of the box mean and the RMSE across the box's cells, by lead. Only outlooks the weekly job issued count. Since 10 December 2026 it also scores the bottom, under `bottom_against_emolt`: each outlook's bottom anomaly at every eMOLT haul after the issue day within 3 days of a lead's day (one value per cell and day, after a depth check), next to persistence (the outlook's corrected start anomaly kept) and climatology, as mean absolute error, RMSE and bias by lead. Those hauls sit where the gear fishes, mostly near the coast in under 100 m. The same sync script brings it in and writes the "How past outlooks did" part of the page; `get_shelf_outlook` returns it as `past_outlooks_against_oisst` and `past_outlooks_against_emolt`.
