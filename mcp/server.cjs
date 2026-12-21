const {createHash} = require("node:crypto");
const {McpServer} = require("@modelcontextprotocol/sdk/server/mcp.js");
const {z} = require("zod");
const catalog = require("../site/assets/model-catalog.json");
const atlas = require("../site/assets/ocean-sources.json");
const archive = require("../site/assets/glonet-midatlantic-2024.json");
const {pioneer} = require("../world-model/evidence.json");
const whales = require("../world-model/whale-habitat/results.json");
const shelf = require("../world-model/shelf-emulator/skill.json");
const shelfLatest = require("../world-model/shelf-emulator/latest_outlook.json");
const shelfRecord = require("../world-model/shelf-emulator/outlook_scores.json");
const shelfMid = require("../world-model/shelf-emulator/latest_mid_outlook.json");
const shelfMidRecord = require("../world-model/shelf-emulator/mid_outlook_scores.json");
const shelfMidSkill = require("../world-model/shelf-emulator/mid_outlook_skill.json");
const coldPool = require("../world-model/shelf-emulator/cold_pool.json");
const whoi = require("../site/assets/whoi-coscinodiscus-reference.json");
const pelgas = require("../site/assets/pelgas-chaetognatha.json");
const {oc3m} = require("../site/assets/oc3m.mjs");
const classifier = require("./classifier.cjs");

const origin = "https://ocean.sig.ai";
const scoresURL = "https://raw.githubusercontent.com/sigaihealth/marinemodels/pioneer-storm-scores/state.json";
const reportURL = "https://github.com/sigaihealth/marinemodels/blob/pioneer-storm-scores/REPORT.md";
const methodsURL = "https://github.com/sigaihealth/marinemodels/tree/main/world-model/pioneer-fixed-confirmation";
const repoURL = "https://github.com/sigaihealth/marinemodels";
const lanes = new Map(catalog.lanes.map(lane => [lane.id, lane]));
const atlasLanes = [...new Set(atlas.map(s => s.lane_slug))].sort();
const laneNames = new Map(atlas.map(s => [s.lane_slug, s.lane_name]));
// A merged entry belongs to its own lane and to every lane it was merged from, as on the atlas page.
const entryLanes = s => [s.lane_slug, ...(s.other_lane_slugs || [])];
const licenceGroups = {open: "Open", "share-alike": "Share-alike", "non-commercial-or-restricted": "Non-commercial or restricted", unclear: "Unclear"};
const linkStatuses = ["ok", "needs login", "blocked", "rate limited", "api", "refused", "broken", "error", "unreachable", "no link"];
// The whale habitat study and the shelf emulator's skill (docs/whale_habitat_study.md, docs/shelf_emulator_skill.md).
const whaleInterpretation = "A habitat chance is the chance that a standard NOAA aerial survey of a 1/12-degree cell sees the " +
  "species that day, not how many animals are there. AUC is 0.5 for chance and 1 for a perfect ranking of surveyed " +
  "cell-days. The survey years (2006-2015) are inside the emulator's 2006-2020 training years, so forecast and outlook " +
  "scores are a best case. The Duke density models were fitted on surveys that include these, so their AUC is not an " +
  "independent check. Shares are fractions of surveyed cell-days. Research results, not management advice.";
const whaleSources = [
  {name: "NOAA NEFSC North Atlantic Right Whale Sighting Survey (InPort 27526)", license: "US Government data"},
  {name: "Duke University MGEL habitat-based density models via NOAA CoastWatch ERDDAP", license: "CC BY 4.0; cite Roberts et al. (2016) Scientific Reports 6:22615"},
  {name: "NOAA EcoMon zooplankton and CTD data (NCEI accession 0187513) and NEFSC bottom-trawl survey bottom temperatures", license: "US Government data"},
  {name: "Copernicus Marine Service GLORYS12, GlobColour and DUACS; NOAA OISST v2.1; ERA5 (Copernicus Climate Change Service)", license: "Each provider's terms; Copernicus information used with attribution"}
];
const shelfInterpretation = "Scores against GLORYS use issue days from 2021 on, which neither the emulator nor its damping " +
  "saw; scores against NOAA's measured bottom temperatures are mostly in the 2006-2020 training years. A damped forecast " +
  "keeps a fitted share of the forecast's departure from the day-of-year climatology; damped persistence does the same with " +
  "the issue day's anomaly. The emulator learns GLORYS, so its real-world skill is bounded by GLORYS's own errors (1.42 C " +
  "mean absolute error at measured bottom points). Forecasts hold the issue day's weather. Research results, not an operational forecast.";
const shelfSources = [
  {name: "Copernicus Marine Service GLORYS12 reanalysis", license: "Copernicus Marine Service information, used with attribution"},
  {name: "ERA5 (Copernicus Climate Change Service)", license: "Contains modified Copernicus Climate Change Service information"},
  {name: "NOAA NEFSC bottom-trawl survey and EcoMon (NCEI accession 0187513) bottom temperatures", license: "US Government data"},
  {name: "eMOLT (Environmental Monitors on Lobster Traps and Large Trawlers, with NOAA NEFSC) near-real-time bottom temperatures, erddap.emolt.net eMOLT_RT", license: "Free to use and redistribute; not intended for legal use"},
  {name: "Research gliders, U.S. IOOS National Glider Data Assembly Center (gliders.ioos.us): Rutgers University, Ocean Observatories Initiative (NSF), WHOI, Stony Brook University, University of Delaware, University of Maine, VIMS and others", license: "Open licences that vary by deployment: most unrestricted; others CC BY 4.0, OOI open data policy, or U.S. Navy approved for public release"},
  {name: "NOAA OISST v2.1 sea-surface temperature", license: "US Government data"}
];
// The outlook recipe scored against observations (original model only): surface against OISST, bottom against NOAA EcoMon, eMOLT and gliders.
const shelfOutlook = variable => {
  const o = shelf.observation_outlook;
  if (variable === "mixed_layer_depth") return undefined;
  const pick = {surface_temperature: ["surface_temperature_against_oisst"],
    bottom_temperature: ["bottom_temperature_against_noaa", "bottom_temperature_against_emolt", "bottom_temperature_against_gliders"]};
  const {surface_temperature_against_oisst, bottom_temperature_against_noaa, bottom_temperature_against_emolt,
    bottom_temperature_against_gliders, ...rest} = o;
  return {...rest, ...(variable ? Object.fromEntries(pick[variable].map(k => [k, o[k]])) :
    {surface_temperature_against_oisst, bottom_temperature_against_noaa, bottom_temperature_against_emolt,
      bottom_temperature_against_gliders})};
};
// The mid-depth outlook (5-222 m) of the latest issue, if it came with it; with depth_m, one level in full.
const nearestLevel = depth => shelfMidSkill.levels_m.reduce((a, b) => Math.abs(b - depth) < Math.abs(a - depth) ? b : a);
const shelfMidCaution = "No emulator below the surface: each level's start (the analysis) is corrected towards research " +
  "gliders' profiles from the previous 90 days, then its anomaly is damped by lead. offset is the fitted mean difference " +
  "between measurements and the GLORYS climatology where gliders fly (GLORYS runs warmer at 25-90 m), kept at every lead; " +
  "signal is the part that comes from the corrected start. Recipe errors are at glider, Pioneer and Argo locations, not box-wide.";
function shelfBelowSurface(depth) {
  const level = depth === undefined ? undefined : nearestLevel(depth);
  const current = Boolean(shelfMid.issue) && shelfMid.issue === shelfLatest.issue;
  const skill = {scored_on: shelfMidSkill.scored_on, fitted_on: shelfMidSkill.fitted_on, metric: shelfMidSkill.metric,
    methods: shelfMidSkill.methods, caution: shelfMidSkill.caution,
    rows: level === undefined ? shelfMidSkill.rows.filter(r => r.lead_days === "1-7" || r.lead_days === "61-90")
      : shelfMidSkill.rows.filter(r => nearestLevel(r.depth_m) === level)};
  const past = {gliders_through: shelfMidRecord.gliders_through, issues_checked: shelfMidRecord.issues_scored,
    window_days: shelfMidRecord.window_days, method: shelfMidRecord.method,
    by_depth_lead: shelfMidRecord.by_depth_lead.filter(r => level === undefined || nearestLevel(r.depth) === level)};
  const head = {levels_m: shelfMidSkill.levels_m, ...(level === undefined ? {} : {depth_m: level})};
  if (!current) return {...head,
    status: "This issue has no mid-depth outlook" + (shelfMid.issue ? " (the latest one is " + shelfMid.issue + ")." : ": none has been issued yet."),
    recipe_skill_against_measurements: skill, past_outlooks_against_gliders: past};
  const levels = shelfMid.levels.filter(l => level === undefined || nearestLevel(l.depth_m) === level);
  return {...head, units: shelfMid.units, method: shelfMid.method, caution: shelfMidCaution,
    by_depth: level === undefined ? levels.map(l => ({depth_m: l.depth_m, glider_cell_days_used: l.glider_cell_days_used,
      start_anomaly: l.start_anomaly, anomaly_by_lead: l.box_mean_anomaly.map(r => ({lead: r.lead, day: r.day, anomaly: r.anomaly}))}))
      : levels,
    recipe_skill_against_measurements: skill, past_outlooks_against_gliders: past,
    ...(level === undefined ? {more: "Name depth_m for one level in full: offset and signal by lead, all recipe errors and past checks at that depth."} : {})};
}
const shelfModels = {original: "legacy-step256948", heat_flux: "20261201T095128Z"};
const shelfVariables = ["surface_temperature", "bottom_temperature", "mixed_layer_depth"];
for (const runId of Object.values(shelfModels)) {
  if (!shelf.runs.some(r => r.run_id === runId)) throw new Error("Shelf emulator results lack run " + runId);
}
// Shown with every archived GLONET series. It describes what the archive shows; it does not claim a cause.
const glonetInterpretation = "The difference between GLONET and persistence shows how far GLONET's output departs from the " +
  "starting GLO12 analysis, including the offset between GLONET's 1/4° grid and GLO12's 1/12° grid. It is not a " +
  "measure of accuracy, which requires independent observations. In these archived " +
  "runs, consecutive GLONET lead days often alternate up and down, by up to about 3.4 °C at frontal cells, and odd and " +
  "even leads can sit on two separate branches. Do not read single-lead values or day-to-day changes as ocean change.";

function leadPattern(forecast, persistence) {
  const round = value => Number.isFinite(value) ? Math.round(value * 1e4) / 1e4 : null;
  const mean = values => values.length ? values.reduce((a, b) => a + b, 0) / values.length : NaN;
  const steps = forecast.slice(1).map((value, i) => Math.sign(value - forecast[i]));
  const reversals = steps.slice(1).filter((step, i) => step && steps[i] && step === -steps[i]).length;
  const odd = forecast.filter((v, i) => i % 2 === 0 && Number.isFinite(v));
  const even = forecast.filter((v, i) => i % 2 === 1 && Number.isFinite(v));
  const complete = forecast.every(Number.isFinite);
  return {direction_reversals: complete ? reversals : null, of_possible: forecast.length - 2,
    alternating: complete && reversals >= forecast.length - 4,
    odd_lead_mean: round(mean(odd)), even_lead_mean: round(mean(even)), odd_minus_even: round(mean(odd) - mean(even)),
    lead1_minus_persistence: round(forecast[0] - persistence), lead2_minus_persistence: round(forecast[1] - persistence)};
}
const datasets = [
  {id: "pioneer-gianna", title: pioneer.name + " · Winter Storm Gianna", instrument: "IFCB, CTD, fluorometer and meteorology",
    source: pioneer.sources.station, workspace: origin + "/pioneer_playback.html", tool: "get_pioneer_observations"},
  {id: "oceanbench-glonet", title: archive.title, instrument: "Ocean model grids",
    source: "https://github.com/mercator-ocean/oceanbench", workspace: origin + "/try-forecast.html", tool: "get_glonet_forecast"},
  {id: "pioneer-storm-scores", title: "Frozen six-hour Pioneer salinity forecast verification", instrument: "CTD, current meter, waves and astronomical tides",
    source: reportURL, workspace: origin + "/world-model.html#forecast", tool: "get_pioneer_storm_scores"},
  {id: "whoi-nes", title: whoi.dataset, instrument: "IFCB", license: whoi.license,
    source: whoi.doi, workspace: origin + "/sigai-plankton.html", tool: "classify_plankton", sample: "whoi"},
  {id: "pelgas", title: pelgas.dataset, instrument: "ZooScan", license: pelgas.license,
    source: pelgas.doi, workspace: origin + "/sigai-plankton.html", tool: "classify_plankton", sample: "pelgas"},
  {id: "ventana-v4277", title: "MBARI DeepSea-MOT · ROV Ventana V4277", instrument: "ROV camera",
    source: "https://huggingface.co/datasets/MBARI-org/DeepSea-MOT", workspace: origin + "/v4277.html"}
];

function result(data) {
  return {structuredContent: data, content: [{type: "text", text: JSON.stringify(data)}]};
}
function search(text, query) {
  return query.trim().toLowerCase().split(/\s+/).every(word => text.toLowerCase().includes(word));
}
// The atlas page searches the same fields (scripts/sync_ocean_sources.py marks them), so both give the same answer.
function searchText(s) {
  return [s.name, s.operator, s.country_or_region, s.description, ...entryLanes(s).map(slug => laneNames.get(slug)),
    s.access_method, s.license].join(" ");
}

function createServer(fetcher = fetch) {
  const server = new McpServer({name: "sigai-ocean", version: "1.10.0"}, {
    instructions: "Cite source URLs and identify the instrument, site and dates. Model suggestions, archived forecasts and measured observations have different evidentiary status."
  });
  // The classify tools are not read-only: SIG.AI keeps a caller's own PNG (sent with the person's agreement).
  function tool(name, title, description, inputSchema, execute, openWorldHint = false, readOnlyHint = true) {
    server.registerTool(name, {title, description, inputSchema: z.strictObject(inputSchema),
      annotations: {readOnlyHint, destructiveHint: false, openWorldHint}},
    async args => result(await execute(args)));
  }
  const query = z.string().trim().max(120).default("");
  const pagination = {
    offset: z.number().int().min(0).default(0),
    limit: z.number().int().min(1).max(12).default(5)
  };
  function page(rows, offset, limit) {
    return {total: rows.length, offset, next_offset: offset + limit < rows.length ? offset + limit : null,
      records: rows.slice(offset, offset + limit)};
  }

  tool("list_datasets", "Find Ocean datasets", "Find public collections by title, instrument or ID, with sources and available Ocean tools.",
    {query}, ({query}) => ({datasets: datasets.filter(d => search([d.id, d.title, d.instrument].join(" "), query)),
      source: origin + "/collaborate.html#agent-access"}));

  tool("search_sources", "Search the Ocean source atlas", "Find marine datasets, AI models, benchmarks and data services from the " + atlas.length + "-entry source atlas, with licence, sign-up requirement, access method, a command or URL to try and a dated link check. Sign-up 'unknown' means the access terms are not known.",
    {query, lane: z.enum(atlasLanes).optional(), kind: z.enum(["dataset", "model", "benchmark", "service"]).optional(),
      licence: z.enum(Object.keys(licenceGroups)).optional(), sign_up: z.enum(["none", "account", "restricted", "unknown"]).optional(),
      link_status: z.enum(linkStatuses).optional(), ...pagination},
    ({query, lane, kind, licence, sign_up, link_status, offset, limit}) => {
      const rows = atlas.filter(s => (!lane || entryLanes(s).includes(lane)) && (!kind || s.kind === kind)
        && (!licence || s.licence_group === licenceGroups[licence]) && (!sign_up || s.sign_up === sign_up)
        && (!link_status || s.check?.status === link_status)
        && search(searchText(s), query)
      ).map(s => ({name: s.name, kind: s.kind, lane: s.lane_slug, ...(s.other_lane_slugs ? {other_lanes: s.other_lane_slugs} : {}),
        operator: s.operator, country_or_region: s.country_or_region,
        description: s.description, license: s.license, licence_group: s.licence_group, registration: s.registration, sign_up: s.sign_up,
        access_method: s.access_method, access_url: s.access_url, example_access: s.example_access, source_url: s.source_url,
        link_check: s.check, workspace: origin + "/ocean-sources.html#" + s.lane_slug}));
      return {lanes: atlasLanes, ...page(rows, offset, limit), source: origin + "/assets/ocean-sources.json"};
    });

  tool("search_models", "Search Ocean models", "Find models and their licenses, availability, benchmarks and trial links within a scientific task lane.",
    {query, lane: z.enum(catalog.lanes.map(lane => lane.slug)).optional(), ...pagination}, ({query, lane, offset, limit}) => {
      const rows = catalog.models.filter(m => {
        const group = lanes.get(m.lane);
        return (!lane || lane === group.slug) && search([m.name, m.task, m.input, m.output, group.name, m.accessGroup].join(" "), query);
      }).map(m => {
        const group = lanes.get(m.lane);
        return {...m, lane: group.slug, workspace: origin + "/model-catalog.html#" + group.slug,
          ...(m.actionUrl ? {actionUrl: new URL(m.actionUrl, origin).href} : {})};
      });
      return {catalog_verified: catalog.verified, lanes: catalog.lanes.map(l => l.slug), ...page(rows, offset, limit),
        source: origin + "/assets/model-catalog.json"};
    });

  tool("get_pioneer_observations", "Read Pioneer storm observations", "Read Gianna acquisitions and their matched sensor values with original UTC times, quality flags and missing values. Filter by a UTC date or page through the six-day replay.",
    {utc_date: z.iso.date().optional(), ...pagination}, ({utc_date, offset, limit}) => {
      const rows = pioneer.samples.filter(s => !utc_date || s.time.startsWith(utc_date)).map(s => ({
        ...s, sample_url: pioneer.sampleUrlTemplate.replace("{binId}", s.binId)
      }));
      return {event: pioneer.event, station: pioneer.station, start_utc: pioneer.startUtc, end_exclusive_utc: pioneer.endExclusiveUtc,
        units: pioneer.units, qc: pioneer.qc, matching: pioneer.matching, interpretation: pioneer.interpretation,
        ...page(rows, offset, limit), sources: pioneer.sources, workspace: origin + "/pioneer_playback.html"};
    });

  tool("get_glonet_forecast", "Read archived GLONET output beside GLO12 persistence", "Return ten dated daily values from an archived OceanBench GLONET run beside the matched GLO12 persistence value, with a lead_pattern summary and an interpretation note. The difference from persistence is departure from the starting state, not skill. Depth is in metres.",
    {reference_date: z.enum(archive.forecasts.map(f => f.referenceDate)), site: z.enum(archive.sites.map(s => s.id)),
      depth_m: z.union(archive.depths.map(d => z.literal(d))), variable: z.enum(Object.keys(archive.variables))},
    ({reference_date, site, depth_m, variable}) => {
      const run = archive.forecasts.find(f => f.referenceDate === reference_date);
      const series = run.profiles[site][String(depth_m)][variable];
      const pattern = leadPattern(series.forecast, series.persistence);
      return {title: archive.title, reference_date, site: archive.sites.find(s => s.id === site), depth_m,
        variable: archive.variables[variable].name, units: archive.variables[variable].units, grid: archive.grid,
        baseline: archive.baseline, time: archive.time, precision: archive.precision, provider: archive.provider,
        interpretation: glonetInterpretation, lead_pattern: pattern,
        ...(pattern.alternating ? {note: "In this series the day-to-day change reverses direction " + pattern.direction_reversals +
          " times out of a possible " + pattern.of_possible + ". The alternation is in the archived model output; treat single leads with caution."} : {}),
        daily: run.dates.map((date, i) => ({date, lead_days: i + 1, forecast: series.forecast[i], persistence: series.persistence})),
        sources: run.sources, workspace: origin + "/try-forecast.html"};
    });

  tool("get_pioneer_storm_scores", "Read the latest published Pioneer storm scores", "Read the frozen six-hour salinity model's latest published verification, including paired hours, observations still missing and gain over persistence.",
    {}, async () => {
      const response = await fetcher(scoresURL, {redirect: "error", cache: "no-store", signal: AbortSignal.timeout(9000)});
      if (!response.ok) throw new Error("The published verification record is temporarily unavailable.");
      const raw = await response.text();
      const state = JSON.parse(raw);
      if (!Array.isArray(state.storms) || !state.model_sha256 || !state.ctd_through || typeof state.study_complete !== "boolean") {
        throw new Error("The published verification record has an unexpected format.");
      }
      return {target: "Practical salinity (PSS-78, dimensionless)", lead_hours: 6,
        gain_definition: "Persistence MAE minus frozen-model MAE on paired observations. Positive gain favors the model.",
        ...state, retrieved_at_utc: new Date().toISOString(), record_sha256: createHash("sha256").update(raw).digest("hex"),
        source: scoresURL, report: reportURL, methods: methodsURL};
    }, true);

  tool("get_whale_habitat_results", "Read SIG.AI's whale habitat study", "Read habitat-model results for right, humpback, fin, sei and minke whales on the Northeast US shelf, trained on NOAA's 2006-2015 aerial surveys with their absences: held-out AUC, the right whale's 2010 shift with the reanalysis bottom temperature corrected to NOAA measurements or left out, and habitat forecasts (1-14 days) and outlooks (8-90 days) from SIG.AI's shelf emulator. Without species, a summary for all five; name a species for its forecast and outlook rows.",
    {species: z.enum(whales.species.map(s => s.id)).optional()},
    ({species}) => ({
      title: "Whale habitat on the Northeast US shelf", region: {latitude: [34, 44], longitude: [-76, -64], grid: "1/12 degree"},
      survey: whales.survey, emulator_runs: whales.outlook_runs,
      species: whales.species.filter(s => !species || s.id === species).map(s => species ? s : {
        id: s.id, name: s.name, scientific_name: s.scientific_name, cell_days_with_species: s.cell_days_with_species,
        share_of_cell_days: s.share_of_cell_days, survey_models: s.survey_models, shift_2010: s.shift_2010}),
      bottom_temperature_corrections: whales.bottom_temperature_corrections, interpretation: whaleInterpretation,
      sources: whaleSources, page: origin + "/whale-habitat.html", methods: repoURL + "/blob/main/docs/whale_habitat_study.md"}));

  tool("get_shelf_emulator_skill", "Read the shelf emulator's forecast skill", "Read the SIG.AI Northeast US shelf emulator's errors from 1 to 90 days against the GLORYS reanalysis (issue days from 2021) beside damped persistence and the day-of-year climatology, the share of its anomaly worth keeping at each lead, and its bottom-temperature errors against NOAA's measurements by region. For the original model it also returns the outlook recipe scored against observations: the emulator started from GLORYS corrected towards observations, used beside satellite and NOAA persistence, against OISST at the surface and NOAA bottom temperatures. Choose the original or the heat-flux retrained model, and optionally one variable.",
    {model: z.enum(Object.keys(shelfModels)).default("original"), variable: z.enum(shelfVariables).optional()},
    ({model, variable}) => {
      const run = shelf.runs.find(r => r.run_id === shelfModels[model]);
      const glorys = run.against_glorys_issue_days_from_2021;
      return {title: "SIG.AI Northeast US shelf emulator: skill from 1 to 90 days", model, run_id: run.run_id,
        region: {latitude: [34, 44], longitude: [-76, -64], grid: "1/12 degree, 11 levels from 0.5 m to 541 m"},
        against_glorys_issue_days_from_2021: variable ? {[variable]: glorys[variable]} : glorys,
        ...(!variable || variable === "bottom_temperature" ? {bottom_temperature_against_noaa: run.bottom_temperature_against_noaa} : {}),
        ...(model === "original" && shelfOutlook(variable) ? {observation_outlook: shelfOutlook(variable)} : {}),
        interpretation: shelfInterpretation, sources: shelfSources, page: origin + "/world-model.html#shelf-emulator",
        methods: repoURL + "/blob/main/docs/shelf_emulator_skill.md"};
    });

  tool("get_shelf_outlook", "Read the latest shelf temperature outlook", "Read SIG.AI's latest research outlook for the Northeast US shelf (34-44 N, 76-64 W): mean surface and bottom temperature anomalies over the shelf box at 7, 14, 30, 45, 60 and 90 days, against the 2006-2020 day-of-year climatology. It also says how the outlook was started, how old the weather it holds is, the recipe's errors against observations, and how past weekly outlooks did once their days arrived: against NOAA's satellite analysis at the surface, and against the fishermen's eMOLT bottom sensors at the bottom. Below the surface it gives box-mean anomalies at eight depths from 5 to 222 m, started from the analysis corrected towards research gliders' profiles and damped by lead, with the recipe's errors at gliders, OOI Pioneer moorings and Argo floats; name depth_m (0-250) for the nearest level in full. Research only, not an operational forecast.",
    {depth_m: z.number().min(0).max(250).optional()}, ({depth_m}) => ({title: "SIG.AI Northeast US shelf outlook", ...shelfLatest,
      below_surface: shelfBelowSurface(depth_m),
      recipe_skill_against_observations: shelfOutlook(),
      past_outlooks_against_oisst: {oisst_through: shelfRecord.oisst_through, issues_checked: shelfRecord.issues_scored,
        next_check: shelfRecord.next_check, method: shelfRecord.method, by_lead: shelfRecord.by_lead, recent: shelfRecord.rows},
      ...(shelfRecord.bottom_against_emolt ? {past_outlooks_against_emolt: {
        emolt_through: shelfRecord.bottom_against_emolt.emolt_through, issues_checked: shelfRecord.bottom_against_emolt.issues_scored,
        window_days: shelfRecord.bottom_against_emolt.window_days, method: shelfRecord.bottom_against_emolt.method,
        by_lead: shelfRecord.bottom_against_emolt.by_lead, recent: shelfRecord.bottom_against_emolt.by_issue_lead,
        caution: "Scored only where eMOLT's gear fished (mostly near the coast, under 100 m); with few measurements the " +
          "numbers change a lot from week to week."}} : {}),
      interpretation: "Box means hide large differences inside the box: see the maps on the page. The surface starts from " +
        "NOAA's satellite analysis and the deeper ocean from Copernicus Marine's GLO12 analysis: its temperatures as published, " +
        "with salinity and currents at a few depths shifted by their mean difference from GLORYS. The mid-depth anomalies at 45 " +
        "and 60 days are equal because one damping is fitted for days 31 to 60. The weather is held at its last available day. Beyond about two weeks the recipe is close to " +
        "carrying today's anomaly forward, which it beats by 0.4-2.7% at the surface.",
      sources: [...shelfSources, {name: "Copernicus Marine Service GLO12 global analysis and forecast (anfc)",
        license: "Copernicus Marine Service information, used with attribution"},
        {name: "OOI Coastal Pioneer Array moorings (NSF Ocean Observatories Initiative), recipe errors only", license: "OOI open data policy"},
        {name: "Argo floats (Argo GDAC), recipe errors only", license: "Argo data are freely available without restriction (cite Argo, doi:10.17882/42182)"}],
      page: origin + "/world-model.html#shelf-latest-outlook", methods: repoURL + "/blob/main/docs/shelf_emulator_skill.md"}));

  tool("get_cold_pool", "Read the Mid-Atlantic Cold Pool index and outlook", "Read SIG.AI's record of the Mid-Atlantic Cold Pool, the band of cold bottom water on the Mid-Atlantic Bight and Southern New England shelf (20-200 m) each summer: the June-September bottom temperature anomaly index rebuilt from the GLORYS reanalysis for every summer since 2006 beside NOAA's index, the 1 June outlook from the April-May bottom anomaly with its leave-one-year-out errors, this summer's outlook once issued (each 1 June), and where measurements show GLORYS's summer bottom too cold on the inshore edge. Name year for one summer. Research only, not an operational forecast.",
    {year: z.number().int().min(2006).max(2100).optional()}, ({year}) => {
      const {years, ...rest} = coldPool;
      const pick = year === undefined ? years : years.filter(r => r.year === year);
      return {title: "SIG.AI Mid-Atlantic Cold Pool", ...rest, years: pick,
        ...(year !== undefined && !pick.length ? {status: `no summer ${year} in the record (${rest.cube_summers.join("-")})` +
          (rest.outlook && rest.outlook.year === year ? "; see outlook for its forecast" : "")} : {}),
        interpretation: "Values are degrees C against 2006-2025; negative is a colder Cold Pool. cpi is the index from " +
          "GLORYS in SIG.AI's shelf cube, noaa_cpi NOAA's GLORYS-based index minus its own 2006-2025 mean, cpi_outlook the " +
          "1 June outlook with that summer left out of the fit, cpi_corrected the index after the bottom is corrected " +
          "towards NOAA, eMOLT and glider measurements. An outlook's low-high range is plus or minus its leave-one-year-out " +
          "RMSE; carrying the spring anomaly forward does almost as well, so the spring tells which way a summer leans " +
          "more than how far. inshore gives measured minus GLORYS bottom temperature on the inshore edge (20-40 m, north of " +
          "40.5 N), June-September and the rest of the year.",
        page: origin + "/world-model.html#shelf-cold-pool", methods: repoURL + "/blob/main/docs/shelf_emulator_skill.md#the-cold-pool"};
    });

  tool("estimate_chlorophyll", "Estimate chlorophyll from MODIS reflectance", "Calculate NASA's R2022 OC3M band-ratio estimate from three remote-sensing reflectances in inverse steradians.",
    {rrs443: z.number(), rrs488: z.number(), rrs547: z.number()}, ({rrs443, rrs488, rrs547}) => {
      const value = oc3m([rrs443, rrs488, rrs547]);
      if (value.error) throw new Error(value.error);
      return {...value.record, input_origin: "caller-supplied reflectance", source: origin + "/try-ocean-color.html",
        reference: "https://oceandata.sci.gsfc.nasa.gov/files/atbd/atbd-obdaac-chlorophyll-a.pdf"};
    });

  tool("classify_plankton", "Classify one plankton crop", "Send one public example or one permitted PNG to SIG.AI's hosted shared 101-class classifier and get three provisional candidates. SIG.AI keeps a PNG you send, with no expiry, and may use it to train and evaluate its classifiers, so set agree_to_storage only after the person who supplied it agrees. Public examples are not kept.",
    classifier.inputSchema, args => classifier.classify(args, fetcher), true, false);
  tool("classify_ifcb", "Classify one IFCB image with SIG.AI's latest model", "Send one public IFCB example or one permitted Imaging FlowCytobot PNG to the SIG.AI IFCB Classifier (version 9.1, 168 classes: genera, higher groups, detritus and imaging artifacts) and get five provisional candidates plus one answer, which names a broader group of the WoRMS class tree when the model cannot tell its candidates apart. A scale-bar strip along the image's bottom edge is cut off, white padding is trimmed and a scale bar drawn inside the image is painted out first. It runs on SIG.AI's server and its weights are not public. SIG.AI keeps a PNG you send, with no expiry, and may use it to train and evaluate its classifiers, so set agree_to_storage only after the person who supplied it agrees. Public examples are not kept.",
    classifier.ifcbInputSchema, args => classifier.classifyIfcb(args, fetcher), true, false);

  const resourceURI = "ocean://workspace/datasets";
  server.registerResource("datasets", resourceURI, {title: "Ocean research datasets", mimeType: "application/json",
    description: "Dataset sources and the Ocean tools that can use them."}, async () => ({
    contents: [{uri: resourceURI, mimeType: "application/json", text: JSON.stringify(datasets)}]
  }));
  const atlasURI = "ocean://workspace/sources";
  server.registerResource("sources", atlasURI, {title: "Ocean source atlas", mimeType: "application/json",
    description: "Lanes, counts and download location for the " + atlas.length + "-entry source atlas. Use search_sources for records."}, async () => ({
    contents: [{uri: atlasURI, mimeType: "application/json", text: JSON.stringify({
      total: atlas.length, page: origin + "/ocean-sources.html", data: origin + "/assets/ocean-sources.json",
      // count includes entries merged in from another lane, like the page's lane buttons; primary counts each entry once.
      lanes: atlasLanes.map(slug => ({slug, name: laneNames.get(slug), count: atlas.filter(s => entryLanes(s).includes(slug)).length,
        primary: atlas.filter(s => s.lane_slug === slug).length})),
      kinds: Object.fromEntries(["dataset", "model", "benchmark", "service"].map(k => [k, atlas.filter(s => s.kind === k).length]))})}]
  }));
  return server;
}
module.exports = {createServer};
