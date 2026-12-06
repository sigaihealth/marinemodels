// Hosted trial of the SIG.AI IFCB Classifier. Inference runs on SIG.AI's server; the weights never reach the browser.
// SIG.AI keeps an image a person sends (terms of November 29, 2026), so their own image needs their agreement first.
import {samples, sampleHashes} from "./plankton-examples.mjs";

const CONSENT = "keep-train-evaluate-v2";
const maxBytes = 2 * 1024 * 1024;
const get = id => document.getElementById(id);
const form = get("ifcb-form");
const upload = get("ifcb-file");
const consent = get("ifcb-consent");
const run = get("ifcb-run");
const status = get("ifcb-status");
let downloadUrl;
let busy = false;

function selection() {
  const file = upload.files[0];
  if (file) return {title: file.name, file};
  const choice = form.querySelector('input[name="ifcb-sample"]:checked');
  return choice ? {...samples[choice.value], key: choice.value} : null;
}

function say(text, error = false) {
  status.textContent = text;
  status.classList.toggle("error", error);
}

function ready() {
  const image = selection();
  const own = Boolean(image?.file);
  get("ifcb-consent-box").hidden = !own;
  run.disabled = busy || !image || (own && !consent.checked);
  return image;
}

function prompt(image) {
  if (!image) return "Choose an example or a PNG.";
  return image.file && !consent.checked ? "To classify your own image, agree to SIG.AI keeping it." : "Ready to classify.";
}

function clearResult() {
  get("ifcb-results").hidden = true;
  if (downloadUrl) URL.revokeObjectURL(downloadUrl);
  downloadUrl = undefined;
  get("ifcb-download").removeAttribute("href");
}

function validatePng(buffer) {
  const bytes = new Uint8Array(buffer);
  const view = new DataView(buffer);
  const signature = [137, 80, 78, 71, 13, 10, 26, 10];
  const invalid = "Choose a complete 8-bit grayscale or RGB PNG.";
  if (bytes.length < 45 || !signature.every((byte, i) => bytes[i] === byte)) throw new Error(invalid);
  if (view.getUint32(8) !== 13 || view.getUint32(12) !== 0x49484452) throw new Error(invalid);
  const width = view.getUint32(16);
  const height = view.getUint32(20);
  if (!width || !height || width * height > 4_000_000) throw new Error("Choose an image with at most four megapixels.");
  if (bytes[24] !== 8 || ![0, 2].includes(bytes[25])) throw new Error("Choose an opaque 8-bit grayscale or RGB PNG.");
  let pixels = false;
  for (let i = 33; i + 12 <= bytes.length;) {
    const length = view.getUint32(i);
    const type = view.getUint32(i + 4);
    if (length > bytes.length - i - 12) throw new Error(invalid);
    if (type === 0x74524e53 || type === 0x6163544c) throw new Error("Choose a single opaque PNG without transparency or animation.");
    if (type === 0x49444154) pixels = true;
    if (type === 0x49454e44 && pixels && length === 0 && i + 12 === bytes.length) return {width, height};
    i += 12 + length;
  }
  throw new Error(invalid);
}

async function readImage(image) {
  let blob = image.file;
  if (!blob) {
    const source = await fetch("assets/" + image.id + ".png");
    if (!source.ok) throw new Error("The example could not be loaded. Try again or choose a file.");
    blob = await source.blob();
  }
  if (!blob.size || blob.size > maxBytes) throw new Error("Choose a PNG file up to 2 MiB.");
  const buffer = await blob.arrayBuffer();
  const size = validatePng(buffer);
  const digest = await crypto.subtle.digest("SHA-256", buffer);
  const sha = Array.from(new Uint8Array(digest), b => b.toString(16).padStart(2, "0")).join("");
  if (image.key && sha !== sampleHashes[image.key]) {
    throw new Error("The example differs from its recorded checksum. Reload the page and try again.");
  }
  return {buffer, size, sha};
}

function failure(code) {
  if (code === 428) return "To classify your own image, agree to SIG.AI keeping it.";
  if (code === 429) return "The service has received too many requests. Please try again shortly.";
  if (code === 413) return "The image exceeds the upload limit. Choose a PNG up to 2 MiB.";
  if ([400, 415, 422].includes(code)) return "The classifier could not read this image. Choose an opaque grayscale or RGB PNG with visible detail.";
  return "The classifier is unavailable. Please try again later.";
}

function checked(data, sha) {
  const bad = "The service returned an incomplete prediction. Please try again.";
  if (data?.model !== "SIG.AI IFCB Classifier" || typeof data.version !== "string" || !data.version.trim() ||
      data.image_sha256 !== sha || !Array.isArray(data.candidates) || data.candidates.length !== 5) throw new Error(bad);
  const rows = data.candidates.map(({label, score}) => {
    if (typeof label !== "string" || !label.trim() || !Number.isFinite(score) || score < 0 || score > 1) throw new Error(bad);
    return {label, score};
  });
  if (new Set(rows.map(row => row.label)).size !== 5 || rows.some((row, i) => i && row.score > rows[i - 1].score)) {
    throw new Error(bad);
  }
  const merged = {};
  for (const [label, names] of Object.entries(data.merged_labels || {})) {
    if (Array.isArray(names) && names.every(name => typeof name === "string")) merged[label] = names;
  }
  // One answer: the most specific class or WoRMS group whose summed probability reaches the threshold.
  const a = data.answer;
  if (!a || typeof a.label !== "string" || !a.label.trim() || !["class", "group"].includes(a.level) ||
      !Number.isFinite(a.score) || !Number.isFinite(a.threshold) || a.score < a.threshold || a.score > 1 ||
      ![1, 8].includes(data.views)) throw new Error(bad);
  const answer = {label: a.label, rank: typeof a.rank === "string" ? a.rank : "", level: a.level, score: a.score,
    threshold: a.threshold};
  // From version 7 the server cuts off the scale-bar strip some IFCB exports draw under an image, as in training.
  // From version 9 it also trims white padding and paints out a scale bar drawn inside the image.
  const stripCut = data.scale_bar_strip_removed === true;
  const barPainted = data.scale_bar_painted_out === true;
  const paddingTrimmed = data.white_padding_trimmed === true;
  return {rows, merged, answer, views: data.views, version: data.version, retained: data.retained === true, stripCut,
    barPainted, paddingTrimmed};
}

function show(result, image, sha, size) {
  const items = result.rows.map(({label, score}) => {
    const row = document.createElement("li");
    const name = document.createElement("span");
    const value = document.createElement("span");
    const others = (result.merged[label] || []).filter(other => other !== label);
    name.textContent = others.length ? label + " (includes " + others.join(", ") + ")" : label;
    value.textContent = score.toFixed(4);
    row.append(name, value);
    return row;
  });
  get("ifcb-scores").replaceChildren(...items);
  const a = result.answer;
  const rank = a.rank && !["root", "group"].includes(a.rank) ? " (" + a.rank.toLowerCase() + ")" : "";
  const level = a.level === "group"
    ? " No single class reaches " + Math.round(a.threshold * 100) + "%, so this is the most specific group that does."
    : "";
  get("ifcb-answer").textContent = "Answer: " + a.label + rank + ", " + a.score.toFixed(3) + "." + level;
  const kept = !image.file ? "Built-in examples are not kept."
    : result.retained ? "SIG.AI kept a copy of this image. To have it deleted, email ocean@sig.ai with this fingerprint."
      : "This image was not kept.";
  get("ifcb-meta").textContent = "Model version " + result.version + " · Scores averaged over " + result.views +
    (result.views === 1 ? " view" : " flips and turns") +
    (result.stripCut ? " · A scale-bar strip along the bottom edge was cut off before classifying" : "") +
    (result.paddingTrimmed ? " · White padding around the image was trimmed before classifying" : "") +
    (result.barPainted ? " · A scale bar drawn inside the image was painted out before classifying" : "") +
    " · Image fingerprint (SHA-256) " + sha + " · " + kept;
  const record = {
    model: "SIG.AI IFCB Classifier", version: result.version, status: "provisional_model_suggestions",
    image: image.file ? image.title : image.id, input_sha256: sha, size_px: [size.width, size.height],
    ...(image.file ? {kept_by_sigai: result.retained} : {roi_id: image.roi || image.id,
      source: image.source || "https://ifcb-data.oceanobservatories.org/data/" + image.id + ".png"}),
    answer: result.answer, views: result.views, scale_bar_strip_removed: result.stripCut,
    white_padding_trimmed: result.paddingTrimmed, scale_bar_painted_out: result.barPainted, candidates: result.rows,
    ...(Object.keys(result.merged).length ? {merged_labels: result.merged} : {})
  };
  downloadUrl = URL.createObjectURL(new Blob([JSON.stringify(record, null, 2) + "\n"], {type: "application/json"}));
  get("ifcb-download").href = downloadUrl;
  get("ifcb-results").hidden = false;
  say("One answer and five provisional suggestions.");
}

form.querySelectorAll('input[name="ifcb-sample"]').forEach(input => input.addEventListener("change", () => {
  upload.value = "";
  consent.checked = false;
  clearResult();
  say(prompt(ready()));
}));
upload.addEventListener("change", () => {
  if (upload.files[0]) form.querySelectorAll('input[name="ifcb-sample"]').forEach(input => { input.checked = false; });
  consent.checked = false;
  clearResult();
  say(prompt(ready()));
});
consent.addEventListener("change", () => say(prompt(ready())));

form.addEventListener("submit", async event => {
  event.preventDefault();
  const image = selection();
  if (busy || !image || (image.file && !consent.checked)) return;
  busy = true;
  clearResult();
  ready();
  get("ifcb-inputs").disabled = true;
  run.textContent = "Classifying…";
  say("Waiting for the classifier…");
  try {
    const {buffer, size, sha} = await readImage(image);
    const headers = {"Content-Type": "image/png", Accept: "application/json"};
    if (image.file) headers["X-Upload-Consent"] = CONSENT;
    const response = await fetch("/api/plankton/ifcb", {
      method: "POST", headers, body: buffer, cache: "no-store", credentials: "omit", redirect: "error",
      signal: AbortSignal.timeout(60_000)
    });
    if (!response.ok) throw new Error(failure(response.status));
    if (!response.headers.get("Content-Type")?.includes("application/json")) throw new Error(failure(503));
    show(checked(await response.json(), sha), image, sha, size);
  } catch (error) {
    const network = error instanceof TypeError || error instanceof SyntaxError || error?.name === "TimeoutError";
    say(network ? failure(503) : error.message, true);
  } finally {
    busy = false;
    get("ifcb-inputs").disabled = false;
    run.textContent = "Classify image";
    ready();
  }
});

say(prompt(ready()));
