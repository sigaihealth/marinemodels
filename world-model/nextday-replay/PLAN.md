# Can recent plankton images improve tomorrow’s station choices?

Historical decision replay, fixed before trial scores. No live station selection.

## Question

On the Northeast US shelf, would recent surface Imaging FlowCytobot (IFCB) images help a crew find dense patches of *Calanus finmarchicus* in independent NOAA EcoMon bongo tows? This is an indirect ecological prediction. The IFCB captures small particles and potential prey. It does not identify the larger animals in the tow.

## Inputs and forecast clock

- Use 2018–2023 WHOI NES-LTER broadscale underway samples with the same acquisition trigger setting (3), an EcoMon tag, valid analyzed volume (0.1–5 mL), at least ten images and no selected quality problems. Exclude flagged images as coded in pairs.py. Use 6B3 bongo tows with valid times and positions from NOAA NCEI 0187513 v4.4.
- Match images to nearby tows on the same cruise, within 5 km and 60 minutes. Process tows chronologically. Pick the closest unused bin by joint normalized distance. One position at one time counts as one stop even when two station numbers refer to it. Average valid replicate densities there. For forecasting, a station needs a net outcome, not a simultaneous match. Pairing only supplies the history available at the prior evening.
- Treat locations actually visited as a proxy for the planned list. Rank every scored day with at least four eligible stops from a single cruise, including those with no recent imagery. Issue at 18:00 America/New_York the night before. Only use paired stations on that cruise where the image and tow both predate issue by at least one hour, the tow is at least two hours old so its entire matching window has closed, and both are within the preceding 36 hours. All match competition involving a future stop must be excluded at issue. Require two usable pairs for a camera update. Otherwise keep the ocean ranking. Do not use any tow results as predictors.
- Predict conditions for target calendar date D by running the frozen SIG.AI shelf emulator from the completed UTC day D−2 with weather held fixed, two daily steps. Match to the nearest wet shelf cell within 20 km. This is a reconstruction from retrospectively analyzed conditions. It does not demonstrate real-time forecast availability. The model trained on physical data through 2020. Its 2021–22 validation period precedes the 2023 catch test.

## Frozen evaluation

Train the biological models only through 2022. Hold out HB2302, HB2303 and PC2305 together. Define dense as at least the 75th percentile of valid training-station *Calanus* density in animals per cubic meter. Derive it once, using all eligible training days including low-catch days. No labels from 2023 will enter the fit, threshold or score ordering. Rank by dense-patch probability. Resolve ties by latitude, longitude and ID.

1. Place and season. Latitude, longitude, static water-column depth from the shelf grid and seasonal sine and cosine.
2. Ocean. Add forecast surface temperature, bottom temperature, surface salinity, east and north currents, mixed-layer depth and sea level.
3. Images. Add spatially weighted measures of particle concentration and size and shape from the most recent eligible IFCB images. Use a 50 km spatial and 18 hour temporal decay, and contrast the local values with the preceding track. Retain the ocean choice when no local record is available.
4. Controls. Check station geometry alone, counts alone, and within-history shuffled image values to gauge whether the camera signal adds information beyond access to the previous track. Report all models without selecting a winner for reuse.

Use the same fixed tree ensemble family and settings (400 extra trees, minimum leaf 8, maximum depth 7, all columns at each split, seed 401) with no tuning on the held-out outcomes. Fit all models to the same training stations. Do not add labels or manual reviews. Primary result is the paired change in dense patches found at two stops per eligible day, images versus ocean. Report false stops, recall, how many picks changed, unavailable histories, per-cruise results, and the effect of each cruise on the pooled conclusion. Use a paired moving-block bootstrap within cruises for descriptive uncertainty. Three test cruises limit generalization. Also check mean density, the single best pick and nearby thresholds as secondary outcomes.

## Source records

- WHOI NES-LTER broadscale dashboard, https://ifcb-data.whoi.edu/timeline?dataset=NESLTER_broadscale
- NOAA Fisheries EcoMon, https://www.ncei.noaa.gov/data/oceans/archive/arc0143/0187513/4.4/data/0-data/
- SIG.AI shelf emulator, https://ocean.sig.ai/world-model.html#shelf-emulator
