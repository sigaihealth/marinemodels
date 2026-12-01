const {createHash} = require("node:crypto");
const {McpServer} = require("@modelcontextprotocol/sdk/server/mcp.js");
const {z} = require("zod");
const catalog = require("../site/assets/model-catalog.json");
const atlas = require("../site/assets/ocean-sources.json");
const archive = require("../site/assets/glonet-midatlantic-2024.json");
const {pioneer} = require("../world-model/evidence.json");
const whoi = require("../site/assets/whoi-coscinodiscus-reference.json");
const pelgas = require("../site/assets/pelgas-chaetognatha.json");
const {oc3m} = require("../site/assets/oc3m.mjs");
const classifier = require("./classifier.cjs");

const origin = "https://ocean.sig.ai";
const scoresURL = "https://raw.githubusercontent.com/sigaihealth/marinemodels/pioneer-storm-scores/state.json";
const reportURL = "https://github.com/sigaihealth/marinemodels/blob/pioneer-storm-scores/REPORT.md";
const methodsURL = "https://github.com/sigaihealth/marinemodels/tree/main/world-model/pioneer-fixed-confirmation";
const lanes = new Map(catalog.lanes.map(lane => [lane.id, lane]));
const atlasLanes = [...new Set(atlas.map(s => s.lane_slug))].sort();
const laneNames = new Map(atlas.map(s => [s.lane_slug, s.lane_name]));
// A merged entry belongs to its own lane and to every lane it was merged from, as on the atlas page.
const entryLanes = s => [s.lane_slug, ...(s.other_lane_slugs || [])];
const licenceGroups = {open: "Open", "share-alike": "Share-alike", "non-commercial-or-restricted": "Non-commercial or restricted", unclear: "Unclear"};
const linkStatuses = ["ok", "needs login", "blocked", "rate limited", "api", "refused", "broken", "error", "unreachable", "no link"];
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
  const server = new McpServer({name: "sigai-ocean", version: "1.5.1"}, {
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

  tool("estimate_chlorophyll", "Estimate chlorophyll from MODIS reflectance", "Calculate NASA's R2022 OC3M band-ratio estimate from three remote-sensing reflectances in inverse steradians.",
    {rrs443: z.number(), rrs488: z.number(), rrs547: z.number()}, ({rrs443, rrs488, rrs547}) => {
      const value = oc3m([rrs443, rrs488, rrs547]);
      if (value.error) throw new Error(value.error);
      return {...value.record, input_origin: "caller-supplied reflectance", source: origin + "/try-ocean-color.html",
        reference: "https://oceandata.sci.gsfc.nasa.gov/files/atbd/atbd-obdaac-chlorophyll-a.pdf"};
    });

  tool("classify_plankton", "Classify one plankton crop", "Send one public example or one permitted PNG to SIG.AI's hosted shared 101-class classifier and get three provisional candidates. SIG.AI keeps a PNG you send, with no expiry, and may use it to train and evaluate its classifiers, so set agree_to_storage only after the person who supplied it agrees. Public examples are not kept.",
    classifier.inputSchema, args => classifier.classify(args, fetcher), true, false);
  tool("classify_ifcb", "Classify one IFCB image with SIG.AI's latest model", "Send one public IFCB example or one permitted Imaging FlowCytobot PNG to the SIG.AI IFCB Classifier (version 5, 163 classes: genera, higher groups, detritus and imaging artifacts) and get five provisional candidates plus one answer, which names a broader group of the WoRMS class tree when the model cannot tell its candidates apart. It runs on SIG.AI's server and its weights are not public. SIG.AI keeps a PNG you send, with no expiry, and may use it to train and evaluate its classifiers, so set agree_to_storage only after the person who supplied it agrees. Public examples are not kept.",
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
