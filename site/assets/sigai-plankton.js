// Withdrawal of contributions made before November 29, 2026 (they keep their 28-day expiry).
import "./plankton-contribution.js";

import {samples, sampleHashes} from "./plankton-examples.mjs";

// SIG.AI keeps an image a person sends (terms of November 29, 2026), so their own image needs their agreement.
const CONSENT = "keep-train-evaluate-v2";
const maxBytes = 2 * 1024 * 1024;
const get = id => document.getElementById(id);
const upload = get("crop");
const submit = get("run");
const sourceOptIn = get("source-opt-in");
const sourcePicker = get("source-id");
const sourceNames = new Map(Array.from(sourcePicker.options).filter(o => o.value).map(o => [o.value, o.text]));
const status = get("status");
const consent = get("upload-consent");
let downloadUrl;
let currentRequest;

function selection() {
  const file = upload.files[0];
  if (file) return {title: file.name, file};
  const sample = document.querySelector('input[name="sample"]:checked');
  return sample ? samples[sample.value] : null;
}

function message(text, error = false) {
  status.textContent = text;
  status.classList.toggle("error", error);
}

function progress(text) {
  status.textContent = "";
  get("run-progress").textContent = text;
}

function reveal(element) {
  element.focus({preventScroll: true});
  element.scrollIntoView({block: "start", inline: "nearest"});
}

function clearResult() {
  get("results").hidden = true;
  if (downloadUrl) URL.revokeObjectURL(downloadUrl);
  downloadUrl = undefined;
  get("download").removeAttribute("href");
}

function selectedSource(image) {
  if (!sourceOptIn.checked || sourceOptIn.disabled) return null;
  if (image?.collection) return image.collection;
  if (image?.file && sourceNames.has(sourcePicker.value)) return sourcePicker.value;
  return null;
}

function resetSource() {
  sourceOptIn.checked = false;
  sourcePicker.value = "";
}

function runBlocked(image) {
  return !image || (sourceOptIn.checked && !selectedSource(image)) || (Boolean(image.file) && !consent.checked);
}

function changed() {
  const image = selection();
  clearResult();
  get("upload-consent-box").hidden = !image?.file;
  get("selected").textContent = image ? "Selected image · " + image.title : "Choose an image.";
  message(image ? "Ready to classify." : "Select an example or choose a PNG.");
  const eligible = Boolean(image?.file || image?.collection);
  if (!eligible) resetSource();
  sourceOptIn.disabled = !eligible;
  get("source-help").textContent = image?.collection
    ? "Recorded collection · " + sourceNames.get(image.collection) + ". Select the comparison to see the ranking for this collection."
    : image?.file
      ? "Select this if the image came from a fitted collection and you know which one."
      : "The Pioneer samples have no fitted source-specific ranking.";
  get("source-picker").hidden = !(image?.file && sourceOptIn.checked);
  const reference = get("ifcb-context");
  reference.disabled = image === samples.pelgas;
  if (reference.disabled) reference.checked = false;
  const needsSource = sourceOptIn.checked && !selectedSource(image);
  submit.disabled = runBlocked(image);
  if (needsSource) message("Choose the recorded source collection, or clear the source comparison.");
  else if (image?.file && !consent.checked) message("To classify your own crop, agree to SIG.AI keeping it.");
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

async function readImage(image, signal) {
  let blob = image.file;
  if (!blob) {
    const source = await fetch("assets/" + image.id + ".png", {signal});
    if (!source.ok) throw new Error("The sample image could not be loaded. Try again or choose a file.");
    blob = await source.blob();
  }
  if (!blob.size || blob.size > maxBytes) throw new Error("Choose a PNG file up to 2 MiB.");
  const buffer = await blob.arrayBuffer();
  const size = validatePng(buffer);
  const digest = await crypto.subtle.digest("SHA-256", buffer);
  const sha = Array.from(new Uint8Array(digest), b => b.toString(16).padStart(2, "0")).join("");
  return {buffer, size, sha};
}

function responseError(statusCode) {
  if (statusCode === 428) return "To classify your own crop, agree to SIG.AI keeping it.";
  if (statusCode === 429) return "The service has received too many requests. Please try again shortly.";
  if (statusCode === 413) return "The image exceeds the upload limit. Choose a PNG up to 2 MiB.";
  if ([400, 415, 422].includes(statusCode)) return "The classifier could not read this crop. Choose an opaque grayscale or RGB PNG.";
  return "The classification service is unavailable. Please try again later.";
}

function referenceResult(data) {
  if (!data || !["reference_suggestion", "expert_review"].includes(data.status) ||
      typeof data.scope !== "string" || !data.scope || typeof data.reason !== "string" || !data.reason ||
      !Number.isFinite(data.reference_score) || data.reference_score < 0 || data.reference_score > 1 ||
      (data.status === "reference_suggestion" && (typeof data.suggestion !== "string" || !data.suggestion.trim())) ||
      (data.status === "expert_review" && data.suggestion !== null)) return null;
  return {scope: data.scope, status: data.status, suggestion: data.suggestion,
          reference_score: data.reference_score, reason: data.reason};
}

function sourceComparison(data, expectedSource, original) {
  if (!data || data.mode !== "source-opt-in" || data.source !== expectedSource ||
      !["unchanged", "reordered"].includes(data.status) || !Array.isArray(data.ranked_labels) ||
      data.ranked_labels.length !== 3 || data.ranked_labels.some(s => typeof s !== "string" || !s.trim()) ||
      new Set(data.ranked_labels).size !== 3) return null;
  const [pick, ...rest] = data.ranked_labels;
  const native = original.map(row => row.label);
  const changed = pick !== native[0];
  if (changed !== (data.status === "reordered")) return null;
  const remainder = native.filter(label => label !== pick).slice(0, 2);
  if (!rest.every((label, i) => label === remainder[i])) return null;
  return {mode: data.mode, source: expectedSource, status: data.status, ranked_labels: [pick, ...rest]};
}

function publicResult(data, image, sha, size, useReference, source) {
  const badResponse = "The service returned an incomplete prediction. Please try again.";
  if (data?.model !== "SIG.AI Plankton Classifier" ||
      typeof data.version !== "string" || !data.version.trim() ||
      !Array.isArray(data.candidates) || data.candidates.length !== 3) throw new Error(badResponse);
  const candidates = data.candidates.map(({label, score}) => {
    if (typeof label !== "string" || !label.trim() || !Number.isFinite(score) || score < 0 || score > 1) {
      throw new Error(badResponse);
    }
    return {label, score};
  });
  if (new Set(candidates.map(row => row.label)).size !== 3 ||
      candidates.some((row, i) => i && row.score > candidates[i - 1].score)) throw new Error(badResponse);
  return {
    model: data.model, version: data.version, status: "provisional_model_suggestions",
    image: image.file ? image.title : image.id, input_sha256: sha, size_px: [size.width, size.height],
    ...(image.file ? {kept_by_sigai: data.retained === true} : {roi_id: image.roi || image.id,
                           source: image.source || "https://ifcb-data.oceanobservatories.org/data/" + image.id + ".png"}),
    ...(image.annotation ? {expert_annotation: image.annotation, image_provenance: new URL(image.provenance, document.baseURI).href} : {}),
    candidates, ...(useReference ? {reference: referenceResult(data.reference)} : {}),
    ...(source ? {
      source_candidate_request: {source, source_basis: image.file ? "user_selected_collection" : "verified_example_collection"},
      source_candidate: sourceComparison(data.source_candidate, source, candidates)
    } : {})
  };
}

// Display names describe the image categories. Downloads keep the classifier's original labels.
const displayNames = new Map(Object.entries({
  OtherLikeFish: "Fish-like object",
  OtherLikeFishEgg: "Fish egg lookalike",
  OtherLikeLarvaFish: "Fish larva lookalike",
  OtherUnclassified: "Unclassified object",
  OtherThalZozooid: "Zooid (legacy category)",
  OtherBubbleWave: "Bubble or wave",
  OtherDummy: "Legacy category (dummy)",
  OtherMarinesnow: "Marine snow",
  OtherTennacles: "Tentacles",
  OtherCoscinodiscus: "Coscinodiscus (diatom)",
  TunicataThaliacea: "Thaliacean tunicate",
  Chaetognatha: "Arrow worm (Chaetognatha)",
  Copepoda: "Copepod",
  NaupliusCopepoda: "Copepod nauplius",
  NaupliusCirripedia: "Barnacle nauplius"
}));

function displayLabel(label) {
  if (displayNames.has(label)) return displayNames.get(label);
  const words = label.replace(/([a-z])([A-Z])/g, "$1 $2").replace(/_/g, " ");
  return words.startsWith("Other Like ") ? words.slice("Other Like ".length) + " lookalike" : words;
}

function show(result) {
  const nodes = result.candidates.map((item, i) => {
    const row = document.createElement("li");
    const label = document.createElement("span");
    const score = document.createElement("span");
    label.textContent = (i + 1) + ". " + displayLabel(item.label);
    score.textContent = item.score.toFixed(4);
    row.append(label, score);
    return row;
  });
  get("scores").replaceChildren(...nodes);
  const includeReference = Object.hasOwn(result, "reference");
  get("reference").hidden = !includeReference;
  if (includeReference) {
    const ref = result.reference;
    get("reference-choice").textContent = !ref ? "Reference comparison unavailable for this run." :
      ref.status === "reference_suggestion" ? "Reference suggestion · " + displayLabel(ref.suggestion) : "Expert review recommended.";
    get("reference-explanation").textContent = ref?.reason || "";
    get("reference-score").textContent = ref ?
      "Reference score · " + ref.reference_score.toFixed(4) + ". This score comes from a separate model." : "";
  }
  const requestedScope = result.source_candidate_request;
  get("original-title").hidden = !requestedScope;
  get("source-result").hidden = !requestedScope;
  if (requestedScope) {
    const comparison = result.source_candidate;
    const scope = sourceNames.get(requestedScope.source);
    get("source-result-note").textContent = !comparison
      ? scope + " · Comparison unavailable for this run. The original suggestions are shown above."
      : scope + (comparison.status === "reordered" ? " · The first suggestion changed." : " · The first suggestion stayed the same.");
    const entries = (comparison?.ranked_labels || []).map(label => {
      const li = document.createElement("li");
      li.textContent = displayLabel(label);
      return li;
    });
    get("source-ranks").replaceChildren(...entries);
    get("source-result-score").textContent = comparison
      ? "The comparison returns an ordering. The scores above belong to the original 101-category model." : "";
  }
  const kept = !Object.hasOwn(result, "kept_by_sigai") ? ""
    : result.kept_by_sigai ? " · SIG.AI kept a copy of this image. To have it deleted, email ocean@sig.ai with its fingerprint (SHA-256) " + result.input_sha256 + "."
      : " · This image was not kept.";
  get("version").textContent = "Model version · " + result.version + kept;
  downloadUrl = URL.createObjectURL(new Blob([JSON.stringify(result, null, 2) + "\n"], {type: "application/json"}));
  get("download").href = downloadUrl;
  get("results").hidden = false;
  message("Three provisional suggestions.");
  reveal(get("suggestions"));
}

document.querySelectorAll('input[name="sample"]').forEach(input => input.addEventListener("change", () => {
  upload.value = "";
  consent.checked = false;
  resetSource();
  changed();
}));
consent.addEventListener("change", changed);
upload.addEventListener("change", () => {
  consent.checked = false;
  resetSource();
  if (upload.files[0]) {
    document.querySelectorAll('input[name="sample"]').forEach(input => { input.checked = false; });
  }
  changed();
});
get("ifcb-context").addEventListener("change", changed);
sourceOptIn.addEventListener("change", () => {
  if (!sourceOptIn.checked) sourcePicker.value = "";
  changed();
});
sourcePicker.addEventListener("change", changed);
get("cancel").addEventListener("click", () => currentRequest?.abort());
get("classify").addEventListener("submit", async event => {
  event.preventDefault();
  const image = selection();
  if (currentRequest || !image || (image.file && !consent.checked)) return;
  const source = selectedSource(image);
  if (sourceOptIn.checked && !source) {
    changed();
    return;
  }
  const controller = new AbortController();
  currentRequest = controller;
  let timedOut = false;
  const timeout = setTimeout(() => { timedOut = true; controller.abort(); }, 60_000);
  clearResult();
  get("inputs").disabled = submit.disabled = true;
  get("cancel").hidden = false;
  submit.textContent = "Classifying…";
  progress("Checking the selected image…");
  try {
    const {buffer, size, sha} = await readImage(image, controller.signal);
    progress("Waiting for the classifier…");
    const useReference = get("ifcb-context").checked;
    const selectedKey = Object.keys(samples).find(key => samples[key] === image);
    if (selectedKey && sha !== sampleHashes[selectedKey]) {
      throw new Error("The example image differs from its recorded checksum. Reload the page and try again.");
    }
    const knownKey = Object.keys(sampleHashes).find(key => sampleHashes[key] === sha);
    if (source && knownKey && samples[knownKey].collection !== source) {
      const collection = samples[knownKey].collection;
      throw new Error(collection ? "This image belongs to " + sourceNames.get(collection) + ". Choose that collection or clear the comparison."
        : "This image matches a Pioneer sample. Clear the source comparison to classify it.");
    }
    const params = new URLSearchParams();
    if (useReference) params.set("context", "ifcb");
    if (source) params.set("source_candidate", source);
    const url = "/api/plankton/predict" + (params.size ? "?" + params.toString() : "");
    const headers = {"Content-Type": "image/png", "Accept": "application/json"};
    if (image.file) headers["X-Upload-Consent"] = CONSENT;
    const response = await fetch(url, {
      method: "POST", headers,
      body: buffer, signal: controller.signal, cache: "no-store", credentials: "omit", redirect: "error"
    });
    if (!response.ok) {
      if (response.status === 422 && response.headers.get("Content-Type")?.includes("application/json")) {
        const detail = await response.json().catch(() => null);
        if (detail?.error === "empty_crop") throw new Error("This crop contains a single color. Choose an image with visible specimen detail.");
      }
      throw new Error(responseError(response.status));
    }
    if (!response.headers.get("Content-Type")?.includes("application/json")) throw new Error(responseError(503));
    const data = await response.json();
    show(publicResult(data, image, sha, size, useReference, source));
  } catch (error) {
    if (controller.signal.aborted) {
      message(timedOut ? "The classifier timed out. Please try again." : "Run canceled.", timedOut);
    } else {
      message(error instanceof TypeError || error instanceof SyntaxError ? responseError(503) : error.message, true);
    }
    if (timedOut || !controller.signal.aborted) reveal(status);
  } finally {
    clearTimeout(timeout);
    currentRequest = undefined;
    get("inputs").disabled = false;
    submit.disabled = runBlocked(selection());
    get("cancel").hidden = true;
    submit.textContent = "Classify crop";
    get("run-progress").textContent = "";
    if (controller.signal.aborted && !timedOut) submit.focus();
  }
});
changed();
