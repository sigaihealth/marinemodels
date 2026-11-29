// Withdrawal of contributions made before November 29, 2026. Those keep their terms: each expires 28 days after it
// was sent, and its private receipt can remove it sooner. Images classified since then are kept until the person asks
// SIG.AI to delete them (data-and-privacy.html#delete), so this page no longer offers a separate contribution step.
const element = id => document.getElementById(id);
const receiptFile = element("withdraw-receipt");
const withdrawStatus = element("withdraw-status");
let busy = false;

function refresh() {
  receiptFile.disabled = busy;
  element("withdraw-button").disabled = busy || !receiptFile.files.length;
}

function hex(bytes) {
  return Array.from(bytes, byte => byte.toString(16).padStart(2, "0")).join("");
}

async function receiptId(token) {
  const digest = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(token));
  return hex(new Uint8Array(digest));
}

async function readReceipt(file) {
  if (file.size > 4096) throw new Error();
  const {receipt, deletion_token} = JSON.parse(await file.text());
  if (typeof receipt !== "string" || typeof deletion_token !== "string" ||
      !/^[0-9a-f]{64}$/.test(deletion_token) || receipt !== await receiptId(deletion_token)) throw new Error();
  return {receipt, deletion_token};
}

receiptFile.addEventListener("change", () => {
  withdrawStatus.textContent = "";
  refresh();
});

element("withdraw-form").addEventListener("submit", async event => {
  event.preventDefault();
  const file = receiptFile.files[0];
  if (busy || !file) return;
  busy = true;
  refresh();
  withdrawStatus.textContent = "Checking the receipt…";
  let credentials;
  try {
    credentials = await readReceipt(file);
    withdrawStatus.textContent = "Withdrawing your contribution…";
    const response = await fetch("/api/plankton/withdraw", {
      method: "POST", body: JSON.stringify(credentials),
      headers: {Accept: "application/json", "Content-Type": "application/json"},
      credentials: "omit", cache: "no-store", redirect: "error", referrerPolicy: "no-referrer",
      signal: AbortSignal.timeout(60_000)
    });
    if (response.status === 403) {
      withdrawStatus.textContent = "The service did not accept this receipt. Choose the original withdrawal receipt and try again.";
      return;
    }
    if (response.status !== 200 || (await response.json()).status !== "removed") throw new Error();
    receiptFile.value = "";
    withdrawStatus.textContent = "Withdrawal confirmed. The service has no stored contribution for this receipt.";
  } catch {
    withdrawStatus.textContent = credentials
      ? "We could not confirm withdrawal. Keep the receipt and try again."
      : "Choose the original JSON withdrawal receipt downloaded from this page.";
  } finally {
    busy = false;
    refresh();
  }
});

refresh();
