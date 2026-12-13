#!/usr/bin/env python3
"""
Fetch the full post archive of the SCE Substack and write data/substack_posts.json
for the Community & Platform > Substack page. Run from the repo root.

The publication lives on the custom domain substack.statecapacityecosystem.com
(since 2026-09-03; the old henrygrunzweig subdomain 404s), so the
archive API lives there. Called daily by the refresh workflow; a network
failure leaves the previous JSON in place.
"""
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

# The archive API pages by cursor: it returns {"posts": [...], "nextCursor": ...}
# and rejects offset and limit=50 with HTTP 400 (since late Oct 2026).
ARCHIVE = "https://substack.statecapacityecosystem.com/api/v1/archive?sort=new&limit=25"
OUT = Path("data/substack_posts.json")

posts, seen, cursor, pages = [], set(), None, 0
while True:
    url = ARCHIVE + (f"&cursor={urllib.parse.quote(cursor)}" if cursor else "")
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (statecapacityecosystem.com build)"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            data = json.load(r)
    except urllib.error.HTTPError as e:
        if 400 <= e.code < 500:
            # The API refused the request itself: its contract changed. Exit 2 so
            # the refresh workflow fails the run (and emails) instead of going stale.
            print(f"archive API refused the request (HTTP {e.code}); update this script. {url}", file=sys.stderr)
            sys.exit(2)
        raise
    pages += 1
    batch = data.get("posts", []) if isinstance(data, dict) else data
    new = 0
    for p in batch:
        if p.get("id") in seen:
            continue
        seen.add(p.get("id"))
        new += 1
        if p.get("audience") not in (None, "everyone"):
            continue
        posts.append({
            "title": p.get("title", "").strip(),
            "subtitle": (p.get("subtitle") or "").strip(),
            "date": (p.get("post_date") or "")[:10],
            "url": p.get("canonical_url", ""),
        })
    cursor = data.get("nextCursor") if isinstance(data, dict) else None
    if not batch or not new or not cursor or pages >= 40:
        break

if not posts:
    sys.exit("archive returned no posts; leaving existing JSON untouched")

posts.sort(key=lambda p: p["date"], reverse=True)
OUT.write_text(json.dumps(posts, indent=2, ensure_ascii=False) + "\n")
print(f"substack_posts.json: {len(posts)} public posts from {len(seen)} archive entries over {pages} page(s) (cursor paging to the end), newest {posts[0]['date']}")
