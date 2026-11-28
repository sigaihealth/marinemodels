"""Re-check the access link of every entry in the source atlas and record the result in place.

Afterwards run python3 scripts/sync_ocean_sources.py, so the page, its JSON-LD and the data agree.

The status describes what one automated request saw. A server that throttles or blocks the checker is
recorded as "rate limited" or "blocked", not as broken, and a refused request is only called an API
endpoint when the address looks like one. A 404 or 410 is always "broken", even at an API address, so a
retired record or endpoint is not shown as healthy. A hand-chosen probe address in check.url (for example
a Zarr store's .zmetadata, or an API base address's real endpoint) is used instead of the access link and
kept with its note.
"""
import argparse
import concurrent.futures as cf
from email.utils import parsedate_to_datetime
import json
import re
import threading
import time
import urllib.error
import urllib.request
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

SOURCES = Path(__file__).resolve().parents[1] / "site/assets/ocean-sources.json"
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; ocean-sources-linkcheck/1.1)"}
HOSTS = defaultdict(threading.Lock)  # one request at a time per host
LAST = {}  # host -> time of the previous request to it
# Hugging Face's page quota is about 85 requests per 5 minutes per client, so space its requests out.
SPACING = {"huggingface.co": 3.5}
DEFAULT_SPACING = 0.5
MAX_WAIT = 300  # seconds; a longer Retry-After is recorded as rate limited instead of waited out
API_PATH = re.compile(r"/api(/|$)|/mcp(/|$)|/m2m(/|$)|datagetter|/query$|/(wms|wfs|wcs|sos)(/|$)|/graphql", re.I)
CHALLENGE = re.compile(r"captcha|cf-chl|challenge-platform|just a moment|attention required|_incapsula_resource|incapsula incident", re.I)


def wait_turn(host):
    delay = LAST.get(host, 0) + SPACING.get(host, DEFAULT_SPACING) - time.monotonic()
    if delay > 0:
        time.sleep(delay)
    LAST[host] = time.monotonic()


def retry_after(headers):
    value = (headers.get("Retry-After") or "").strip()
    if value.isdigit():
        return int(value)
    if value:
        try:
            return max(0, (parsedate_to_datetime(value) - datetime.now(timezone.utc)).total_seconds())
        except (TypeError, ValueError):
            pass
    # Hugging Face sends the IETF RateLimit header ('"pages";r=0;t=66') rather than Retry-After.
    reset = re.search(r"\bt=(\d+)", headers.get("RateLimit") or "")
    return int(reset[1]) if reset else None


def bot_wall(error, body):
    # Name the protection only from evidence in the response; an ordinary 401 or 403 stays a login result.
    headers = error.headers
    server = (headers.get("Server") or "").lower()
    if headers.get("cf-mitigated") == "challenge" or ("cloudflare" in server and CHALLENGE.search(body)):
        return "Cloudflare"
    if headers.get("x-amzn-waf-action"):
        return "AWS WAF"
    if "akamaighost" in server or headers.get("akamai-grn") or "edgesuite" in body:
        return "Akamai"
    if headers.get("x-azure-ref") and re.search(r"waf|challenge|blocked", body, re.I):
        return "Azure WAF"
    if CHALLENGE.search(body):
        return "a bot challenge"
    return None


def classify(url, error, throttled=False):
    # throttled: the server asked the checker to slow down (429, or 503 with Retry-After) on every attempt.
    code = error.code
    try:
        body = error.read(8192).decode("utf-8", "ignore")
    except Exception:
        body = ""
    api_like = bool(API_PATH.search(urlsplit(url).path)) or re.search(r"json|xml", error.headers.get("Content-Type") or "", re.I)
    if code in (401, 403, 429, 503):
        wall = bot_wall(error, body)
        if wall:
            return {"status": "blocked", "code": code, "note": f"HTTP {code} came from bot protection ({wall}), not from the source"}
    if code in (401, 403):
        return {"status": "needs login", "code": code}
    if code == 429 or throttled:
        # Not a verdict on the source: recorded() keeps the previous result instead.
        return {"status": "rate limited", "code": code}
    if code in (404, 410):
        return {"status": "broken", "code": code}
    if code >= 500:
        return {"status": "error", "code": code}
    return {"status": "api" if api_like else "refused", "code": code}


def request(url, method, host):
    headers = dict(HEADERS, **({"Range": "bytes=0-1023"} if method == "GET" else {}))
    for attempt in range(3):
        wait_turn(host)
        try:
            with urllib.request.urlopen(urllib.request.Request(url, method=method, headers=headers), timeout=25) as response:
                return {"status": "ok", "code": response.status}
        except urllib.error.HTTPError as error:
            with error:  # close the response body, which classify() may read
                wait = retry_after(error.headers) if error.code in (429, 503) else None
                throttled = error.code == 429 or wait is not None
                if not (throttled and attempt < 2 and (wait is None or wait <= MAX_WAIT)):
                    return classify(url, error, throttled)
            time.sleep(wait if wait is not None else 15 * (attempt + 1))
        except Exception:
            return {"status": "unreachable"}


def probe(url):
    if not str(url).startswith(("http://", "https://")):
        return {"status": "no link"}
    host = urlsplit(url).hostname
    with HOSTS[host]:
        result = request(url, "HEAD", host)
        if result["status"] not in ("ok", "rate limited"):
            # Many servers mishandle HEAD (400, 403, 404, 405, 406, 5xx or no answer), so ask again with a small GET.
            result = request(url, "GET", host)
        return result


def recorded(previous, result, date):
    if result["status"] == "rate limited" and previous.get("status") not in (None, "rate limited"):
        # Keep the last real answer instead of overwriting it with a throttling response.
        return previous | {"rate_limited_on": date}
    record = result | {"date": date}
    if previous.get("url"):
        record["url"] = previous["url"]
        if previous.get("note") and "note" not in record:
            record["note"] = previous["note"]
    return record


def main():
    cli = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    cli.add_argument("--sources", type=Path, default=SOURCES)
    cli.add_argument("--match", help="only re-check entries whose name matches this regular expression")
    args = cli.parse_args()
    rows = json.loads(args.sources.read_text(encoding="utf-8"))
    chosen = [r for r in rows if not args.match or re.search(args.match, r["name"], re.I)]
    date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    targets = [(r.get("check") or {}).get("url") or r.get("access_url") for r in chosen]
    with cf.ThreadPoolExecutor(16) as pool:
        results = list(pool.map(probe, targets))
    for row, result in zip(chosen, results):
        row["check"] = recorded(row.get("check") or {}, result, date)
    args.sources.write_text(json.dumps(rows, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"Checked {len(chosen)} sources on {date}: {dict(Counter(r['status'] for r in results))}")
    print("Now run python3 scripts/sync_ocean_sources.py to update the page.")


if __name__ == "__main__":
    main()
