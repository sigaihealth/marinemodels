# Can forecast currents improve tomorrow’s station choices?

Plan fixed before looking at transported rankings or the independent transect catches. The previous EcoMon outcomes are already known. No model or parameter will be selected by this replay.

## Main comparison

Keep the previous shelf model, ocean-only probabilities, untransported image rankings, 654 training rows, 328 test rows, 44 days, training threshold and two picks per day. Reuse the 2018–22 training set and the 2023 HB2302, HB2303 and PC2305 test. Aim to find more distinct dense stations without spending more stops. Hold out all net measurements until the new predictions are written. The prediction clock is 18:00 Eastern the prior day. Use exactly the original paired camera histories.

The only change in the main image model is where we place the earlier observations. Move each surface sample from acquisition to the same local noon on the target date. Use the original shelf emulator initialized on D−2 UTC, then two daily forecasts with weather held fixed. Treat each day's velocity at 0.49 m as centered at 12 UTC, interpolating in time and bilinearly on the wet grid. Hold the endpoint fields outside their centers. Use explicit midpoint stepping of at most one hour. A trajectory leaving supported water reverts to the original position. Report that count. This represents horizontal passive drift only. No target arrival times, target images or target catches may influence the choice.

Refit using those distances with the original decays (50 km and 18 hours), features and identical training settings. Keep the original fallback to ocean scores with fewer than two prior pairs. Require a zero-velocity replay to recover the untransported features and choices. Include a reversed-velocity fit as a direction control. Evaluate a second version that changes only the locations at prediction time in the original refitted stationary classifier. Use 401 as primary seed and report all paired seeds 402–431 as sensitivity, never select among them.

Primary comparison is changed hits versus the archived ocean-only list at two picks per day. Also compare against the stationary image list. Show picks changed, added and lost hits, daily and cruise effects, distance coverage and descriptive paired circular three-day blocks within cruises. These three test voyages are a reanalysis. A positive result here alone cannot justify changing the default.

## Independent transect sample

Use NES-LTER packages 25.2 and 24.2, 335 μm unstaged Calanus finmarchicus per 100 m³ divided by 100. Join on cruise, station and cast. Require two good flags, unambiguous position, agreement within five minutes and identical valid shelf support for every model. Use the inventory start for the clock. These vessels and tows are external to training, even where years overlap. Report 2023 separately. No net abundances from this survey enter fitting, thresholds, histories or route selection.

Keep days with at least four stops as primary. Report three-candidate days separately as a coverage check at two picks. The route screen already showed sparse paired histories. Also test every usable underway image sample in the preceding 1–36 h from the most frequently observed qualifying instrument that evening, with ties resolved by instrument number. Keep trigger 3, no flags, at least 10 images, 0.1–5 mL, and require two samples. Use the original ocean and image models with no changes for this survey. Distinguish days with no update from days that could test the camera.

## Independent optical check

Does advection predict where the same camera will measure more particles? Use 2024–26 transects only, outside both net studies. Use a single instrument selected from past observations as above, at least two prior samples and at least four visited grid cells on the target day. Aggregate positions on fixed 0.1° latitude by 0.125° longitude cells. Use geometric cell centers for ranking. Retain only cells with at least two observed samples. Score the median of log(1 + image regions/mL) at each cell. Predict that value from the same spatial and temporal kernel with stationary, forward or reversed positions, without fitting or using the next day’s sampling times. Compare the mean per-day absolute error, top-two overlap with the two most concentrated cells and geographic coverage within 25 km. Count every cruise and day once. Particle concentration includes nonliving material and is a different endpoint from net abundance.

No production changes. Freeze and checksum input, prediction and scoring records separately.
