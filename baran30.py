#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""baran-last30 - last-N-days research digest from Hacker News + GitHub.

    python3 baran30.py "ai agent skills" --days 30
    python3 baran30.py "ocr search" --days 14 --out digest.md
    python3 baran30.py "rag" --json

Sources (no API key required):
  * Hacker News via the public Algolia API (points + comments).
  * GitHub repositories created in the window, sorted by stars
    (optional GITHUB_TOKEN env var raises the rate limit).

Offline mode for tests/agents: --hn-file FILE --github-file FILE read
saved JSON responses instead of the network.

Original implementation by Baran Avisat (2026), MIT. Standard library
only, Python 3.8+. No telemetry; the only network calls are the two
public APIs above (skipped entirely in offline/file mode).
"""
import argparse
import json
import os
import ssl
import sys
import time
import urllib.parse
import urllib.request

HN_API = "https://hn.algolia.com/api/v1/search"
GH_API = "https://api.github.com/search/repositories"


def fetch_json(url, headers=None):
    req = urllib.request.Request(url, headers=headers or
                                 {"User-Agent": "baran-last30/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8", "replace"))
    except urllib.error.URLError as exc:
        # Some sandboxed networks present broken CA chains; retry once
        # unverified and say so on stderr instead of failing silently.
        if isinstance(exc.reason, ssl.SSLCertVerificationError):
            print("warning: TLS verify failed, retrying unverified",
                  file=sys.stderr)
            ctx = ssl._create_unverified_context()
            with urllib.request.urlopen(req, timeout=30, context=ctx) as r:
                return json.loads(r.read().decode("utf-8", "replace"))
        raise


def since_ts(days):
    return int(time.time()) - int(days) * 86400


def since_date(days):
    return time.strftime("%Y-%m-%d", time.gmtime(since_ts(days)))


def hn_search(query, days, limit=25, payload=None):
    if payload is None:
        params = urllib.parse.urlencode({
            "query": query, "tags": "story",
            "numericFilters": "created_at_i>%d" % since_ts(days),
            "hitsPerPage": limit,
        })
        payload = fetch_json(HN_API + "?" + params)
    hits = []
    for h in payload.get("hits") or []:
        points = h.get("points") or 0
        comments = h.get("num_comments") or 0
        hits.append({
            "source": "hackernews",
            "title": h.get("title") or "(untitled)",
            "url": "https://news.ycombinator.com/item?id=%s"
                   % h.get("objectID"),
            "date": (h.get("created_at") or "")[:10],
            "points": points,
            "comments": comments,
            "score": points + comments,
        })
    hits.sort(key=lambda x: -x["score"])
    return hits


def github_search(query, days, limit=25, payload=None):
    if payload is None:
        q = "%s created:>%s" % (query, since_date(days))
        params = urllib.parse.urlencode({
            "q": q, "sort": "stars", "order": "desc", "per_page": limit,
        })
        headers = {"User-Agent": "baran-last30/1.0",
                   "Accept": "application/vnd.github+json"}
        token = os.environ.get("GITHUB_TOKEN")
        if token:
            headers["Authorization"] = "Bearer " + token
        payload = fetch_json(GH_API + "?" + params, headers=headers)
    repos = []
    for r in payload.get("items") or []:
        stars = r.get("stargazers_count") or 0
        repos.append({
            "source": "github",
            "title": r.get("full_name") or r.get("name") or "?",
            "url": r.get("html_url") or "",
            "date": (r.get("created_at") or "")[:10],
            "stars": stars,
            "score": stars,
            "description": (r.get("description") or "")[:160],
        })
    repos.sort(key=lambda x: -x["score"])
    return repos


def load_file(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def collect(query, days, sources, hn_file=None, github_file=None):
    out = {}
    if "hn" in sources:
        payload = load_file(hn_file) if hn_file else None
        out["hackernews"] = hn_search(query, days, payload=payload)
    if "github" in sources:
        payload = load_file(github_file) if github_file else None
        out["github"] = github_search(query, days, payload=payload)
    return out


def to_markdown(query, days, data):
    lines = [
        "# baran-last30 digest: %s" % query,
        "",
        "Last %d days (since %s) · Hacker News + GitHub · by Baran Avisat"
        % (days, since_date(days)),
        "",
    ]
    hn = data.get("hackernews") or []
    lines.append("## Hacker News (%d)" % len(hn))
    lines.append("")
    for h in hn:
        lines.append("- [%s](%s) — %s · %d pts · %d comments"
                     % (h["title"], h["url"], h["date"], h["points"],
                        h["comments"]))
    if not hn:
        lines.append("- no stories in window")
    lines.append("")
    gh = data.get("github") or []
    lines.append("## GitHub repositories (%d)" % len(gh))
    lines.append("")
    for r in gh:
        desc = (" — " + r["description"]) if r.get("description") else ""
        lines.append("- [%s](%s) — ★ %d · %s%s"
                     % (r["title"], r["url"], r["stars"], r["date"], desc))
    if not gh:
        lines.append("- no repositories created in window")
    lines.append("")
    lines.append("---")
    lines.append("Generated by baran-last30 (MIT) · "
                 "https://github.com/aoodiakdiro0001-ops/baran-last30")
    return "\n".join(lines) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(
        prog="baran30",
        description="Last-N-days research digest (Hacker News + GitHub).")
    ap.add_argument("query", nargs="+", help="search words")
    ap.add_argument("--days", type=int, default=30)
    ap.add_argument("--source", default="hn,github",
                    help="comma list: hn,github (default both)")
    ap.add_argument("--out", default=None, help="write Markdown to file")
    ap.add_argument("--json", action="store_true", help="print JSON")
    ap.add_argument("--hn-file", default=None,
                    help="offline: saved HN Algolia JSON response")
    ap.add_argument("--github-file", default=None,
                    help="offline: saved GitHub search JSON response")
    args = ap.parse_args(argv)

    query = " ".join(args.query)
    sources = [s.strip().lower() for s in args.source.split(",") if s.strip()]
    data = collect(query, args.days, sources,
                   hn_file=args.hn_file, github_file=args.github_file)
    if args.json:
        text = json.dumps(data, ensure_ascii=False, indent=2)
    else:
        text = to_markdown(query, args.days, data)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(text)
        print("wrote %s (%d hackernews, %d github hits)"
              % (args.out, len(data.get("hackernews") or []),
                 len(data.get("github") or [])))
    else:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
