# SIG.AI Northeast US shelf emulator: skill from 1 to 90 days

1 December 2026. [Section on the world model page](https://ocean.sig.ai/world-model.html#shelf-emulator) · results as JSON: [world-model/shelf-emulator/skill.json](../world-model/shelf-emulator/skill.json) · agents: the SIG.AI Ocean MCP server's `get_shelf_emulator_skill` tool.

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

## Limitations

- **GLORYS is the target.** The emulator learns GLORYS, so its real-world skill is bounded by GLORYS's own errors: about 1 °C at the surface against satellite and buoy observations, and 1.4 °C at single measured bottom points.
- **Held weather.** Forecasts hold the issue day's weather; neither checkpoint uses the weather meaningfully.
- **Point against cell.** A point measurement against an 8 km cell, and the model's bottom level against the tow depth, add error no model can remove.
- **Research only.** This is not an operational forecast.

## Sources and licences

- Copernicus Marine Service GLORYS12 reanalysis: this study uses E.U. Copernicus Marine Service information. ERA5: contains modified Copernicus Climate Change Service information.
- NOAA NEFSC bottom-trawl survey and NOAA EcoMon (NCEI accession 0187513) bottom temperatures. US Government data.
- SIG.AI's models, code and results: free for academic use with citation and credit to SIG.AI ([license](../LICENSE), [how to cite](../CITATION.cff)); for commercial use, email ocean@sig.ai.
