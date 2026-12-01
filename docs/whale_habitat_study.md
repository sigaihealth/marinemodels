# Whale habitat on the Northeast US shelf

1 December 2026. [Study page on ocean.sig.ai](https://ocean.sig.ai/whale-habitat.html) · results as JSON: [world-model/whale-habitat/results.json](../world-model/whale-habitat/results.json) · agents: the SIG.AI Ocean MCP server's `get_whale_habitat_results` tool.

SIG.AI trained habitat models for right, humpback, fin, sei and minke whales on NOAA's North Atlantic Right Whale Sighting Survey (NARWSS). The survey records where observers searched and saw nothing as well as their sightings. We then tested whether ocean conditions explain the right whale's decline after 2010, checked that result against the reanalysis's bottom-temperature errors, and fed the models forecasts from SIG.AI's Northeast US shelf emulator ([its scores](shelf_emulator_skill.md)).

## Summary

- **Survey models rank held-out years with AUC 0.70–0.81.** Within a period, place and season predict about as well as ocean conditions. Models trained only on sightings, without the survey's absences, do much worse (0.54–0.77).
- **Ocean conditions predict about two-thirds of the right whale's decline after 2010.** Right whales were seen on 5.0% of surveyed cell-days in 2006–2010 and 2.4% in 2011–2015. Trained on 2006–2010, the conditions-and-prey model expects 3.3%; place and season alone expect 5.1%.
- **That result survives correcting GLORYS's bottom temperature to NOAA's measurements (3.2–3.3%), but rests on bottom temperature**: without it the model expects 4.6%. Sei whales behave the same way.
- **Up to 14 days, habitat from the emulator's forecasts is as good as habitat from the actual conditions** (AUC within 0.004 for all five species). At one to three months only the right whale gains over the climatology, and the gain fades; damped persistence is the better outlook beyond about two weeks.

## Data

**The survey.** NOAA NEFSC's NARWSS (InPort 27526) records every event of every flight from 1998 to 2015: the plane's position, watch stage, leg type, sea state and all sightings. A point is on effort when the observers are on watch on a survey line (watch stage 1, 4 or 5; leg types 3 and 6–12, so not transit or circling) in Beaufort 4 or less. Two consecutive on-effort points under 10 km apart make a track segment, counted in the cell where it starts. A cell-day has a species when a sighting of it falls there (any watch stage except off watch and other observers; definite and probable identifications). Cells are the world model's 1/12° grid from 34° N, 76° W. The study uses the 35,034 surveyed cell-days from 2006-01-02 to 2015-12-26.

**Ocean conditions** for each cell-day come from the world model's data cube: NOAA OISST v2.1 sea surface temperature and its gradient; GLORYS12 bottom temperature and mixed-layer depth (Copernicus Marine Service); GlobColour chlorophyll; DUACS sea level and geostrophic currents; ERA5 winds and waves; depth and distance from the coast. **Prey** is *Calanus finmarchicus* from NOAA's EcoMon plankton survey (NCEI accession 0187513): a monthly climatology on 1° and 0.5° cells, and the mean of tows within about 60 km and 30 days.

**Comparison maps** are the Duke University Marine Geospatial Ecology Lab's habitat-based density models (monthly, about 5 km), served by NOAA CoastWatch ERDDAP.

**For the bottom-temperature check**, 16,199 bottom temperatures NOAA NEFSC measured in the box: 8,297 bottom-trawl survey tows (2006–2020) and 7,902 EcoMon stations (2006–2023), each compared with GLORYS at its nearest wet cell.

## Survey habitat models

Gradient-boosted trees (scikit-learn's HistGradientBoostingClassifier: 400 iterations, learning rate 0.05, 31 leaves, L2 1.0). Every model also gets two detection terms: log kilometres of track searched in the cell that day, and sea state. AUC on whole years held out (5 folds of the 10 years):

| Species | Cell-days with it | Effort only | Place and season | Conditions and prey | Place, conditions and prey | Sightings-only design | Duke density model |
|---|---:|---:|---:|---:|---:|---:|---:|
| Right whale | 1,329 (3.8%) | 0.643 | 0.787 | 0.769 | 0.778 | 0.695 | 0.787 |
| Humpback whale | 1,592 (4.5%) | 0.606 | 0.799 | 0.764 | 0.795 | 0.705 | 0.771 |
| Fin whale | 1,186 (3.4%) | 0.624 | 0.674 | 0.691 | 0.699 | 0.537 | 0.673 |
| Sei whale | 601 (1.7%) | 0.610 | 0.795 | 0.790 | 0.795 | 0.773 | 0.786 |
| Minke whale | 694 (2.0%) | 0.689 | 0.799 | 0.802 | 0.813 | 0.758 | 0.776 |

**AUC on 2011–2015 after training on 2006–2010:**

| Species | Effort only | Place and season | Conditions and prey | Place, conditions and prey | Sightings-only design | Duke density model |
|---|---:|---:|---:|---:|---:|---:|
| Right whale | 0.602 | 0.742 | 0.713 | 0.730 | 0.662 | 0.795 |
| Humpback whale | 0.614 | 0.757 | 0.730 | 0.757 | 0.638 | 0.740 |
| Fin whale | 0.571 | 0.635 | 0.663 | 0.665 | 0.500 | 0.660 |
| Sei whale | 0.577 | 0.787 | 0.764 | 0.762 | 0.719 | 0.770 |
| Minke whale | 0.654 | 0.750 | 0.761 | 0.766 | 0.679 | 0.754 |

- **Absences matter.** The sightings-only design compared each whale's OBIS sightings with other whales' sightings. Its 0.85 AUC for right whales in that task meant telling one whale from another, which is easier than telling where a survey will see one.
- **Place and season carry most of the skill within a period.** Conditions without place match them for fin, sei and minke whales. Depth, bottom temperature and distance from the coast are the strongest conditions; *Calanus* matters most for sei and right whales.
- **The Duke density models are not independent here**: they were fitted on surveys that include NARWSS.

## The 2010 shift and GLORYS's bottom temperature

NOAA's measurements show GLORYS warming the Gulf of Maine bottom faster than measured and Georges Bank slower over 2006–2023. Within the survey decade, though, its rise from 2006–2010 to 2011–2015 is too large in every region:

| Region | NOAA points | Years | Measured trend (°C/decade) | GLORYS trend | Trend correction | Year-by-year correction, 2011–2015 minus 2006–2010 (°C) |
|---|---:|---:|---:|---:|---:|---:|
| Gulf of Maine | 2,910 | 17 | +0.81 | +1.07 | -0.26 | -0.18 |
| Georges Bank | 5,069 | 17 | +1.05 | +0.84 | +0.21 | -0.29 |
| Mid-Atlantic Bight | 8,220 | 18 | +0.86 | +0.85 | +0.00 | -0.34 |

- **Trend correction:** the linear trend of the yearly mean of measured minus GLORYS (years with 30 or more points), added to GLORYS and centred on mid-2010.
- **Year-by-year correction:** that yearly mean as a 3-year running mean, centred on its 2006–2015 mean.
- Either removes the change of GLORYS's error over time, not its mean.

**Bottom temperature at the surveyed cell-days, 2011–2015 mean minus 2006–2010 mean (°C):**

| Region | GLORYS as is | Trend corrected | Corrected year by year |
|---|---:|---:|---:|
| Gulf of Maine | +0.99 | +0.85 | +0.79 |
| Georges Bank | +1.08 | +1.20 | +0.74 |
| Mid-Atlantic Bight | +0.19 | +0.19 | -0.31 |

**Share of 2011–2015 cell-days with the species, expected by the conditions-and-prey model trained on 2006–2010** (three seeds per fit; the expected share is their mean):

| Species | Seen 2006–2010 | Seen 2011–2015 | Place and season only | Bottom temperature as is | Trend corrected | Corrected year by year | Left out | Largest seed range |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Right whale | 5.0% | 2.4% | 5.1% | 3.3% | 3.2% | 3.4% | 4.6% | 1.1% |
| Humpback whale | 4.8% | 4.2% | 5.0% | 5.0% | 4.6% | 5.0% | 5.2% | 0.4% |
| Fin whale | 3.7% | 3.0% | 3.8% | 3.6% | 3.5% | 3.5% | 3.7% | 0.4% |
| Sei whale | 1.9% | 1.6% | 2.2% | 1.6% | 1.5% | 1.6% | 2.1% | 0.2% |
| Minke whale | 1.9% | 2.1% | 2.0% | 2.1% | 2.0% | 2.0% | 2.1% | 0.2% |

**The same, for the model with place, conditions and prey:**

| Species | Seen 2006–2010 | Seen 2011–2015 | Place and season only | Bottom temperature as is | Trend corrected | Corrected year by year | Left out | Largest seed range |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Right whale | 5.0% | 2.4% | 5.1% | 3.1% | 3.2% | 3.4% | 4.5% | 0.4% |
| Humpback whale | 4.8% | 4.2% | 5.0% | 5.0% | 4.8% | 4.9% | 4.9% | 0.4% |
| Fin whale | 3.7% | 3.0% | 3.8% | 3.4% | 3.5% | 3.5% | 3.5% | 0.4% |
| Sei whale | 1.9% | 1.6% | 2.2% | 1.6% | 1.5% | 1.6% | 2.1% | 0.4% |
| Minke whale | 1.9% | 2.1% | 2.0% | 1.9% | 1.9% | 1.8% | 1.8% | 0.2% |

- **The right whale prediction survives the correction** (3.2–3.3%, against 3.3% as is). The measured bottom warmed about 0.8 °C between the periods at the surveyed Gulf of Maine cells; GLORYS adds 0.15–0.2 °C to that.
- **It rests on bottom temperature.** Without it the model expects 4.6% (4.5% with place terms): bottom warming carries about three-quarters of the predicted decline.
- **Sei whales behave the same way.** The fish and krill eaters' smaller drops were not predicted; humpbacks show a small shift with the trend correction only, which is not robust.

## Habitat forecasts, 1–14 days

Habitat models that use only what the emulator forecasts (surface and bottom temperature and mixed-layer depth), plus depth, distance from the coast, season, the *Calanus* climatology and the detection terms, were trained on GLORYS on the survey days (held-out years), then fed each source's conditions. The emulator was issued 1, 3, 7 and 14 days before each survey day with the issue day's weather held. AUC:

| Species | Actual (GLORYS) | Emulator +1 d | +3 d | +7 d | +14 d | Persistence +7 d | +14 d | Climatology | Place and season only |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Right whale | 0.787 | 0.784 | 0.784 | 0.783 | 0.785 | 0.785 | 0.785 | 0.763 | 0.776 |
| Humpback whale | 0.779 | 0.776 | 0.776 | 0.777 | 0.777 | 0.776 | 0.772 | 0.777 | 0.801 |
| Fin whale | 0.696 | 0.695 | 0.695 | 0.695 | 0.695 | 0.696 | 0.696 | 0.699 | 0.673 |
| Sei whale | 0.782 | 0.782 | 0.782 | 0.783 | 0.785 | 0.783 | 0.781 | 0.785 | 0.789 |
| Minke whale | 0.796 | 0.796 | 0.795 | 0.795 | 0.796 | 0.795 | 0.798 | 0.797 | 0.796 |

For every species the emulator's 14-day forecast scores within 0.004 AUC of the actual conditions, and persistence within 0.007: whale habitat rests on slow-changing water.

## Habitat outlooks, 8–90 days

The emulator was issued every 7th day and run 90 days ahead. Each cell-day takes the forecast issued the given number of days before. Damped forecasts keep a fitted share of the forecast's departure from the climatology; damped persistence does the same with the issue day's anomaly ([how the damping is fitted](shelf_emulator_skill.md#damping)). AUC, world model / damped world model / damped persistence:

| Species | Actual (GLORYS) | Climatology | 8–14 days | 24–30 days | 54–60 days | 84–90 days |
|---|---:|---:|---:|---:|---:|---:|
| Right whale | 0.781 | 0.758 | 0.780 / 0.778 / 0.776 | 0.774 / 0.775 / 0.767 | 0.767 / 0.765 / 0.767 | 0.761 / 0.762 / 0.764 |
| Humpback whale | 0.773 | 0.773 | 0.772 / 0.771 / 0.774 | 0.770 / 0.772 / 0.777 | 0.772 / 0.775 / 0.776 | 0.775 / 0.773 / 0.773 |
| Fin whale | 0.686 | 0.690 | 0.687 / 0.688 / 0.690 | 0.689 / 0.689 / 0.692 | 0.692 / 0.693 / 0.691 | 0.687 / 0.688 / 0.692 |
| Sei whale | 0.778 | 0.780 | 0.779 / 0.780 / 0.782 | 0.779 / 0.782 / 0.781 | 0.774 / 0.780 / 0.780 | 0.781 / 0.779 / 0.778 |
| Minke whale | 0.789 | 0.791 | 0.790 / 0.791 / 0.793 | 0.785 / 0.790 / 0.793 | 0.790 / 0.792 / 0.791 | 0.784 / 0.792 / 0.792 |

**Agreement** (correlation of the predicted chances with those from the actual conditions), same order:

| Species | Actual (GLORYS) | Climatology | 8–14 days | 24–30 days | 54–60 days | 84–90 days |
|---|---:|---:|---:|---:|---:|---:|
| Right whale | 1.000 | 0.882 | 0.974 / 0.975 / 0.945 | 0.937 / 0.931 / 0.928 | 0.901 / 0.906 / 0.911 | 0.888 / 0.890 / 0.903 |
| Humpback whale | 1.000 | 0.961 | 0.985 / 0.985 / 0.976 | 0.968 / 0.975 / 0.968 | 0.951 / 0.965 / 0.961 | 0.939 / 0.962 / 0.959 |
| Fin whale | 1.000 | 0.890 | 0.966 / 0.966 / 0.954 | 0.945 / 0.947 / 0.934 | 0.919 / 0.914 / 0.917 | 0.892 / 0.898 / 0.905 |
| Sei whale | 1.000 | 0.841 | 0.938 / 0.941 / 0.907 | 0.872 / 0.897 / 0.882 | 0.845 / 0.870 / 0.872 | 0.812 / 0.860 / 0.866 |
| Minke whale | 1.000 | 0.941 | 0.963 / 0.965 / 0.957 | 0.911 / 0.942 / 0.945 | 0.886 / 0.945 / 0.938 | 0.869 / 0.941 / 0.938 |

- **Only the right whale's habitat depends on conditions an outlook can carry.** Actual conditions lift its AUC from 0.758 (climatology) to 0.781. Outlooks keep most of that gain for a month and a fifth or less of it at three months. For the other species the climatology already does as well as the actual conditions.
- **Damping protects the maps.** Undamped, humpback, sei and minke habitat maps fall below the climatology's by two to three months; damped forecasts and damped persistence stay at or near it.
- **The heat-flux retrained emulator** (run 20261201T095128Z) is slightly better for right whales at 24–60 days (AUC 0.777 and 0.770), and damped persistence still leads at 84–90 days. Its rows are in the JSON.

## Limitations

- **Training years.** The survey ends in 2015 and the emulator learned from GLORYS for 2006–2020, so all forecast scores here are a best case. The emulator's scores on later years are in [its write-up](shelf_emulator_skill.md).
- **Where the survey flew.** Mostly the Gulf of Maine and the Great South Channel; only about 0.3% of its cell-days are south of 40° N.
- **Habitat, not abundance.** The models give the chance that a standard survey of a cell sees a species.
- **Reanalysis conditions.** GLORYS's bottom temperature misses NOAA's measurements by 1.42 °C on average at single points, though its regional mean is close (+0.08 °C).
- **Research only.** These results do not replace NOAA's sighting reports or dynamic management areas.

## Sources and licences

- NOAA NEFSC North Atlantic Right Whale Sighting Survey, InPort 27526; NOAA NEFSC bottom-trawl survey bottom temperatures; NOAA EcoMon (NCEI accession 0187513). US Government data.
- Duke University MGEL habitat-based density models via NOAA CoastWatch ERDDAP, CC BY 4.0. Roberts et al. (2016) *Scientific Reports* 6:22615; right whale: Roberts et al. (2024) *Marine Ecology Progress Series* 732:167.
- Copernicus Marine Service GLORYS12 reanalysis, GlobColour chlorophyll and DUACS sea level: this study uses E.U. Copernicus Marine Service information.
- NOAA OISST v2.1. ERA5: contains modified Copernicus Climate Change Service information.
- SIG.AI's models, code and results: free for academic use with citation and credit to SIG.AI ([license](../LICENSE), [how to cite](../CITATION.cff)); for commercial use, email ocean@sig.ai.
