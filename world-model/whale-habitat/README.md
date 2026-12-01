# Whale habitat study results

`results.json` holds the published results of SIG.AI's whale habitat study on the Northeast US shelf. The write-up is [docs/whale_habitat_study.md](../../docs/whale_habitat_study.md) and the page is [ocean.sig.ai/whale-habitat.html](https://ocean.sig.ai/whale-habitat.html). The SIG.AI Ocean MCP server's `get_whale_habitat_results` tool reads this file.

SIG.AI's research pipeline builds it from the study's outputs; it holds results, not survey records.

- `survey`: NOAA's North Atlantic Right Whale Sighting Survey, as surveyed cell-days on the 1/12° grid, 2006–2015.
- `species[]`, for right, humpback, fin, sei and minke whales:
  - `survey_models`: AUC on held-out years, and on 2011–2015 after training on 2006–2010, for each feature set; the sightings-only design; the Duke density model.
  - `shift_2010`: the share of cell-days seen in each period and expected for 2011–2015, with GLORYS bottom temperature as is, corrected to NOAA's measurements or left out (three seeds per fit).
  - `forecasts_1_14_days` and `outlooks_8_90_days` (by emulator run): habitat AUC and agreement with the habitat from actual conditions, by source of the ocean conditions and lead.
- `bottom_temperature_corrections`: measured minus GLORYS trends by region, from 16,199 NOAA bottom temperatures.

Shares are fractions of surveyed cell-days. Sources and licences are listed in the write-up.
