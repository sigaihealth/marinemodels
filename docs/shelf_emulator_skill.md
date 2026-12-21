# SIG.AI Northeast US shelf emulator: skill from 1 to 90 days

1 December 2026; [outlooks scored against observations](#outlooks-scored-against-observations) added 9 December. [Section on the world model page](https://ocean.sig.ai/world-model.html#shelf-emulator) · results as JSON: [world-model/shelf-emulator/skill.json](../world-model/shelf-emulator/skill.json) · agents: the SIG.AI Ocean MCP server's `get_shelf_emulator_skill` tool.

## The emulator

SIG.AI's regional emulator steps the Northeast US shelf (34–44° N, 76–64° W, 1/12°) forward one day at a time. Its state is temperature, salinity and currents at 11 levels from 0.5 m to 541 m, sea level, mixed-layer depth and bottom temperature. It also takes the day's ERA5 weather, the training years' day-of-year climatology, season and the sea floor. It is a convolutional network trained on the GLORYS12 reanalysis for 2006–2020 with multi-day rollouts; 2021–2022 are validation years and 2023 on are test years.

Two checkpoints are scored:
- **Original** (run legacy-step256948).
- **Heat-flux retrained** (run 20261201T095128Z), given the mixed-layer warming rate implied by the ERA5 heat-flux anomaly and trained with rollouts up to 10 days and a bias penalty. It was meant to stop the warm drift and make the weather matter. It reduced the 14-day surface bias from +0.45 to +0.36 °C, against a target under 0.1, and still ignores the weather it is given.

## Summary

- **In its first week the emulator is the best forecast of GLORYS at the surface and ties damped persistence at the bottom.** Against NOAA's measured bottom temperatures it adds almost nothing to GLORYS's own error for two weeks (1.41–1.42 °C, against 1.42 °C).
- **It drifts warm.** Its surface bias reaches +1.3 °C by 90 days, and raw forecasts are worse than the climatology from 16 days at the surface and 28 days at the bottom.
- **Damping removes the drift, but beyond one to two weeks damped persistence is better than the damped emulator.** The predictable part at one to three months is the anomaly already present on the issue day, fading slowly.
- **Skill against the climatology at one to three months is real but small, and mostly at the bottom.** Damped persistence removes 31% of the climatology's squared error at 30 days, 17% at 60 and 12% at 90.
- **Scored against observations, the best outlook uses the emulator as one input beside them.** It is started from GLORYS corrected towards satellite observations and measured bottom temperatures (NOAA's surveys and, since 10 December 2026, eMOLT's sensors on fishing gear). At the surface its damped anomaly plus damped satellite persistence beats satellite persistence alone by 2.6% at one to two weeks, falling to 0.5% at 90 days. At the bottom the emulator is used for the first week; after that, the corrected anomaly carried forward is better ([below](#outlooks-scored-against-observations)). Until 10 December 2026 the recipe kept the emulator for two weeks.
- **Against NOAA's measurements, the Gulf of Maine is the exception.** There, damped persistence of bottom temperature stays near 0.88 °C out to 90 days, against 0.96 °C for the climatology.

## Against GLORYS, 1 to 90 days

The emulator was issued every 7th day from 2006 to October 2026 (1,087 issue days) and run 90 days ahead with the issue day's weather held. Scores are over every 3rd wet cell in each direction, on the issue days from 2021 on (304), which neither the emulator nor the damping saw. RMSE; skill is 1 − MSE/climatology's MSE.

### Original emulator

**Surface temperature (°C)**

| Lead (days) | Emulator | Damped emulator | Damped persistence | Anomaly persistence | Climatology | Damped persistence skill | Emulator bias | Emulator anomaly r |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 0.277 | 0.278 | 0.626 | 0.595 | 1.909 | +0.89 | +0.009 | 0.99 |
| 3 | 0.720 | 0.718 | 1.140 | 1.195 | 1.924 | +0.65 | +0.059 | 0.93 |
| 7 | 1.272 | 1.258 | 1.479 | 1.638 | 1.911 | +0.40 | +0.196 | 0.77 |
| 14 | 1.818 | 1.738 | 1.696 | 1.993 | 1.910 | +0.21 | +0.389 | 0.54 |
| 21 | 2.085 | 1.868 | 1.776 | 2.161 | 1.909 | +0.13 | +0.542 | 0.40 |
| 30 | 2.315 | 1.892 | 1.820 | 2.269 | 1.912 | +0.09 | +0.710 | 0.29 |
| 45 | 2.565 | 1.896 | 1.866 | 2.398 | 1.919 | +0.05 | +0.913 | 0.19 |
| 60 | 2.742 | 1.895 | 1.872 | 2.445 | 1.914 | +0.04 | +1.068 | 0.13 |
| 75 | 2.902 | 1.899 | 1.882 | 2.500 | 1.912 | +0.03 | +1.184 | 0.10 |
| 90 | 3.073 | 1.902 | 1.878 | 2.504 | 1.908 | +0.03 | +1.289 | 0.06 |

**Bottom temperature (°C)**

| Lead (days) | Emulator | Damped emulator | Damped persistence | Anomaly persistence | Climatology | Damped persistence skill | Emulator bias | Emulator anomaly r |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 0.113 | 0.113 | 0.184 | 0.175 | 0.915 | +0.96 | +0.002 | 0.99 |
| 3 | 0.310 | 0.310 | 0.353 | 0.357 | 0.917 | +0.85 | +0.009 | 0.94 |
| 7 | 0.507 | 0.505 | 0.504 | 0.524 | 0.913 | +0.70 | +0.022 | 0.84 |
| 14 | 0.694 | 0.681 | 0.627 | 0.671 | 0.913 | +0.53 | +0.048 | 0.70 |
| 21 | 0.821 | 0.774 | 0.697 | 0.764 | 0.914 | +0.42 | +0.072 | 0.59 |
| 30 | 0.962 | 0.840 | 0.764 | 0.858 | 0.921 | +0.31 | +0.108 | 0.47 |
| 45 | 1.115 | 0.868 | 0.810 | 0.937 | 0.917 | +0.22 | +0.160 | 0.35 |
| 60 | 1.239 | 0.879 | 0.832 | 0.979 | 0.915 | +0.17 | +0.206 | 0.28 |
| 75 | 1.342 | 0.885 | 0.848 | 1.019 | 0.913 | +0.14 | +0.247 | 0.23 |
| 90 | 1.442 | 0.890 | 0.856 | 1.042 | 0.910 | +0.12 | +0.291 | 0.18 |

**Mixed-layer depth (m)**

| Lead (days) | Emulator | Damped emulator | Damped persistence | Anomaly persistence | Climatology | Damped persistence skill | Emulator bias | Emulator anomaly r |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 13.6 | 13.5 | 17.8 | 17.6 | 30.4 | +0.66 | -1.1 | 0.90 |
| 3 | 23.2 | 23.1 | 25.2 | 28.8 | 30.3 | +0.31 | -3.3 | 0.67 |
| 7 | 29.6 | 29.2 | 28.3 | 34.2 | 30.4 | +0.14 | -6.1 | 0.43 |
| 14 | 33.6 | 31.9 | 29.5 | 37.4 | 30.4 | +0.06 | -6.6 | 0.25 |
| 21 | 34.8 | 31.2 | 30.1 | 39.8 | 30.4 | +0.02 | -6.3 | 0.18 |
| 30 | 36.1 | 30.4 | 29.9 | 40.6 | 30.1 | +0.01 | -6.1 | 0.11 |
| 45 | 36.7 | 29.7 | 29.7 | 41.8 | 29.8 | +0.00 | -4.4 | 0.09 |
| 60 | 35.9 | 28.4 | 28.5 | 41.4 | 28.5 | -0.00 | -2.2 | 0.10 |
| 75 | 35.8 | 27.5 | 27.5 | 40.9 | 27.5 | -0.00 | -0.2 | 0.12 |
| 90 | 37.6 | 27.2 | 27.3 | 40.9 | 27.2 | -0.00 | +0.0 | 0.10 |

The emulator's mixed layer is about 6 m too shallow, and mixed-layer depth has no skill beyond about a week.

### Where the methods cross

| Model | Variable | Raw emulator worse than climatology from day | Damped persistence beats damped emulator from day |
|---|---|---:|---:|
| Original | Surface temperature | 16 | 13 |
| Original | Bottom temperature | 28 | 7 |
| Original | Mixed-layer depth | 8 | 6 |
| Heat-flux retrained | Surface temperature | 17 | 12 |
| Heat-flux retrained | Bottom temperature | 28 | 7 |
| Heat-flux retrained | Mixed-layer depth | 8 | 5 |

The heat-flux retrained emulator's full tables are in the JSON. It drifts less (surface bias +0.91 °C at 90 days), but once damped it is no better than the original: at 30 days its damped surface error is 1.97 °C against 1.89 °C.

## Damping

A damped forecast is climatology + b + a × (forecast − climatology); damped persistence is climatology + c + k × (GLORYS's anomaly on the issue day). a, b, c and k are least-squares fits against GLORYS on the 2006–2020 issue days, by variable, start month (pooled with the months either side) and lead, smoothed over 7 leads. The share of the anomaly kept (mean a and k over start months), original emulator:

| Lead (days) | Surface temperature | Bottom temperature | Mixed-layer depth | Persistence, bottom temperature |
|---|---:|---:|---:|---:|
| 1 | 1.00 | 1.00 | 0.96 | 0.92 |
| 3 | 1.00 | 0.99 | 0.95 | 0.90 |
| 7 | 0.99 | 0.99 | 0.90 | 0.80 |
| 14 | 0.93 | 0.96 | 0.75 | 0.68 |
| 21 | 0.80 | 0.87 | 0.53 | 0.61 |
| 30 | 0.58 | 0.70 | 0.28 | 0.52 |
| 45 | 0.33 | 0.47 | 0.10 | 0.43 |
| 60 | 0.19 | 0.33 | 0.04 | 0.37 |
| 75 | 0.12 | 0.23 | 0.02 | 0.33 |
| 90 | 0.08 | 0.17 | 0.01 | 0.30 |

## Against NOAA's bottom temperatures

16,199 bottom temperatures NOAA NEFSC measured: 8,297 bottom-trawl survey tows (2006–2020) and 7,902 EcoMon stations (2006–2023), each compared at its nearest wet cell. Most are in the emulator's training years. Mean absolute error (MAE) and bias in °C; anomaly r is the correlation of departures from the climatology.

**By region, 1–30 days:**

| Model | Region | Points | GLORYS MAE | GLORYS bias | GLORYS anomaly r | Emulator 1–7 d MAE | Emulator 22–30 d MAE | Emulator 22–30 d bias | Persistence 22–30 d MAE | Climatology MAE |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Original | Gulf of Maine | 2,910 | 0.88 | +0.20 | 0.46 | 0.88 | 0.94 | +0.20 | 1.17 | 0.96 |
| Original | Georges Bank | 5,069 | 1.41 | -0.06 | 0.32 | 1.40 | 1.45 | +0.03 | 1.84 | 1.44 |
| Original | Mid-Atlantic Bight | 8,220 | 1.61 | +0.13 | 0.39 | 1.61 | 1.85 | +0.09 | 2.27 | 1.79 |
| Original | all | 16,199 | 1.42 | +0.08 | 0.37 | 1.41 | 1.56 | +0.09 | 1.94 | 1.53 |
| Heat-flux retrained | Gulf of Maine | 2,910 | 0.88 | +0.20 | 0.46 | 0.87 | 0.90 | +0.15 | 1.17 | 0.96 |
| Heat-flux retrained | Georges Bank | 5,069 | 1.41 | -0.06 | 0.32 | 1.40 | 1.43 | -0.07 | 1.84 | 1.44 |
| Heat-flux retrained | Mid-Atlantic Bight | 8,220 | 1.61 | +0.13 | 0.39 | 1.61 | 1.79 | +0.09 | 2.27 | 1.79 |
| Heat-flux retrained | all | 16,199 | 1.42 | +0.08 | 0.37 | 1.41 | 1.52 | +0.05 | 1.94 | 1.53 |

**All regions, 1–90 days, original emulator:**

| Lead (days) | Forecasts | Emulator | Damped emulator | Damped persistence | Climatology | GLORYS on the day |
|---|---:|---:|---:|---:|---:|---:|
| 1-7 | 16,199 | 1.41 | 1.41 | 1.45 | 1.53 | 1.42 |
| 8-14 | 16,199 | 1.42 | 1.41 | 1.48 | 1.53 | 1.42 |
| 15-30 | 37,013 | 1.53 | 1.46 | 1.47 | 1.52 | 1.41 |
| 31-60 | 69,839 | 1.81 | 1.53 | 1.49 | 1.53 | 1.41 |
| 61-90 | 67,996 | 2.14 | 1.57 | 1.52 | 1.54 | 1.43 |

**Gulf of Maine, 1–90 days, original emulator:**

| Lead (days) | Forecasts | Emulator | Damped emulator | Damped persistence | Climatology | GLORYS on the day |
|---|---:|---:|---:|---:|---:|---:|
| 1-7 | 2,910 | 0.88 | 0.87 | 0.87 | 0.96 | 0.88 |
| 8-14 | 2,910 | 0.87 | 0.86 | 0.88 | 0.96 | 0.88 |
| 15-30 | 6,690 | 0.92 | 0.87 | 0.89 | 0.96 | 0.88 |
| 31-60 | 12,554 | 1.05 | 0.89 | 0.88 | 0.96 | 0.88 |
| 61-90 | 12,207 | 1.20 | 0.93 | 0.89 | 0.96 | 0.88 |

**Trend of the yearly mean anomaly at the same points, °C per decade:**

| Region | Years | Measured | GLORYS | Original emulator, 22–30 d | Heat-flux emulator, 22–30 d |
|---|---:|---:|---:|---:|---:|
| Gulf of Maine | 17 | +0.81 | +1.07 | +1.21 | +1.18 |
| Georges Bank | 17 | +1.05 | +0.84 | +0.82 | +0.82 |
| Mid-Atlantic Bight | 18 | +0.86 | +0.85 | +0.81 | +0.72 |

GLORYS warms the Gulf of Maine bottom about a third faster than measured, and the four-week forecasts more. It warms Georges Bank too slowly; the Mid-Atlantic matches. [The whale study](whale_habitat_study.md#the-2010-shift-and-glorys-bottom-temperature) tests whether this affects its result.

## Outlooks scored against observations

*Added 9 December 2026; bottom correction with eMOLT and research gliders added 10 December 2026.* GLORYS is about 1 °C from satellite sea-surface temperature and 1.4 °C from NOAA's measured bottom temperatures, so skill against GLORYS says little about skill against the ocean. These outlooks are scored against what was measured.

**The recipe.**
- **Start:** the emulator starts from GLORYS corrected towards the observations of the issue day. At the surface it is moved to NOAA's OISST satellite analysis through the mixed layer. At the bottom it is moved towards measured bottom temperatures from the previous 90 days, by optimal interpolation (30 km, 30 days): NOAA's surveys and, since 10 December 2026, eMOLT's sensors on lobster and trawl gear and research gliders' dives that reach the seabed (each dive's deepest point within 5 m + 10% of the seabed; one value per source, cell and day, leaving out measurements whose depth does not match the cell's bottom depth). A start from the GLO12 analysis is compared with GLO12 on the days it covers.
- **Run:** it then runs 90 days with the issue day's weather held.
- **Surface temperature:** OISST climatology + c + a × (emulator − OISST climatology) + k × (OISST anomaly on the issue day). a, c and k are fitted by issue month (pooled with the months either side) and lead, then smoothed over 7 leads.
- **Bottom temperature:** to 7 days, climatology + c + k × (emulator − climatology). From 8 days, climatology + c + k × (the corrected anomaly on the issue day: the start's anomaly plus the correction). These are fitted by lead bin. The switch moved from 14 to 7 days on 10 December 2026: at eMOLT's sensors, days 8–14 scored 1.64 °C from the corrected anomaly against 1.73 °C from the emulator, with NOAA's survey stations level (1.88 against 1.87). That choice was made on the 2021-on scores; the 2023-on scores agree (1.65 against 1.74, and 1.97 against 1.98).

Everything is fitted on 2006–2020 and scored on issue days every 7 days from 2021 on. RMSE of the anomaly in °C.

**Surface temperature against OISST** (every 3rd wet cell; targets from 2021, from 2023 in brackets):

| Lead (days) | Climatology | Damped OISST persistence | Damped emulator, corrected start | Recipe | Recipe's gain on persistence |
|---:|---:|---:|---:|---:|---:|
| 1 | 1.601 (1.657) | 0.330 (0.320) | 0.573 (0.594) | 0.326 (0.316) | +1.5% |
| 3 | 1.600 (1.658) | 0.663 (0.662) | 0.926 (0.960) | 0.653 (0.654) | +1.5% |
| 7 | 1.602 (1.657) | 1.028 (1.051) | 1.206 (1.256) | 1.002 (1.028) | +2.6% |
| 14 | 1.602 (1.657) | 1.298 (1.338) | 1.390 (1.452) | 1.264 (1.312) | +2.6% |
| 21 | 1.601 (1.656) | 1.406 (1.450) | 1.472 (1.534) | 1.374 (1.427) | +2.2% |
| 30 | 1.600 (1.659) | 1.467 (1.514) | 1.525 (1.591) | 1.446 (1.501) | +1.5% |
| 45 | 1.598 (1.656) | 1.518 (1.568) | 1.557 (1.615) | 1.500 (1.553) | +1.2% |
| 60 | 1.597 (1.651) | 1.538 (1.590) | 1.571 (1.628) | 1.525 (1.580) | +0.9% |
| 75 | 1.599 (1.655) | 1.555 (1.608) | 1.583 (1.641) | 1.545 (1.601) | +0.6% |
| 90 | 1.602 (1.658) | 1.564 (1.617) | 1.590 (1.649) | 1.557 (1.612) | +0.5% |

**Bottom temperature against NOAA's EcoMon stations, 2021–2023:**

| Lead (days) | Forecasts | Climatology | Damped GLORYS persistence | Damped corrected persistence | Damped emulator, corrected start | Recipe |
|---|---:|---:|---:|---:|---:|---:|
| 1-7 | 1,199 | 2.08 | 1.92 | 1.79 | 1.79 | 1.79 |
| 8-14 | 1,199 | 2.08 | 1.96 | 1.85 | 1.84 | 1.85 |
| 15-30 | 2,776 | 2.07 | 1.98 | 1.91 | 1.97 | 1.91 |
| 31-60 | 5,115 | 2.09 | 2.03 | 1.97 | 2.06 | 1.97 |
| 61-90 | 5,123 | 2.08 | 2.02 | 2.00 | 2.07 | 2.00 |

**Bottom temperature against eMOLT's sensors, 2021 on** (one value per cell and day; hauls whose sensor depth does not match the cell's left out):

| Lead (days) | Forecasts | Climatology | Damped GLORYS persistence | Damped corrected persistence | Damped emulator, corrected start | Recipe |
|---|---:|---:|---:|---:|---:|---:|
| 1-7 | 15,015 | 2.16 | 1.95 | 1.40 | 1.40 | 1.40 |
| 8-14 | 15,015 | 2.16 | 2.00 | 1.63 | 1.71 | 1.63 |
| 15-30 | 34,485 | 2.17 | 2.05 | 1.76 | 1.97 | 1.76 |
| 31-60 | 64,309 | 2.16 | 2.10 | 1.97 | 2.13 | 1.97 |
| 61-90 | 64,162 | 2.16 | 2.13 | 2.09 | 2.16 | 2.09 |

**Bottom temperature along research gliders' tracks, 2021 on** (each dive's deepest point within 5 m + 10% of the seabed; one value per cell and day):

| Lead (days) | Forecasts | Climatology | Damped GLORYS persistence | Damped corrected persistence | Damped emulator, corrected start | Recipe |
|---|---:|---:|---:|---:|---:|---:|
| 1-7 | 19,495 | 1.94 | 1.65 | 1.33 | 1.33 | 1.33 |
| 8-14 | 19,495 | 1.94 | 1.76 | 1.58 | 1.65 | 1.58 |
| 15-30 | 44,544 | 1.95 | 1.82 | 1.71 | 1.84 | 1.71 |
| 31-60 | 83,528 | 1.94 | 1.89 | 1.87 | 1.95 | 1.87 |
| 61-90 | 83,654 | 1.94 | 1.92 | 1.93 | 1.95 | 1.93 |

**What this shows:**
- **On its own, the emulator never beats carrying the satellite anomaly forward at the surface.** It adds a little alongside it, most at one to three weeks.
- **Correcting the start towards the observations helps the bottom at every lead.** It lowers the error against persistence of GLORYS's anomaly by 0.02–0.13 °C at NOAA's stations, 0.04–0.55 °C at eMOLT's sensors and up to 0.32 °C along glider tracks, most in the first week.
- **Gliders help where they fly.** Adding them lowered the recipe's error at NOAA's stations at every lead (1.81 to 1.79 °C at 1–7 days, 2.01 to 2.00 °C at 61–90 days) and at eMOLT's sensors to 30 days (1.43 to 1.40 °C in the first week); beyond 30 days at eMOLT's sensors it changed by 0.01 °C or less. In a hindcast that scored the corrected start alone, they cut the error along glider tracks by 7–20% to 30 days, and nothing where eMOLT's gear already measures.
- **Running the emulator from the corrected bottom gains nothing over adding the correction to its forecast afterwards.** The two score the same, so the start correction matters only at the surface.

The fitted shares at the surface are a = 0.35 and k = 0.43 at 7 days, a = 0.27 and k = 0.26 at 30 days, and a = 0.05 and k = 0.15 at 90 days. At the bottom, k is 0.73 for the emulator at 1–7 days, 0.49 for the corrected anomaly at 8–14 days and 0.26 at 61–90 days, with offsets c of +0.07 to +0.12 °C (+0.03 to +0.04 °C before gliders: GLORYS runs colder than the gliders measure on the outer shelf). The recipe was refitted with eMOLT on 10 December 2026; the surface changed only in the third decimal. It was refitted again the same day with the bottom switch at 7 days, which changed only the 8–14-day bottom band, and again with gliders.

**Caveats.**
- **The 2021-on scores are not fully independent.** The recipe was chosen after looking at them, so the 2023-on surface scores are the cleaner test.
- **The bottom correction follows the fishing gear and the gliders.** NOAA's bottom measurements available here end in 2023, so recent outlooks are corrected only where eMOLT's sensors are (the Gulf of Maine, Georges Bank, Southern New England and part of the Mid-Atlantic Bight, mostly inshore and mid-shelf) and along recent glider tracks (mostly the New Jersey and New York shelf, Southern New England and off Cape Hatteras). Elsewhere the bottom start is uncorrected.
- **Scores at eMOLT's sensors and along glider tracks favour places that are measured.** The same gear is measured again on later days and gliders repeat their lines, so part of the gain there is local. In a hindcast it held 10–50 km and more than 50 km from any measurement used.
- **Research only.** These are not operational forecasts.

**The latest outlook.** Since 9 December the recipe is issued weekly from the latest day with both Copernicus Marine's GLO12 analysis and OISST. GLORYS ends weeks behind today, so the start below the surface is GLO12. Its temperatures are used as published. Six of the 47 channels, salinity at four depths (0.5, 5, 222 and 318 m) and the eastward current at two (25 and 66 m), are shifted by GLO12's mean difference from GLORYS. The 6 and 7 December outlooks, made before this change, also shifted temperature at the bottom, 47 m and 66 m; that was dropped because GLO12's own values there are closer to measurements. The weather is held from the last ERA5 day in our data, which the weekly job also brings up to date (about 4 days before the issue day). The latest issue is on [the world model page](https://ocean.sig.ai/world-model.html#shelf-latest-outlook) and in the MCP tool `get_shelf_outlook`; its file is [world-model/shelf-emulator/latest_outlook.json](../world-model/shelf-emulator/latest_outlook.json). Since 10 December each weekly outlook is also checked once its days arrive, next to persistence and climatology: against OISST at the surface, and at the bottom against eMOLT's hauls after the issue day within 3 days of each lead's day (they fish mostly near the coast in under 100 m, so this covers only part of the box) ([outlook_scores.json](../world-model/shelf-emulator/outlook_scores.json), shown on the page under "How past outlooks did").

### Below the surface, 5 to 222 m

*Added 11 December 2026; first issued with the 14 December outlook.* Each weekly issue also gives the temperature anomaly at the eight model levels from 5 to 222 m (5.1, 13.5, 25.2, 47.4, 65.8, 92.3, 130.7 and 222.5 m). No emulator is used below the surface. Each level starts from the same analysis as the outlook, as an anomaly from the GLORYS 2006-2020 day-of-year climatology, corrected by optimal interpolation of the previous 90 days' differences between research gliders' profiles and the analysis at that level (30 km, 30 days, noise ratio 0.1). For GLO12 starts the differences are taken against GLO12, so the last weeks' gliders count. The anomaly is then damped, `c + k x anomaly`, with `c` and `k` fitted by level and lead bin (1-7, 8-14, 15-30, 31-60 and 61-90 days) on weekly issue days from April 2018.

The offset `c` matters. Where gliders fly, GLORYS's climatology runs 0.3-0.8 °C warmer than the gliders at 25-66 m and slightly cooler at 130-220 m, and the fitted `c` keeps that difference at every lead. It also moves between years: at 25 m the gliders' mean anomaly was −1.05 °C in 2018-2020 and −0.22 °C since 2021. So the scores below come from a fit to 2020, on issue days from 2021 that it did not see, while the recipe that is issued is fitted on every year to the end of GLORYS.

| RMSE (°C), 2021 on | 1-7 days | 15-30 days | 61-90 days |
|---|---:|---:|---:|
| Gliders, 5.1 m: recipe (uncorrected start) | 1.56 (1.69) | 1.92 (1.94) | 1.98 (1.98) |
| Gliders, 47.4 m | 2.24 (2.48) | 2.82 (2.88) | 2.95 (2.97) |
| Gliders, 92.3 m | 1.86 (2.03) | 2.21 (2.25) | 2.36 (2.36) |
| Gliders, 222.5 m | 1.67 (1.89) | 2.18 (2.18) | 2.29 (2.30) |
| OOI Pioneer moorings, 92.3 m | 1.41 (1.58) | 1.67 (1.73) | 1.79 (1.84) |
| OOI Pioneer moorings, 222.5 m | 0.88 (0.88) | 0.98 (0.95) | 1.08 (1.05) |
| Argo floats, 222.5 m | 1.67 (1.85) | 2.19 (2.22) | 2.30 (2.33) |

The correction helps most in the first week and little after a month. Pioneer's moorings and Argo floats are not used in the correction, so their gains are independent checks. At Pioneer's 222 m it does not help, and from the second week it is slightly worse. These errors are at single places along glider lines, the shelf break and offshore, not over the whole box. All levels, leads and targets: [mid_outlook_skill.json](../world-model/shelf-emulator/mid_outlook_skill.json). The latest issue is in [latest_mid_outlook.json](../world-model/shelf-emulator/latest_mid_outlook.json), on the page under "Below the surface" and in `get_shelf_outlook` as `below_surface`. Each weekly mid-depth outlook is checked against glider values that arrive after its issue day, within 3 days of each lead's day ([mid_outlook_scores.json](../world-model/shelf-emulator/mid_outlook_scores.json)).

### The Cold Pool

Each summer the Mid-Atlantic Cold Pool, a band of cold bottom water under the warm surface layer, covers the Mid-Atlantic Bight and Southern New England shelf between the 20 and 200 m isobaths. NOAA's State of the Ecosystem reports track it with three indices built from GLORYS since 1993 (du Pontavice et al. 2022, ecodata `cold_pool`). Marine-pipeline `wm_coldpool.py` rebuilds them from the shelf cube's GLORYS bottom temperature over 1,662 cells (20-200 m, west of 69° W and south of 41.6° N), for 2006-2026, as anomalies against 2006-2025:

- **Cold Pool index:** the domain mean of each cell's June-September bottom temperature minus its long-term June-September mean. Correlation with NOAA's index 0.97; for the persistence and extent indices 0.98 and 0.98.
- **1 June outlook:** a + b × the domain's April-May bottom anomaly, fitted on earlier summers only, with ± the leave-one-year-out RMSE as its range. Left out one summer at a time (2006-2026), it misses our index by 0.56 °C (RMSE, correlation 0.73) against 0.85 °C for climatology and 0.59 °C for carrying the spring anomaly forward; NOAA's index by 0.79 °C against 1.08 and 0.74. Correcting the spring towards measurements does not help. The outlook is issued once a year from 1 June by the weekly job (`wm_coldpool.py site`). GLORYS ends some six weeks behind, so most of April and May then comes from GLO12 with its mean offset removed, shifted by the domain's GLORYS-minus-GLO12 difference on the latest 30 days both have (−0.45 ± 0.14 °C on 14-27 October 2026, the overlap available now).
- **The inshore edge:** in Cold Pool cells 20-40 m deep north of 40.5° N, June-September measurements read warmer than GLORYS at the same cell and day: NOAA's trawl surveys +2.4 °C (65 cell-days since 2018), research gliders +3.2 °C (177), eMOLT +3.8 °C (1,296); the rest of the year +0.1 to +0.7 °C. Where eMOLT and the others measured the same cell within 3 days they agree to within 0.3-0.8 °C, so GLORYS, and NOAA's index built from it, are too cold on that edge in summer. Leaving out eMOLT hauls matched more than 5 km from their cell (gear in bays and sounds, which read +5 to +7 °C) changed no outlook score by more than 0.01 °C.
- **2025:** measurements put the summer's bottom much warmer than GLORYS (+1.6 °C at the same places), but mostly because eMOLT's inshore gear was half of that summer's measurements; gliders alone put GLORYS 0.3-0.8 °C too cold.

The indices, the outlook's record, this summer's outlook and the inshore check are in [cold_pool.json](../world-model/shelf-emulator/cold_pool.json), on [the world model page](https://ocean.sig.ai/world-model.html#shelf-cold-pool) and in the MCP tool `get_cold_pool`.

## Limitations

- **GLORYS is the target.** The emulator learns GLORYS, so its real-world skill is bounded by GLORYS's own errors: about 1 °C at the surface against satellite and buoy observations, and 1.4 °C at single measured bottom points.
- **Held weather.** Forecasts hold the issue day's weather; neither checkpoint uses the weather meaningfully.
- **Point against cell.** A point measurement against an 8 km cell, and the model's bottom level against the tow depth, add error no model can remove.
- **Research only.** This is not an operational forecast.

## Sources and licences

- NOAA OISST v2.1 sea-surface temperature (NOAA NCEI), US Government data.
- Copernicus Marine Service GLORYS12 reanalysis: this study uses E.U. Copernicus Marine Service information. ERA5: contains modified Copernicus Climate Change Service information.
- NOAA NEFSC bottom-trawl survey and NOAA EcoMon (NCEI accession 0187513) bottom temperatures. US Government data.
- NOAA NEFSC State of the Ecosystem indicators (ecodata R package, `cold_pool`: Cold Pool, persistence and extent indices; du Pontavice et al. 2022). US Government data.
- eMOLT (Environmental Monitors on Lobster Traps and Large Trawlers), with NOAA NEFSC: near-real-time bottom temperatures from fishing gear (erddap.emolt.net, dataset eMOLT_RT). Free to use and redistribute; not intended for legal use.
- Research gliders from the U.S. IOOS National Glider Data Assembly Center (gliders.ioos.us), operated by Rutgers University, the Ocean Observatories Initiative (NSF), Woods Hole Oceanographic Institution, Stony Brook University, the University of Delaware, the University of Maine, the Virginia Institute of Marine Science and others. Open licences that vary by deployment: most may be redistributed and used without restriction; others are CC BY 4.0, under OOI's open data policy, or approved for public release by the U.S. Navy. Each deployment's licence is kept with the data.
- OOI Coastal Pioneer Array moorings (NSF Ocean Observatories Initiative), OOI open data policy; Argo floats (Argo GDAC), freely available without restriction (Argo, doi:10.17882/42182). Both are used only to score the mid-depth recipe.
- SIG.AI's models, code and results: free for academic use with citation and credit to SIG.AI ([license](../LICENSE), [how to cite](../CITATION.cff)); for commercial use, email ocean@sig.ai.
