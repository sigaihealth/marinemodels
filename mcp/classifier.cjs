const {createHash} = require("node:crypto");
const {z} = require("zod");
const {samples, sampleHashes} = require("../site/assets/plankton-examples.mjs");

const origin = "https://ocean.sig.ai";
const maxBytes = 2 * 1024 * 1024;
const pngHeader = Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]);
// SIG.AI keeps an image a person sends (terms of November 29, 2026); the service needs their agreement first.
const consentVersion = "keep-train-evaluate-v2";
const consentNeeded = "SIG.AI keeps an image sent for classification, with no expiry, and may use it to train and evaluate its " +
  "classifiers (https://ocean.sig.ai/data-and-privacy.html#uploads). Ask the person who supplied it whether they agree, " +
  "then set agree_to_storage to true. Public samples need no agreement.";
const ownImage = {
  png_base64: z.string().min(1).max(4 * Math.ceil(maxBytes / 3)).optional()
    .describe("Alternative to sample: one opaque grayscale or RGB PNG, at most 2 MiB, as plain padded base64."),
  agree_to_storage: z.boolean().optional()
    .describe("Required as true with png_base64. Confirms that the person who supplied the image agrees that SIG.AI keeps it, " +
      "with no expiry, and may use it to train and evaluate its classifiers (https://ocean.sig.ai/data-and-privacy.html#uploads). " +
      "Ask them first. Not needed for a sample, which is never kept.")
};
const inputSchema = {
  sample: z.enum(Object.keys(samples)).optional().describe("Built-in crop: early and late are Pioneer IFCB, whoi is WHOI IFCB, pelgas is a ZooScan."),
  ...ownImage
};
// The SIG.AI IFCB Classifier was trained on IFCB images only, so its samples leave out the ZooScan example.
const ifcbSamples = ["whoi", "early", "late"];
const ifcbInputSchema = {
  sample: z.enum(ifcbSamples).optional()
    .describe("Built-in IFCB image: whoi is a WHOI reference labeled Coscinodiscus; early and late are Pioneer IFCB regions."),
  ...ownImage
};
const candidate = z.object({label: z.string().min(1), score: z.number().min(0).max(1)});
const prediction = z.object({
  model: z.literal("SIG.AI Plankton Classifier"),
  version: z.string().min(1),
  score_type: z.literal("softmax"),
  candidates: z.array(candidate).length(3),
  image_sha256: z.string(),
  retained: z.boolean().optional()
});
const ifcbPrediction = z.object({
  model: z.literal("SIG.AI IFCB Classifier"),
  version: z.string().min(1),
  score_type: z.literal("softmax"),
  candidates: z.array(candidate).length(5),
  merged_labels: z.record(z.string(), z.array(z.string())).optional(),
  views: z.union([z.literal(1), z.literal(8)]),
  scale_bar_strip_removed: z.boolean().optional(),
  white_padding_trimmed: z.boolean().optional(),
  scale_bar_painted_out: z.boolean().optional(),
  answer: z.object({
    label: z.string().min(1), rank: z.string(), level: z.enum(["class", "group"]),
    score: z.number().min(0).max(1), threshold: z.number().min(0.5).max(1)
  }),
  image_sha256: z.string(),
  retained: z.boolean().optional()
});

// One public sample or one caller PNG sent with the person's agreement, checked and posted to a hosted classifier.
async function send({sample, png_base64, agree_to_storage}, fetcher, path, schema) {
  if (!!sample === !!png_base64) throw new Error("Choose exactly one input: sample or png_base64.");
  if (png_base64 && agree_to_storage !== true) throw new Error(consentNeeded);
  const example = sample ? samples[sample] : null;
  let bytes;
  if (example) {
    const response = await fetcher(origin + "/assets/" + example.id + ".png",
      {redirect: "error", signal: AbortSignal.timeout(8000)});
    if (!response.ok) throw new Error("The published example is temporarily unavailable.");
    bytes = Buffer.from(await response.arrayBuffer());
  } else {
    bytes = Buffer.from(png_base64, "base64");
    if (bytes.length > maxBytes || bytes.toString("base64") !== png_base64 || !bytes.subarray(0, 8).equals(pngHeader)) {
      throw new Error("Supply a PNG of at most 2 MiB, encoded as plain padded base64.");
    }
  }
  const digest = createHash("sha256").update(bytes).digest("hex");
  if (example && digest !== sampleHashes[sample]) throw new Error("The published example failed its checksum.");
  const headers = {"Content-Type": "image/png", Accept: "application/json"};
  if (!example) headers["X-Upload-Consent"] = consentVersion;
  const response = await fetcher(origin + path, {
    method: "POST", headers,
    body: bytes, redirect: "error", signal: AbortSignal.timeout(48000), cache: "no-store"
  });
  if (response.status === 428) throw new Error(consentNeeded);
  if (response.status === 429) throw new Error("The classifier is busy or rate-limited. Retry after a minute.");
  if ([400, 413, 415, 422].includes(response.status)) throw new Error("The classifier could not use this crop. Supply an opaque grayscale or RGB PNG with visible detail.");
  if (!response.ok) throw new Error("The hosted classifier is temporarily unavailable.");
  const checked = schema.safeParse(await response.json());
  if (!checked.success || checked.data.image_sha256 !== digest) throw new Error("The classifier returned an unverified prediction.");
  const {retained, ...data} = checked.data;
  return {
    data,
    kept: example ? {} : {kept_by_sigai: retained === true,
      deletion: "To have this image deleted, the person who supplied it can email ocean@sig.ai with its image_sha256."},
    input: example ? {sample, roi: example.roi || example.id, instrument: sample === "pelgas" ? "ZooScan" : "IFCB",
      source: example.source || "https://ifcb-data.oceanobservatories.org/data/" + example.id + ".png"} : {kind: "caller-supplied PNG"}
  };
}

async function classify(args, fetcher) {
  const {data, kept, input} = await send(args, fetcher, "/api/plankton/predict", prediction);
  return {
    ...data, status: "unreviewed_model_prediction", mode: "shared_101_class", ...kept, input,
    interpretation: "Ranked suggestions. Instrument and collection affect transfer. Expert review is needed for a biological identification.",
    source: origin + "/sigai-plankton.html", privacy: origin + "/data-and-privacy.html#uploads"
  };
}

async function classifyIfcb(args, fetcher) {
  if (args.sample && !ifcbSamples.includes(args.sample)) throw new Error("Choose an IFCB sample: " + ifcbSamples.join(", ") + ".");
  const {data, kept, input} = await send(args, fetcher, "/api/plankton/ifcb", ifcbPrediction);
  if (new Set(data.candidates.map(c => c.label)).size !== 5 ||
      data.candidates.some((c, i) => i && c.score > data.candidates[i - 1].score) ||
      data.answer.score < data.answer.threshold) {
    throw new Error("The classifier returned an unverified prediction.");
  }
  return {
    ...data, status: "unreviewed_model_prediction", mode: "ifcb_163_class", ...kept, input,
    interpretation: "Five ranked suggestions and one answer from a classifier trained on 108 IFCB collections; scores are " +
      "averaged over the image's 8 flips and quarter turns, after any scale-bar strip along the image's bottom edge is cut " +
      "off (scale_bar_strip_removed), white padding around the image is trimmed (white_padding_trimmed) and a scale bar " +
      "drawn inside the image is painted out (scale_bar_painted_out). answer names the most specific class or group of the WoRMS " +
      "class tree whose summed probability reaches its threshold (0.7), so an uncertain cell is named at a broader level. " +
      "On new samples from the training collections the top-class accuracy was ⟦TEST_ACC⟧ and the answer " +
      "was wrong ⟦TEST_WRONG⟧% of the time; on 8 collections the same recipe never saw, the top class matched 83.8% and the " +
      "answer was wrong 6.7%. Expert review is needed for a biological identification.",
    source: origin + "/ifcb-classifier.html", privacy: origin + "/data-and-privacy.html#uploads"
  };
}

module.exports = {classify, classifyIfcb, inputSchema, ifcbInputSchema};
