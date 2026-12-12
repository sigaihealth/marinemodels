const {after, before, test} = require("node:test");
const assert = require("node:assert/strict");
const {createServer} = require("node:http");
const {createHash} = require("node:crypto");
const {readFileSync} = require("node:fs");
const {Client} = require("@modelcontextprotocol/sdk/client/index.js");
const {StreamableHTTPClientTransport} = require("@modelcontextprotocol/sdk/client/streamableHttp.js");
const {makeHandler} = require("./handler.cjs");
const {samples, sampleHashes} = require("../site/assets/plankton-examples.mjs");
const catalog = require("../site/assets/model-catalog.json");
const archive = require("../site/assets/glonet-midatlantic-2024.json");
const {pioneer} = require("../world-model/evidence.json");

const example = readFileSync(require.resolve("../site/assets/whoi-coscinodiscus-reference.png"));
const upstream = [];
const state = {model_sha256: "a".repeat(64), ctd_through: "2026-11-25T04:00:00Z", storms: [{paired: 20}], study_complete: false};
async function fixtureFetch(url, opts) {
  upstream.push({url, method: opts.method || "GET", consent: opts.headers?.["X-Upload-Consent"]});
  if (url === "https://ocean.sig.ai/assets/whoi-coscinodiscus-reference.png") return new Response(example);
  if (url === "https://ocean.sig.ai/api/plankton/predict") {
    assert.deepEqual(Buffer.from(opts.body), example);
    assert.equal(opts.method, "POST");
    assert.equal(opts.headers["Content-Type"], "image/png");
    return Response.json({model: "SIG.AI Plankton Classifier", version: "fixture", score_type: "softmax",
      image_sha256: sampleHashes.whoi, candidates: [{label: "one", score: 0.6}, {label: "two", score: 0.3}, {label: "three", score: 0.1}],
      retained: Boolean(opts.headers["X-Upload-Consent"]), extra_private_field: "must not be returned"});
  }
  if (url === "https://ocean.sig.ai/api/plankton/ifcb") {
    assert.deepEqual(Buffer.from(opts.body), example);
    assert.equal(opts.method, "POST");
    assert.equal(opts.headers["Content-Type"], "image/png");
    return Response.json({model: "SIG.AI IFCB Classifier", version: "9.1.1", score_type: "softmax", image_sha256: sampleHashes.whoi,
      candidates: [{label: "Coscinodiscus", score: 0.88}, {label: "Thalassiosira", score: 0.02}, {label: "Chrysochromulina", score: 0.01},
        {label: "Dictyochales", score: 0.005}, {label: "Gyrodinium", score: 0.004}],
      views: 8, scale_bar_strip_removed: false, white_padding_trimmed: false,
      scale_bar_painted_out: false, answer: {label: "Coscinodiscus", rank: "Genus", level: "class", score: 0.88, threshold: 0.75},
      retained: Boolean(opts.headers["X-Upload-Consent"]), extra_private_field: "must not be returned"});
  }
  if (url === "https://raw.githubusercontent.com/sigaihealth/marinemodels/pioneer-storm-scores/state.json") return Response.json(state);
  throw new Error("Unexpected upstream route");
}

let http, url, client;
before(async () => {
  http = createServer(makeHandler(fixtureFetch));
  await new Promise(resolve => http.listen(0, "127.0.0.1", resolve));
  url = new URL("http://127.0.0.1:" + http.address().port + "/api/mcp");
  client = new Client({name: "ocean-integration-test", version: "1.0"});
  await client.connect(new StreamableHTTPClientTransport(url));
});
after(async () => {
  if (client) await client.close();
  if (http) await new Promise(resolve => http.close(resolve));
});
async function call(name, args = {}) {
  const response = await client.callTool({name, arguments: args});
  assert.ok(!response.isError, response.content[0]?.text);
  assert.deepEqual(JSON.parse(response.content[0].text), response.structuredContent);
  return response.structuredContent;
}

test("MCP handshake, tool discovery, dataset directory and source links", async () => {
  const {tools} = await client.listTools();
  assert.equal(tools.length, 13);
  const {resources} = await client.listResources();
  const data = JSON.parse((await client.readResource({uri: resources[0].uri})).contents[0].text);
  assert.deepEqual(data, (await call("list_datasets")).datasets);
  assert.deepEqual((await call("list_datasets", {query: "ZooScan"})).datasets.map(d => d.id), ["pelgas"]);
});

test("model search keeps lanes, access and trial links, with repeatable pages", async () => {
  const first = await call("search_models", {limit: 1});
  const second = await call("search_models", {offset: first.next_offset, limit: 1});
  assert.equal(first.total, catalog.models.length);
  assert.notEqual(first.records[0].name, second.records[0].name);
  const glonet = await call("search_models", {lane: "ocean-physics", query: "GLONET"});
  const record = glonet.records.find(r => r.name === "GLONET");
  assert.equal(record.source, catalog.models.find(m => m.name === "GLONET").source);
  assert.equal(record.actionUrl, "https://ocean.sig.ai/try-forecast.html");
});

test("Gianna replay retains sensor times, QC and missing wind, including empty dates", async () => {
  const day = await call("get_pioneer_observations", {utc_date: "2026-02-01", limit: 1});
  const {sample_url, ...row} = day.records[0];
  assert.deepEqual(row, pioneer.samples.find(r => r.time.startsWith("2026-02-01")));
  assert.equal(row.windMs, null);
  assert.ok(sample_url.includes(row.binId));
  assert.deepEqual((await call("get_pioneer_observations", {utc_date: "2000-01-01"})).records, []);
});

test("archived GLONET series matches the exact native levels, dates and baseline", async () => {
  const params = {reference_date: "2024-07-02", site: "central", depth_m: 0.494025, variable: "so"};
  const data = await call("get_glonet_forecast", params);
  const run = archive.forecasts.find(f => f.referenceDate === params.reference_date);
  const series = run.profiles.central["0.494025"].so;
  assert.deepEqual(data.daily.map(row => row.date), run.dates);
  assert.deepEqual(data.daily.map(row => row.forecast), series.forecast);
  assert.ok(data.daily.every(row => row.persistence === series.persistence));
  assert.equal(data.units, "dimensionless");
  assert.equal((await client.callTool({name: "get_glonet_forecast", arguments: {...params, depth_m: 100}})).isError, true);
});

test("frozen scores report observation cutoffs and checksum of the exact source", async () => {
  const result = await call("get_pioneer_storm_scores");
  assert.deepEqual(result.storms, state.storms);
  assert.equal(result.ctd_through, state.ctd_through);
  assert.equal(result.record_sha256, createHash("sha256").update(JSON.stringify(state)).digest("hex"));
});

test("whale habitat results give survey scores and the corrected 2010 shift, and forecast rows for one species", async () => {
  const all = await call("get_whale_habitat_results");
  assert.deepEqual(all.species.map(s => s.id), ["right", "humpback", "fin", "sei", "minke"]);
  assert.ok(all.species.every(s => s.survey_models && s.shift_2010 && !s.outlooks_8_90_days));
  assert.equal(all.survey.cell_days, 35034);
  assert.match(all.interpretation, /training years/);
  assert.equal(all.page, "https://ocean.sig.ai/whale-habitat.html");
  const right = (await call("get_whale_habitat_results", {species: "right"})).species;
  assert.equal(right.length, 1);
  const expected = right[0].shift_2010.expected_2011_2015;
  assert.ok(expected["ocean conditions and prey; bottom temperature left out"].expected_share >
    expected["ocean conditions and prey; bottom temperature as is"].expected_share);
  assert.ok(right[0].forecasts_1_14_days.some(r => r.source === "world model" && r.lead_days === 14));
  assert.ok(Object.values(right[0].outlooks_8_90_days).every(rows => rows.some(r => r.source === "damped persistence")));
});

test("shelf outlook returns the latest issue with box-mean anomalies by lead and the recipe's skill", async () => {
  const o = await call("get_shelf_outlook", {});
  assert.match(o.issue_day, /^\d{4}-\d{2}-\d{2}$/);
  assert.deepEqual(o.box_mean_anomalies.map(r => r.lead), [7, 14, 30, 45, 60, 90]);
  assert.ok(o.box_mean_anomalies.every(r => Math.abs(r.surface_anom) < 10 && Math.abs(r.bottom_anom) < 10));
  assert.deepEqual(o.region, {latitude: [34, 44], longitude: [-76, -64]});
  assert.ok(o.recipe_skill_against_observations.surface_temperature_against_oisst.rows.length > 0);
  assert.ok(o.page.endsWith("#shelf-latest-outlook"));
  const past = o.past_outlooks_against_oisst;
  assert.match(past.oisst_through, /^\d{4}-\d{2}-\d{2}$/);
  assert.ok(Array.isArray(past.by_lead) && past.issues_checked >= 0);
  assert.ok(past.by_lead.length > 0 || past.next_check === null || /^\d{4}-\d{2}-\d{2}$/.test(past.next_check.day));
  const bottom = o.past_outlooks_against_emolt;
  assert.ok(bottom, "past_outlooks_against_emolt");
  assert.match(bottom.emolt_through, /^\d{4}-\d{2}-\d{2}$/);
  assert.ok(bottom.by_lead.every(r => r.n > 0 && r.forecast_mae >= 0 && r.climatology_mae >= 0));
});

test("Cold Pool gives every summer beside NOAA's index, the outlook's record, and one summer with year", async () => {
  const all = await call("get_cold_pool", {});
  assert.equal(all.years[0].year, 2006);
  assert.deepEqual(all.cube_summers, [all.years[0].year, all.years.at(-1).year]);
  assert.ok(all.skill.cpi.outlook_rmse < all.skill.cpi.climatology_rmse);
  assert.ok(all.agreement_with_noaa.cpi > 0.9);
  assert.ok(all.years.every(r => Math.abs(r.cpi) < 5 && Math.abs(r.cpi_outlook) < 5));
  assert.ok(all.outlook === null ? /^\d{4}-06-01$/.test(all.next_issue) : all.outlook.cpi.low < all.outlook.cpi.high);
  const one = await call("get_cold_pool", {year: 2024});
  assert.equal(one.years.length, 1);
  assert.ok(one.years[0].cpi < 0 && one.years[0].noaa_cpi < 0, "2024 was a cold summer on the bottom in both indices");
  assert.match((await call("get_cold_pool", {year: 2099})).status, /no summer 2099/);
});

test("shelf outlook gives the mid-depth levels, and one level in full with depth_m", async () => {
  const all = (await call("get_shelf_outlook", {})).below_surface;
  assert.equal(all.levels_m.length, 8);
  assert.ok(all.recipe_skill_against_measurements.rows.every(r => r.lead_days === "1-7" || r.lead_days === "61-90"));
  assert.ok(all.recipe_skill_against_measurements.rows.some(r => r.targets.startsWith("OOI Pioneer")));
  assert.ok(Array.isArray(all.past_outlooks_against_gliders.by_depth_lead));
  if (all.status) {
    assert.match(all.status, /no mid-depth outlook/);
  } else {
    assert.deepEqual(all.by_depth.map(l => l.depth_m), all.levels_m);
    assert.ok(all.by_depth.every(l => l.anomaly_by_lead.map(r => r.lead).join() === "7,14,30,45,60,90"
      && l.anomaly_by_lead.every(r => Math.abs(r.anomaly) < 10)));
  }
  const one = (await call("get_shelf_outlook", {depth_m: 50})).below_surface;
  assert.equal(one.depth_m, 47.4);
  assert.equal(one.recipe_skill_against_measurements.rows.length, 15);
  assert.ok(one.recipe_skill_against_measurements.rows.every(r => r.depth_m === 47));
  if (!one.status) {
    assert.equal(one.by_depth.length, 1);
    assert.ok(one.by_depth[0].box_mean_anomaly.every(r => Math.abs(r.anomaly - r.offset - r.signal) < 0.02));
  }
});

test("shelf emulator skill reports errors by lead against GLORYS and, for bottom temperature, NOAA's measurements", async () => {
  const bottom = await call("get_shelf_emulator_skill", {variable: "bottom_temperature"});
  assert.equal(bottom.model, "original");
  assert.equal(bottom.run_id, "legacy-step256948");
  const rows = bottom.against_glorys_issue_days_from_2021.bottom_temperature.rows;
  assert.deepEqual(rows.map(r => r.lead_days), [1, 3, 7, 14, 21, 30, 45, 60, 75, 90]);
  assert.ok(rows.at(-1).rmse.damped_world_model < rows.at(-1).rmse.world_model);
  assert.equal(bottom.bottom_temperature_against_noaa.points, 16199);
  const surface = await call("get_shelf_emulator_skill", {model: "heat_flux", variable: "surface_temperature"});
  assert.equal(surface.run_id, "20261201T095128Z");
  assert.deepEqual(Object.keys(surface.against_glorys_issue_days_from_2021), ["surface_temperature"]);
  assert.equal(surface.bottom_temperature_against_noaa, undefined);
  assert.equal(surface.observation_outlook, undefined);
  const obs = await call("get_shelf_emulator_skill", {variable: "surface_temperature"});
  const sRows = obs.observation_outlook.surface_temperature_against_oisst.rows;
  assert.deepEqual(sRows.map(r => r.lead_days), [1, 3, 7, 14, 21, 30, 45, 60, 75, 90]);
  assert.ok(sRows.every(r => r.rmse_from_2021.recipe <= r.rmse_from_2021.damped_oisst_persistence));
  assert.equal(obs.observation_outlook.bottom_temperature_against_noaa, undefined);
  assert.equal(bottom.observation_outlook.bottom_temperature_against_noaa.rows.length, 5);
  const em = bottom.observation_outlook.bottom_temperature_against_emolt.rows;
  assert.equal(em.length, 5);
  assert.ok(em[0].rmse.recipe < em[0].rmse.damped_glorys_persistence);
  assert.equal(obs.observation_outlook.bottom_temperature_against_emolt, undefined);
  const gl = bottom.observation_outlook.bottom_temperature_against_gliders.rows;
  assert.equal(gl.length, 5);
  assert.ok(gl[0].rmse.recipe < gl[0].rmse.damped_glorys_persistence);
  assert.equal(obs.observation_outlook.bottom_temperature_against_gliders, undefined);
});

test("OC3M covers valid reflectance, ties and the strict ratio boundary", async () => {
  const equal = await call("estimate_chlorophyll", {rrs443: 0.004, rrs488: 0.004, rrs547: 0.004});
  assert.equal(equal.chlorophyll_a_mg_m3, 10 ** 0.26294);
  assert.deepEqual(equal.selected_blue_wavelengths_nm, [443, 488]);
  const edge = await client.callTool({name: "estimate_chlorophyll", arguments: {rrs443: 30, rrs488: 3, rrs547: 1}});
  assert.equal(edge.isError, true);
});

test("single PNG inference uses only the prediction service and never echoes image bytes", async () => {
  const before = upstream.length;
  const sample = await call("classify_plankton", {sample: "whoi"});
  const own = await call("classify_plankton", {png_base64: example.toString("base64"), agree_to_storage: true});
  assert.equal(sample.image_sha256, sampleHashes.whoi);
  // A sample is never kept and needs no agreement; a caller's own PNG is sent only with the person's agreement.
  assert.deepEqual(upstream.slice(before).filter(r => r.url.endsWith("/predict")).map(r => r.consent),
    [undefined, "keep-train-evaluate-v2"]);
  assert.equal(sample.kept_by_sigai, undefined);
  assert.equal(own.kept_by_sigai, true);
  assert.match(own.deletion, /ocean@sig\.ai/);
  assert.equal(own.retained, undefined);
  assert.equal(sample.input.roi, samples.whoi.roi);
  assert.deepEqual(sample.candidates, own.candidates);
  assert.equal(own.extra_private_field, undefined);
  assert.ok(!JSON.stringify(own).includes(example.toString("base64")));
  assert.deepEqual(upstream.slice(before).map(r => r.url), [
    "https://ocean.sig.ai/assets/whoi-coscinodiscus-reference.png",
    "https://ocean.sig.ai/api/plankton/predict", "https://ocean.sig.ai/api/plankton/predict"]);
  for (const args of [{}, {sample: "whoi", png_base64: "eA=="}, {png_base64: "eA=="}, {url: "https://example.org/crop.png"},
    {png_base64: example.toString("base64")}, {png_base64: example.toString("base64"), agree_to_storage: false}]) {
    assert.equal((await client.callTool({name: "classify_plankton", arguments: args})).isError, true);
  }
  assert.equal(upstream.length, before + 3);
});

test("IFCB inference uses only the hosted service, needs agreement for a caller's PNG and returns five candidates", async () => {
  const before = upstream.length;
  const sample = await call("classify_ifcb", {sample: "whoi"});
  const own = await call("classify_ifcb", {png_base64: example.toString("base64"), agree_to_storage: true});
  assert.equal(sample.model, "SIG.AI IFCB Classifier");
  assert.equal(sample.mode, "ifcb_163_class");
  assert.equal(sample.candidates.length, 5);
  assert.equal(sample.views, 8);
  assert.deepEqual([sample.scale_bar_strip_removed, sample.white_padding_trimmed, sample.scale_bar_painted_out], [false, false, false]);
  assert.deepEqual(sample.answer, {label: "Coscinodiscus", rank: "Genus", level: "class", score: 0.88, threshold: 0.75});
  assert.equal(sample.merged_labels, undefined);
  assert.equal(sample.input.instrument, "IFCB");
  assert.equal(sample.kept_by_sigai, undefined);
  assert.equal(own.kept_by_sigai, true);
  assert.equal(own.extra_private_field, undefined);
  assert.ok(!JSON.stringify(own).includes(example.toString("base64")));
  assert.deepEqual(upstream.slice(before).map(r => [r.url, r.consent]), [
    ["https://ocean.sig.ai/assets/whoi-coscinodiscus-reference.png", undefined],
    ["https://ocean.sig.ai/api/plankton/ifcb", undefined],
    ["https://ocean.sig.ai/api/plankton/ifcb", "keep-train-evaluate-v2"]]);
  // The ZooScan sample is not an IFCB image; a caller's PNG needs the person's agreement.
  for (const args of [{sample: "pelgas"}, {png_base64: example.toString("base64")}, {sample: "whoi", png_base64: "eA=="}, {}]) {
    assert.equal((await client.callTool({name: "classify_ifcb", arguments: args})).isError, true);
  }
  assert.equal(upstream.length, before + 3);
  const {tools} = await client.listTools();
  for (const name of ["classify_plankton", "classify_ifcb"]) {
    assert.equal(tools.find(t => t.name === name).annotations.readOnlyHint, false, name + " keeps images, so it is not read-only");
  }
});

test("HTTP endpoint rejects unsupported methods and unrelated browser origins", async () => {
  assert.equal((await fetch(url)).status, 405);
  const rejected = await fetch(url, {method: "POST", headers: {origin: "https://example.org"}});
  assert.equal(rejected.status, 403);
  assert.match(rejected.headers.get("cache-control"), /no-store/);
});

test("source atlas search filters by kind, licence and link status, and pages repeatably", async () => {
  const atlas = require("../site/assets/ocean-sources.json");
  const all = await call("search_sources", {limit: 12});
  assert.equal(all.total, atlas.length);
  assert.ok(all.lanes.includes("plankton-imaging"));
  const ifcb = await call("search_sources", {query: "IFCB", kind: "dataset", licence: "open", limit: 12});
  assert.ok(ifcb.total > 0);
  for (const r of ifcb.records) {
    assert.equal(r.kind, "dataset");
    assert.equal(r.licence_group, "Open");
    assert.match(r.workspace, /^https:\/\/ocean\.sig\.ai\/ocean-sources\.html#/);
  }
  const broken = await call("search_sources", {link_status: "broken", limit: 12});
  assert.equal(broken.total, atlas.filter(s => s.check?.status === "broken").length);
  const next = await call("search_sources", {offset: 5, limit: 5});
  assert.equal(next.records[0].name, (await call("search_sources", {limit: 12})).records[5].name);
  const summary = JSON.parse((await client.readResource({uri: "ocean://workspace/sources"})).contents[0].text);
  assert.equal(summary.total, atlas.length);
  assert.equal(summary.lanes.reduce((n, lane) => n + lane.primary, 0), atlas.length);
  const merged = atlas.reduce((n, s) => n + (s.other_lane_slugs || []).length, 0);
  assert.ok(merged > 0);
  assert.equal(summary.lanes.reduce((n, lane) => n + lane.count, 0), atlas.length + merged);
});

test("atlas licence, sign-up and lane filters follow the corrected groups", async () => {
  const atlas = require("../site/assets/ocean-sources.json");
  const all = async args => {
    const first = await call("search_sources", {...args, limit: 12});
    const records = [...first.records];
    for (let offset = 12; offset < first.total; offset += 12) records.push(...(await call("search_sources", {...args, offset, limit: 12})).records);
    return records;
  };
  const open = await all({licence: "open"});
  assert.equal(open.length, atlas.filter(s => s.licence_group === "Open").length);
  assert.ok(open.every(r => !/^(unclear|per[ -])/i.test(r.license)), "an 'unclear' or 'per dataset' licence is grouped Open");
  assert.ok(!open.some(r => /-nd\b|no[- ]?deriv/i.test(r.license)), "a no-derivatives licence is grouped Open");
  assert.ok(!open.some(r => r.name.startsWith("BAGEL")));
  const unknown = await all({sign_up: "unknown"});
  assert.equal(unknown.length, atlas.filter(s => s.sign_up === "unknown").length);
  assert.ok(unknown.every(r => r.sign_up === "unknown"));
  const onRequest = atlas.filter(s => /on request/i.test(s.access_method));
  assert.ok(onRequest.length && onRequest.every(s => s.sign_up === "restricted"));
  const entry = atlas.find(s => s.other_lane_slugs?.length);
  const lane = await all({lane: entry.other_lane_slugs[0]});
  assert.ok(lane.some(r => r.name === entry.name), "a merged entry is missing from its other lane");
  for (const status of ["blocked", "rate limited", "refused"]) {
    assert.equal((await call("search_sources", {link_status: status})).total, atlas.filter(s => s.check?.status === status).length);
  }
});

test("the atlas entry for this server names every registered tool", async () => {
  const atlas = require("../site/assets/ocean-sources.json");
  const own = atlas.find(s => s.access_url === "https://ocean.sig.ai/api/mcp");
  const {tools} = await client.listTools();
  for (const t of tools) assert.ok(own.description.includes(t.name), t.name + " is missing from the atlas entry");
});

test("the atlas page searches the same fields as search_sources and lists merged entries under each lane", async () => {
  const atlas = require("../site/assets/ocean-sources.json");
  const page = readFileSync(require.resolve("../site/ocean-sources.html"), "utf8");
  const decode = s => s.replace(/<[^>]*>/g, "").replace(/&quot;/g, '"').replace(/&#x27;/g, "'").replace(/&lt;/g, "<")
    .replace(/&gt;/g, ">").replace(/&amp;/g, "&");
  const sections = [...page.matchAll(/<section class="sources-lane" id="([^"]+)"><h2>([^<]*) <span>(\d+)<\/span><\/h2>([\s\S]*?)<\/section>/g)];
  const laneName = new Map(sections.map(m => [m[1], decode(m[2])]));
  const cards = new Map();
  for (const [, slug, , count, body] of sections) {
    const articles = [...body.matchAll(/<article class="source" data-id="(\d+)" data-lanes="([^"]*)"[\s\S]*?<\/article>/g)];
    assert.equal(articles.length, Number(count), "section count for " + slug);
    for (const [html, id, lanes] of articles) {
      const fields = [...html.matchAll(/<h3>([\s\S]*?)<\/h3>|<p class="(?:meta|desc)">([\s\S]*?)<\/p>|<dd data-s>([\s\S]*?)<\/dd>/g)]
        .map(m => decode(m[1] ?? m[2] ?? m[3]));
      cards.set(id, [...fields, ...lanes.split(" ").map(s => laneName.get(s))].join(" ").toLowerCase());
    }
  }
  assert.equal(cards.size, atlas.length);
  for (const query of ["api", "licence", "check", "account", "ice", "IFCB", "radar", "bioacoustics", "cc-by"]) {
    const words = query.toLowerCase().split(/\s+/);
    const pageCount = [...cards.values()].filter(text => words.every(w => text.includes(w))).length;
    assert.equal(pageCount, (await call("search_sources", {query})).total, "page and MCP disagree on '" + query + "'");
  }
});

test("archived GLONET responses carry the lead-pattern summary and interpretation", async () => {
  const flagged = await call("get_glonet_forecast", {reference_date: "2024-01-02", site: "west", depth_m: 0.494025, variable: "thetao"});
  assert.match(flagged.interpretation, /not a measure of accuracy/);
  assert.equal(flagged.lead_pattern.direction_reversals, 8);
  assert.equal(flagged.lead_pattern.alternating, true);
  assert.match(flagged.note, /reverses direction 8 times out of a possible 8/);
  assert.ok(Math.abs(flagged.lead_pattern.lead1_minus_persistence + 3.85) < 0.01);
  const plain = await call("get_glonet_forecast", {reference_date: "2024-07-02", site: "central", depth_m: 0.494025, variable: "so"});
  assert.equal(plain.lead_pattern.alternating, false);
  assert.equal(plain.note, undefined);
  assert.ok(plain.interpretation);
  const {tools} = await client.listTools();
  assert.match(tools.find(t => t.name === "get_glonet_forecast").title, /beside GLO12 persistence/);
});
