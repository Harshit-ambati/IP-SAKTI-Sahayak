#!/usr/bin/env python3
"""Check operational REAL-source URLs; --live performs HTTP GET and PDF hash checks."""
import argparse
import concurrent.futures
import csv
import hashlib
import json
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load_references(root=ROOT):
    sources = {s["source_id"]: s for s in json.loads((root / "data/corpus/corpus_manifest.json").read_text(encoding="utf-8"))["sources"]}
    refs = []
    for filename, field in (("documents.csv", "official_url"), ("source_register.csv", "official_url"), ("passages.csv", "source_url")):
        with (root / "data/corpus" / filename).open(encoding="utf-8", newline="") as handle:
            for row in csv.DictReader(handle):
                refs.append((filename, row["source_id"], row[field]))
    fixtures = json.loads((root / "data/translations/paired_answer_fixtures.json").read_text(encoding="utf-8"))
    for pair in fixtures:
        for lang in ("en", "hi", "te"):
            refs.extend((f"{pair['pair_id']}.{lang}", ev["source_id"], ev["source_url"]) for ev in pair[lang].get("evidence", []))
    for location, sid, url in refs:
        assert sid in sources, f"{location}: unknown source {sid}"
        assert url == sources[sid]["official_url"], f"{location}: stale URL for {sid}: {url}"
        assert url.startswith("https://"), f"{location}: HTTPS required"
    assert sources["REAL-017"]["activation_status"] == "superseded_quarantined_2014_abs"
    assert sources["REAL-019"]["activation_status"] == "unverified_source_url_404"
    assert sources["REAL-019"]["link_role"] == "official_discovery_portal_not_original_document"
    return sources, refs


def fetch_url(url, timeout=25):
    attempts = []
    for _ in range(2):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (IP-SAKTI source link verification)"})
            with urllib.request.urlopen(req, timeout=timeout) as response:
                body = response.read()
                result = {"url": url, "status": response.status, "final_url": response.url, "bytes": len(body), "sha256": hashlib.sha256(body).hexdigest(), "is_pdf": body.lstrip().startswith(b"%PDF-"), "error": ""}
                attempts.append(result)
                if response.status == 200:
                    return {**result, "attempts": attempts}
        except urllib.error.HTTPError as exc:
            attempts.append({"url": url, "status": exc.code, "error": str(exc)})
        except (OSError, urllib.error.URLError) as exc:
            attempts.append({"url": url, "status": None, "error": str(exc)})
    return {**attempts[-1], "attempts": attempts}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    sources, refs = load_references()
    print(f"PASS: {len(sources)} sources and {len(refs)} operational references use canonical URLs; quarantines preserved", flush=True)
    if not args.live:
        return 0
    urls = sorted({s["official_url"] for s in sources.values()})
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        results = {r["url"]: r for r in pool.map(fetch_url, urls)}
    errors = []
    for sid, source in sorted(sources.items()):
        result = results[source["official_url"]]
        ok = result.get("status") == 200
        if "source_file_sha256" in source:
            ok = ok and result.get("is_pdf") and result.get("sha256") == source["source_file_sha256"]
        if not ok:
            errors.append(sid)
        print(f"{'PASS' if ok else 'FAIL'} {sid}: HTTP {result.get('status')} {source.get('link_role', 'official_document_or_portal')}", flush=True)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps({"checked_at_utc": datetime.now(timezone.utc).isoformat(), "source_count": len(sources), "unique_urls": len(urls), "failed_sources": errors, "results": list(results.values())}, indent=2) + "\n", encoding="utf-8")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
