# Ocean stories: whales, fish and a warming sea

By the SIG.AI Ocean research team. Published 1 December 2026, updated 26 December 2026. Web page: https://ocean.sig.ai/ocean-stories.html

Eleven stories about whales, fish, salmon, plankton, storms, wave power and razor clams. Each is built from three things: what the data shows, what our models predict, and what we think is going on, with the test that could prove us wrong.

Each story has three parts: what the data shows (What we saw), what SIG.AI's models output (What our model says), and a working explanation that is not yet proven (Our hypothesis), with the test that could overturn it.

## Key findings

- [Right whales](https://ocean.sig.ai/ocean-stories.html#whales) were seen in 2.4% of the patches of sea NOAA’s planes searched in 2011–2015, down from 5.0% in 2006–2010. Our habitat model links about two-thirds of the drop to changing water conditions, mostly warming at the sea floor.
- [In April 2026,](https://ocean.sig.ai/ocean-stories.html#right-whale-map) our model’s best right whale habitat lay south of Rhode Island and Martha’s Vineyard, with Cape Cod Bay second.
- [Black sea bass](https://ocean.sig.ai/ocean-stories.html#fish) moved about 173 km north between the 1970s and the 2010s; a model using temperature alone expected 29 km.
- [Lobsters](https://ocean.sig.ai/ocean-stories.html#lobster) were caught in water averaging 11.4 °C in both the 1970s and the 2010s, after moving about 84 km north.
- [The black sea bass stock](https://ocean.sig.ai/ocean-stories.html#fish-stocks) is nine times its 1990s size, while all four cod stocks in the region are at 3–32% of NOAA’s target.
- [About 1 in 550](https://ocean.sig.ai/ocean-stories.html#salmon) hatchery-raised Atlantic salmon from Maine now returns as an adult, down from 1 in 80 in the 1980s.
- [The spring bloom](https://ocean.sig.ai/ocean-stories.html#plankton) of the cyanobacterium *Synechococcus* off Martha’s Vineyard came about 5 days earlier for each extra 1 °C of April water.
- [As Winter Storm Gianna passed](https://ocean.sig.ai/ocean-stories.html#weather) the Pioneer mooring on 1 February 2026, particles in the water rose 7.45-fold and the water turned fresher.
- [Warm and cold spells at the sea floor](https://ocean.sig.ai/ocean-stories.html#forecasts) last for months: letting today’s anomaly fade beats the average for the date even 90 days ahead.
- [Waves about 500 km off the Pacific Northwest](https://ocean.sig.ai/ocean-stories.html#wave-power) carry a third more power than those near Newport, Oregon, but the winter chance of two calm days drops from 18% to 10%.
- [Razor clams on Washington’s coast](https://ocean.sig.ai/ocean-stories.html#razor-clams) take about 164 days to lose half their domoic acid in winter and 43 in early summer, in our model of 7,143 state tests. It gives Long Beach, which has had no digs this season, even odds of meeting the reopening rule by 20 April 2027.

## 1. Right whales were seen half as often after 2010, as the sea floor warmed

Whales · 2.4% · https://ocean.sig.ai/ocean-stories.html#whales

**What we saw.** NOAA’s spotter planes log every patch of sea they search, whale or no whale: 35,034 patch-days from 2006 to 2015. Right whales turned up in **5.0%** of them in 2006–2010 and **2.4%** in 2011–2015. Only about 384 North Atlantic right whales were alive in 2024.

**What our model says.** Trained only on 2006–2010, our habitat model, which knows the water conditions and the whales’ copepod food but not places, expected **3.3%** for 2011–2015: about two-thirds of the drop. Without sea-floor temperature it expected 4.6%, so warming at the bottom carries about three-quarters of the expected decline. The result holds after we corrected the model’s sea-floor temperatures to NOAA’s 16,199 measurements.

**Our hypothesis.** Warmer water at the sea floor moved the copepods right whales eat, and the whales left to find them. The model expects the same decline for sei whales, which also eat copepods, but not for the whales that eat fish and krill. **Next test:** sightings and acoustic detections from after 2015.

Figure: Share of searched patches of sea where observers saw a right whale, and what our model expected for 2011–2015.

How we know: NOAA’s North Atlantic Right Whale Sighting Survey and population estimates; SIG.AI’s habitat models on the GLORYS ocean reanalysis and NOAA’s EcoMon copepod counts. [Read the whale habitat study](https://ocean.sig.ai/whale-habitat.html#shift)

Photo: A North Atlantic right whale mother and calf seen from the air. NOAA Photo Library, public domain (https://commons.wikimedia.org/wiki/File:Anim1750_-_Flickr_-_NOAA_Photo_Library_(cropped).jpg).
The page also shows an AI illustration of this hypothesis; it is not a photograph.

## 2. Where our model would look for right whales now

Whales · April 2026 · https://ocean.sig.ai/ocean-stories.html#right-whale-map

**What we saw.** In April 2015, NOAA’s planes saw right whales in Cape Cod Bay, the Great South Channel and south of Nantucket: the places our model lit up from that month’s water conditions and food.

**What our model says.** Fed the ocean conditions and copepod food of April 2026, the same model’s brightest water lies south of Rhode Island and Martha’s Vineyard, with Cape Cod Bay second.

**Our hypothesis.** Right whales are shifting their spring feeding toward southern New England, because conditions there now resemble their old feeding grounds. Sightings there have risen since 2010, but so has survey effort for offshore wind farms, so sightings alone cannot settle it. **Next test:** compare effort-corrected surveys from 2016 to 2026 with the model’s monthly maps.

Figure: Our model’s chance that a standard survey of each patch would see a right whale; brighter is more likely, and yellow is about 7% or more. Longitude runs along the bottom, latitude up the side.

How we know: NOAA’s right whale aerial survey; SIG.AI’s conditions-and-prey habitat model, run on the world model’s ocean conditions. [See the survey models](https://ocean.sig.ai/whale-habitat.html#models)

Photo: A North Atlantic right whale and her calf at the surface. Lisa Conger and Elizabeth Josephson, NOAA Fisheries, public domain (https://commons.wikimedia.org/wiki/File:North_Atlantic_right_whale_mother_and_calf.png).
The page also shows an AI illustration of this hypothesis; it is not a photograph.

## 3. Fish split into followers and stayers

Fish on the move · 173 km · https://ocean.sig.ai/ocean-stories.html#fish

**What we saw.** Between the 1970s and the 2010s, the centre of NOAA’s autumn catch moved north: black sea bass **173 km**, mackerel 110 km, summer flounder 94 km and lobster 84 km. Cod and herring stayed put and haddock moved 41 km south, while the sea floor warmed 1.1 °C.

**What our model says.** Trained on 1970–1999 with only water temperature, depth and season, our model sent all four movers north, but only part of the way: 64% of summer flounder’s move, 54% of lobster’s, 17% of black sea bass’s and 11% of mackerel’s. It also wrongly sent cod, herring and haddock north.

**Our hypothesis.** Some fish follow their temperature. Others are held in place by something else: the shape of the sea floor, their spawning grounds, or a stock too small to spread. **Next test:** a model that can reach beyond past temperatures, with a follower-or-stayer flag for each species.

Figure: How far the centre of each species’ autumn catch moved from the 1970s to the 2010s, against our temperature-only model’s prediction. One degree of latitude is about 111 km.

How we know: NOAA’s [autumn bottom trawl survey](https://www.fisheries.noaa.gov/inport/item/22560), 40 offshore areas, 1970–2019, compiled by [OceanAdapt](https://github.com/pinskylab/OceanAdapt) (Rutgers University); SIG.AI’s climate-proof habitat model.

Photo: A black sea bass near the sea floor. Pauline Walsh Jacobson, CC BY 4.0 (https://commons.wikimedia.org/wiki/File:Centropristis_striata_-_Pauline_Walsh_Jacobson_-_173512829.jpeg).
The page also shows an AI illustration of this hypothesis; it is not a photograph.

## 4. Lobsters moved north to keep their water the same temperature

Fish on the move · 11.4 °C · https://ocean.sig.ai/ocean-stories.html#lobster

**What we saw.** Lobsters in NOAA’s autumn survey were caught in water averaging **11.4 °C** in the 1970s and again in the 2010s, after the centre of their catch had moved 84 km north. Herring and haddock stayed put and are now caught in water 1.8 °C warmer.

**What our model says.** From temperature alone, our model predicted 54% of lobster’s move north, its second-closest match of any species.

**Our hypothesis.** Because lobster follows its temperature, a forecast of sea-floor temperature is also a forecast of where lobster will be. That matters: lobster earned New England $924 million in 2021, more than any other catch. **Next test:** drive a lobster habitat map with our world model’s sea-floor forecasts and compare it with where lobster is landed.

Figure: Average bottom temperature where each species was caught in NOAA’s autumn survey.

How we know: NOAA’s [autumn bottom trawl survey](https://www.fisheries.noaa.gov/inport/item/22560); landings revenue from NOAA’s [Fisheries Economics of the United States](https://www.fisheries.noaa.gov/national/sustainable-fisheries/fisheries-economics-united-states), 2021; SIG.AI’s habitat model.

Photo: An American lobster on the sea floor off Rhode Island. Rick Wahle, NOAA Photo Library, public domain (https://commons.wikimedia.org/wiki/File:R0023623_-_Flickr_-_NOAA_Photo_Library.jpg).
The page also shows an AI illustration of this hypothesis; it is not a photograph.

## 5. Black sea bass are booming. Cod are not.

Fish stocks · 9× · https://ocean.sig.ai/ocean-stories.html#fish-stocks

**What we saw.** The black sea bass stock is **nine times** its 1990s size and twice the level NOAA aims for. All four cod stocks in the region are at 3–32% of their targets, and Atlantic herring is at 26%.

**What our model says.** Temperature alone explains only 17% of black sea bass’s move north, and it sends cod north although cod stayed put.

**Our hypothesis.** A stock’s size shapes where it lives. A booming stock spills into new, warmer water; a depleted one cannot fill its habitat as it shifts. **Next test:** add each stock’s size to the habitat model and see whether its range grows and shrinks with it.

Figure: Each stock’s biomass as a share of the level NOAA aims for, in its latest assessment. Teal is above target, amber below it, and red is under half of it, which NOAA counts as overfished.

How we know: NOAA Fisheries [Stock SMART](https://apps-st.fisheries.noaa.gov/stocksmart/), the latest assessment of each stock (2021–2025); SIG.AI’s habitat model.

Photo: Atlantic cod swimming under a shipwreck covered in anemones. NOAA, Stellwagen Bank National Marine Sanctuary, public domain (https://commons.wikimedia.org/wiki/File:Atlantic_cod_under_a_shipwreck.jpg).
The page also shows an AI illustration of this hypothesis; it is not a photograph.

## 6. Only about 1 young salmon in 550 makes it home

Salmon · 1 in 550 · https://ocean.sig.ai/ocean-stories.html#salmon

**What we saw.** In the 1980s, about 1 in 80 hatchery-raised young salmon came back to Maine as an adult after two winters at sea. Since 2020 it has been about **1 in 550**. The spring water they swim out into has warmed from about 5 °C to 7.3 °C.

**What our model says.** Year to year, warmer springs go with fewer returns: about 22% fewer per degree since 1995. But the link is weak, and with our world model’s own temperatures for 2008–2024 it is too weak to detect.

**Our hypothesis.** The decline is decided far from Maine, on the feeding grounds off Labrador and West Greenland, outside our model’s map. **Next test:** extend the world model north, or bring in ocean conditions from the feeding grounds.

Figure: Adults back after two winters at sea for every 100 young hatchery salmon that went to sea, by return year. The amber lines mark the 1980s and 2020–2024 averages.

How we know: NOAA’s Gulf of Maine Atlantic salmon return rates, 1972–2024, from NOAA’s [ecodata](https://github.com/NOAA-EDAB/ecodata); spring temperatures from NOAA’s trawl survey and SIG.AI’s world model.

Photo: Two young Atlantic salmon, called smolts. E. Peter Steenstra, US Fish and Wildlife Service, public domain (https://commons.wikimedia.org/wiki/File:Salmo_salar_smolts.jpg).
The page also shows an AI illustration of this hypothesis; it is not a photograph.

## 7. A warmer April means an earlier spring bloom

Plankton · 5 days · https://ocean.sig.ai/ocean-stories.html#plankton

**What we saw.** Off Martha’s Vineyard, an automated instrument counted *Synechococcus*, a cyanobacterium about a thousandth of a millimetre across, on 4,007 days from 2003 to 2018. Its spring bloom began as early as 8 May (2010) and as late as 8 June (2003).

**What our model says.** Each extra 1 °C of April water brought the bloom about **5 days** earlier: 5.6 days using the observatory’s thermometer, and 5.3 days using our world model’s sea temperature, which matches the thermometer within 0.1 °C on average in spring.

**Our hypothesis.** Because our world model gets April right, its forecasts could give the bloom date weeks ahead. **Next test:** forecast the bloom from March and April runs and check it against new counts.

Figure: Each year’s bloom start against April’s average water temperature, from the observatory’s thermometer (dots) and from our world model (squares), with the fitted lines.

How we know: Daily counts from the Martha’s Vineyard Coastal Observatory: [Seasons of Syn](https://zenodo.org/records/5012019) (Hunter-Cevera et al. 2020, CC0); SIG.AI’s world model and analysis.

Photo: A phytoplankton bloom swirling through the Gulf of Maine, seen from space. NASA Earth Observatory, Wanmei Liang, PACE data, public domain (https://commons.wikimedia.org/wiki/File:A_Booming_Bloom_Returns_to_the_Gulf_of_Maine_(154472).jpg).
The page also shows an AI illustration of this hypothesis; it is not a photograph.

## 8. As a winter storm passed, the water held over 7 times as many particles

Weather · 7.45× · https://ocean.sig.ai/ocean-stories.html#weather

**What we saw.** On 1 February 2026, Winter Storm Gianna passed the Pioneer mooring off North Carolina, and air pressure fell to 995 mbar. A microscope 7 m down counted 231 particles per millilitre at 00:25 UTC and **1,718** at 15:25 UTC. The water turned less salty and stayed that way, and the counts stayed high for two more days.

**What our model says.** In our six-hour forecasts for two later storms, knowing the tide and currents cut the salinity error in both.

**Our hypothesis.** The storm did not grow plankton on the spot. It pushed a fresher body of water, carrying its own particles, past the mooring. **Next test:** compare the current’s speed and direction with salinity and particle records upstream.

Figure: Each dot stands for 10 particles per millilitre of seawater, 7 m down. A particle can be a plankton cell, a chain of cells or a speck of debris.

How we know: The NSF Ocean Observatories Initiative’s Coastal Pioneer array: microscope, buoy and salinity data, with quality flags not yet evaluated; SIG.AI’s storm forecasts. [Follow the storm](https://ocean.sig.ai/pioneer-storm.html)

Photo: Satellite view of Winter Storm Gianna swirling off the US East Coast on 1 February 2026. NASA Worldview, public domain (https://commons.wikimedia.org/wiki/File:Pre-Groundhog_Day_Bomb_Cyclone_2026-02-01_1350Z.jpg).
The page also shows an AI illustration of this hypothesis; it is not a photograph.

## 9. The sea floor has a long memory

Forecasting · 90 days · https://ocean.sig.ai/ocean-stories.html#forecasts

**What we saw.** Across 40 offshore areas, NOAA’s survey ships found the autumn sea floor at 10.7 °C in the 1970s and 11.8 °C in the 2010s. Their 16,199 bottom measurements also show that the GLORYS reanalysis, which our model learned from, warms the Gulf of Maine floor about a third too fast.

**What our model says.** Our AI model of the shelf forecasts one day at a time. For a week it matches the best simple method we tested: let today’s warm or cold spell slowly fade. After that the fading spell wins, and even **90 days** ahead it beats the average for the date.

**Our hypothesis.** Warm and cold spells at the sea floor last for months, so one- to three-month outlooks of bottom temperature, and of the whale and fish habitat that depends on it, are possible. Feeding real measurements into the model as it runs should stop its warm drift. **Next test:** data assimilation, our next step for the world model.

Figure: Typical error of sea-floor temperature forecasts across the shelf, in °C. Lower is better.

How we know: NOAA’s bottom trawl surveys; SIG.AI’s shelf emulator, scored on forecasts issued from 2021 on, which it never saw in training. [See the scores](https://ocean.sig.ai/world-model.html#shelf-emulator)

Photo: NOAA Ship Henry B. Bigelow under way at sea. Peter Gamache, public domain (https://commons.wikimedia.org/wiki/File:NOAA_Ship_Henry_B_Bigelow.jpg).
The page also shows an AI illustration of this hypothesis; it is not a photograph.

## 10. The strongest waves are the hardest to work in

Wave power · 1 in 10 · https://ocean.sig.ai/ocean-stories.html#wave-power

**What we saw.** Two NOAA buoys show the trade-off. Far offshore, about 500 km from land, waves carried **a third more power** than they did 37 km off Newport, Oregon: 45 against 34 kW for each metre of wave crest, 2012–2025. But crews need calm seas to install and repair a machine. Pick a random moment between October and March: off Newport, the chance that waves would stay under 2.5 m for the next two days was 18%. Far offshore it was **10%**.

**What our model says.** We corrected 14 years of wave data to match the buoys and ran them through the published power table of Reference Model 3, a public US design. Its average output climbs from 24% of rated power 14 km off Newport to 29% at 56 km, then slowly to 41% about 1,000 km out. But that design is [intended for water 40 to 100 m deep](https://www.osti.gov/biblio/1819890). Of the 2,289 squares of sea we mapped, only **43** have room for it at that depth over soft sea floor and outside protected areas, all within about 40 km of land. The best of them reaches 29%. Heceta Bank, farther out, is also the right depth, but it is mostly rock and a protected fish habitat. Close to shore the map is a little too hopeful: its winter chance of calm is 2 to 7 points higher than seven buoys measured.

**Our hypothesis.** The best first sites off Oregon and Washington lie a few tens of kilometres out, not where the waves are strongest. For this machine, depth is what decides it, and then rock rules out the ground farthest from land. Repair delays alone would not: in our test they favoured sites near a port only if a machine broke down about four times a year or more. Machines built for deep water, with no cable to shore, could go further. **Next test:** add fishing grounds, above all crab, and costs to the map, then check it against the first machines at the PacWave South test site, now expected to make power in 2028.

Figure: How average output and the winter chance of two calm days change with distance from land. Lines: our map, due west of Newport. Dots: eleven buoys off Oregon, Washington and northern California, at their own distance from land.

How we know: Wave buoys run by NOAA and the Coastal Data Information Program; the Copernicus WAVERYS wave record, corrected to those buoys; Reference Model 3’s power table; NOAA’s ETOPO 2022 depth map. A square has room if at least 10 km² of it is 40–100 m deep over soft sea floor, about 0.8 km from charted cables, and outside the Olympic Coast sanctuary and the areas closed to bottom trawling to protect fish habitat. In the repair test a boat sails at 10 knots, works for 24 hours and needs waves under 2.5 m throughout. The output is calculated, not measured. [Read the wave study](https://ocean.sig.ai/waves.html)

Photo: The red nose of a Pelamis wave-power machine bursting through a wave off Portugal, 2008. P123, Wikimedia Commons, public domain (https://commons.wikimedia.org/wiki/File:Pelamis_bursts_out_of_a_wave.JPG).
The page also shows an AI illustration of this hypothesis; it is not a photograph. An interactive map there lets readers set limits on water depth and sea floor, winter calm and distance from land and see which squares of sea are left.

## 11. The toxin arrives in a week and stays all winter

Razor clams · 164 days · https://ocean.sig.ai/ocean-stories.html#razor-clams

**What we saw.** Washington has tested its razor clams for domoic acid, a nerve toxin made by a tiny alga, since 1991. We read all 7,143 tests from five ocean beaches. A beach closes when any sample reaches 20 parts per million, and toxin closures have covered 11 to 17% of all days since then on the four main beaches. The longest lasted 431 days. This autumn the toxin passed the limit on the two southern beaches. Twin Harbors met the rule again after six weeks. Long Beach first passed the limit on 30 September, has had no digs this season, and still tested at **25 to 42** parts per million on 7 December.

**What our model says.** Our model treats the coast as one system. A bloom lasts about a week, reaches every beach and typically multiplies the toxin in the clams by 2.7. Then the clams clear it slowly: half is gone in about 43 days in early summer, but it takes **164 days** in winter. We tested it on 493 forecasts for closed beaches in years it had not seen. Its error was 19% lower than a standard statistical forecast, and less than half that of going by how long past closures lasted. For Long Beach it gives a 13% chance of meeting the reopening rule by 1 March and even odds by 20 April. This is research, not an official forecast.

**Our hypothesis.** Once the toxin is in the clams, how long a beach stays closed depends on the clams and the season, not on the ocean that week. We ran 20 tests of ocean measurements, from winds and upwelling to water temperature, El Niño and algae counted in the surf. None improved the forecast. So a closure that starts in autumn should usually last into spring: all six earlier autumn closures at Long Beach lasted until 31 March or later. **Next test:** Long Beach itself. We will score this forecast against the state’s tests through spring 2027, then try the model on Oregon’s beaches.

Figure: Top: how long razor clams take to lose half their domoic acid, by time of year, in our model. Bottom: our research forecast for Long Beach from the state’s tests of 7 December 2026. It is not an official forecast. Half-life of domoic acid in razor clams in our model: 88 days in August to November, 164 in December to February, 74 in March to May and 43 in June and July. For Long Beach, over the limit since 30 September 2026 by the state’s rule, the chance of meeting the state’s reopening rule is 6% by 1 February 2027, 13% by 1 March, 26% by 29 March, 56% by 26 April, 82% by 24 May and 93% by 21 June. Even odds fall on 20 April.

How we know: Razor clam toxin tests by the Washington State Department of Health, 1991–2026, from the state’s lab record and the Department of Fish and Wildlife’s beach pages. “Closed” here means our reading of the state’s rule from those tests: at or above 20 parts per million until two clean rounds about a week apart. The model and its scores are SIG.AI’s. Before you dig or eat, check the state: only the Washington State Department of Health can say that clams are safe, and only the Department of Fish and Wildlife opens a beach. The state's latest toxin tests: https://wdfw.wa.gov/fishing/basics/domoic-acid/levels · [Read the razor clam study](https://ocean.sig.ai/razor-clams.html)

Photos: A razor clam dig at Kalaloch Beach, Olympic National Park, in 2012. Olympic National Park, public domain (https://commons.wikimedia.org/wiki/File:KIC4731_Morning_Razor_Clam_Dig_Kalaloch_Beach_Olympic_NP_Washington_(22478231263).jpg). Razor clams on Quinault Beach, on the Quinault Indian Reservation in Washington, in 1972. Gene Daniels, US National Archives, public domain (https://commons.wikimedia.org/wiki/File:RAZOR_CLAMS_ON_QUINAULT_BEACH._THE_CLAMS_ARE_SOLD_COMMERCIALLY_BY_THE_QUINAULT_INDIAN_RESERVATION_-_NARA_-_545082.jpg).
This story has no AI illustration.

## Questions and answers

### Why are North Atlantic right whales seen less often in the Gulf of Maine?

In NOAA’s aerial surveys, right whales turned up in 5.0% of searched patches of sea in 2006–2010 and 2.4% in 2011–2015. Our habitat model, trained only on the earlier years, expected about two-thirds of that drop from changing water conditions and food, mostly warming at the sea floor. Our hypothesis is that the warming moved the copepods the whales eat.

### Are fish moving north off the US East Coast?

Many are. Between the 1970s and the 2010s, the centre of NOAA’s autumn survey catch moved about 173 km north for black sea bass, 110 km for mackerel, 94 km for summer flounder and 84 km for lobster. Cod and herring stayed put, and haddock moved 41 km south.

### Why do so few Atlantic salmon return to Maine?

About 1 in 550 hatchery-raised young salmon has come back as an adult since 2020, against about 1 in 80 in the 1980s. Warmer springs off Maine explain only a small part of the decline; our hypothesis is that it is decided on the feeding grounds off Labrador and West Greenland.

### Does a warm spring make plankton bloom earlier?

At the Martha’s Vineyard Coastal Observatory, the spring bloom of the cyanobacterium *Synechococcus* came about 5 days earlier for each extra 1 °C of April water between 2003 and 2018. Our world model’s April temperatures give almost the same relationship: 5.3 days per degree, against 5.6 with the observatory’s thermometer.

### How far ahead can AI forecast ocean temperature at the sea floor?

Our AI model of the Northeast US shelf matches the best simple method for about a week. Beyond that, letting today’s warm or cold spell slowly fade does better, and even 90 days ahead it beats the average for the date.

### How do you choose a site for wave power?

Start with the energy in the waves. Then ask how much of it a machine can turn into power, how often the sea is calm enough to install and repair it, how rough the worst storms get, and how far it is to a port and the grid. Water depth, the sea floor, fishing and wildlife can each rule a place out. A 2016 US national laboratory ranking scored sites on six criteria but left out seasons, extreme storms, port distance and permits. Our map adds the seasons, calm spells, water depth, the type of sea floor, charted cables and protected areas. It does not cover fishing, and Oregon’s crab pots are [mostly set in 18 to 91 m of water](https://www.dfw.state.or.us/mrp/shellfish/commercial/crab/), almost the same depths this machine needs.

### Why do Washington’s razor clam beaches close for so long?

A tiny alga, *Pseudo-nitzschia*, sometimes makes domoic acid, a nerve toxin. Razor clams take it up within days and hold it for months, and cooking or freezing does not destroy it. Washington closes a beach when any sample reaches 20 parts per million and reopens it only after two clean rounds of tests, 7 to 10 days apart. In our model of the state’s tests since 1991, clams lose half their toxin in about 43 days in early summer but 164 days in winter, so an autumn closure usually lasts into spring. For what is open and what is safe, check the Washington Department of Fish and Wildlife and the Washington State Department of Health.

### Are these official NOAA statistics?

No. They are SIG.AI research results built from public data, much of it NOAA’s, together with our own models. Each story links to its data sources, and the hypotheses are labelled as unproven.

## Why it matters: the fishing economy

- **444,000** jobs from Maine to North Carolina were supported by the seafood industry in 2021, counting imports.
- **25,400** jobs catching seafood in Maine, the most of any state from Maine to North Carolina.
- **3 in 4** dollars of New England’s $1.97 billion fishing revenue in 2021 came from lobster and sea scallops.
- **New Bedford** is the busiest commercial fishing community from Maine to North Carolina, far ahead of the rest.

Sources: NOAA's Fisheries Economics of the United States, 2021, and Community Social Vulnerability Indicators, 2022.

## Where the numbers come from

These are SIG.AI research results built from public data and our own models, not official NOAA statistics or management advice, and nothing here says that shellfish are safe to eat or that a beach is open. Numbers are rounded; the linked studies give the full methods.

- **Whales:** NOAA’s North Atlantic Right Whale Sighting Survey, 2006–2015 ([InPort 27526](https://www.fisheries.noaa.gov/inport/item/27526)); right whale abundance from NOAA Fisheries in NOAA’s [ecodata](https://github.com/NOAA-EDAB/ecodata); copepod counts from NOAA’s EcoMon survey (NCEI accession 0187513).
- **Fish and the sea floor:** NOAA Northeast Fisheries Science Center bottom trawl surveys ([autumn](https://www.fisheries.noaa.gov/inport/item/22560)), compiled by [OceanAdapt](https://github.com/pinskylab/OceanAdapt) at Rutgers University.
- **Fish stocks and the fishing economy:** NOAA Fisheries [Stock SMART](https://apps-st.fisheries.noaa.gov/stocksmart/), [Fisheries Economics of the United States](https://www.fisheries.noaa.gov/national/sustainable-fisheries/fisheries-economics-united-states) and the Community Social Vulnerability Indicators.
- **Salmon:** Gulf of Maine Atlantic salmon returns and return rates from NOAA’s Northeast Fisheries Science Center, published in [ecodata](https://github.com/NOAA-EDAB/ecodata).
- **Plankton bloom:** Hunter-Cevera et al. (2020), *Limnology and Oceanography*, [doi:10.1002/lno.11374](https://doi.org/10.1002/lno.11374); data [Seasons of Syn](https://zenodo.org/records/5012019), CC0.
- **Storm:** the NSF Ocean Observatories Initiative’s Coastal Pioneer array.
- **Wave power:** NOAA’s [National Data Buoy Center](https://www.ndbc.noaa.gov/) (stations 46050 off Newport and 46005 far offshore, and six more) and the [Coastal Data Information Program](https://cdip.ucsd.edu/); the Copernicus Marine [WAVERYS](https://doi.org/10.48670/moi-00022) reanalysis; Reference Model 3 from the [System Advisor Model](https://github.com/NatLabRockies/SAM) library. Water depth: NOAA’s [ETOPO 2022](https://www.ncei.noaa.gov/products/etopo-global-relief-model). Cables: [MarineCadastre](https://hub.marinecadastre.gov/). Olympic Coast sanctuary: [NOAA boundary file](https://sanctuaries.noaa.gov/library/imast_gis.html), where [federal rules](https://www.law.cornell.edu/cfr/text/15/922.152) bar most structures on the sea floor. Sea floor: the [substrate map](https://www.pacificfishhabitat.org/data/) of the Pacific Marine and Estuarine Fish Habitat Partnership. Protected fish habitat: [federal fishing rules](https://www.law.cornell.edu/cfr/text/50/660.78). Siting criteria: Kilcher and Thresher (2016), [doi:10.2172/1330617](https://doi.org/10.2172/1330617). PacWave South’s timetable: [Central Lincoln People’s Utility District](https://clpud.org/2026/10/pacwave-from-concept-to-reality/), October 2026. Methods and scores: the [wave study](https://ocean.sig.ai/waves.html).
- **Razor clams:** Domoic acid tests of razor clam meat by the Washington State Department of Health, 1991–2024, in the lab record published with [C. Free’s domoic acid forecasting work](https://github.com/cfree14/domoic_acid_forecast) (Free, Moore and Trainer 2022, [doi:10.1016/j.hal.2022.102226](https://doi.org/10.1016/j.hal.2022.102226)), and the Washington Department of Fish and Wildlife’s [domoic acid pages](https://wdfw.wa.gov/fishing/basics/domoic-acid/levels), read 26 December 2026; its [razor clam season page](https://wdfw.wa.gov/fishing/shellfishing-regulations/razor-clams). Expert bloom forecasts: McCabe, Hickey and Trainer (2023), [doi:10.1016/j.hal.2023.102480](https://doi.org/10.1016/j.hal.2023.102480). Week-ahead toxin forecasts: [DATect](https://github.com/ansoncchen/DATect-Forecasting-Domoic-Acid). Ocean measurements tested: NOAA buoys 46041 and 46029, NOAA’s upwelling and climate indices, the NSF Ocean Observatories Initiative’s Washington moorings, the state’s counts of algae in the surf and the Copernicus WAVERYS wave record.
- **Our models:** SIG.AI’s whale and fish habitat models and the shelf emulator (the world model) use the GLORYS12 reanalysis and other ocean data. This page uses E.U. Copernicus Marine Service information. See the [whale habitat study](https://ocean.sig.ai/whale-habitat.html) and the [world model](https://ocean.sig.ai/world-model.html#shelf-emulator).

Cite as: SIG.AI (2026). Ocean stories: whales, fish and a warming sea. SIG.AI Ocean, 26 December 2026. https://ocean.sig.ai/ocean-stories.html
