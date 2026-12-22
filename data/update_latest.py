#!/usr/bin/env python3
"""
Keep the homepage's Substack rows and counts current.

- Adds a row to the homepage "Latest" list for each Substack post published
  after the newest post already listed. Events and op-eds stay hand-placed.
- Sets the "tools" and "posts" counts on the homepage Community card.

Run from the repo root, after data/build_substack.py. Safe to run daily:
with nothing new it changes nothing.
"""
import html
import json
import re
from pathlib import Path

HOME = Path("index.html")
MAX_ROWS = 11
SKIP_URLS = set()  # posts that should not appear, such as event announcements
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()

posts = json.loads(Path("data/substack_posts.json").read_text(encoding="utf-8"))
tools = json.loads(Path("data/proof_points.json").read_text(encoding="utf-8"))
page = HOME.read_text(encoding="utf-8")
before = page


def row(p):
    year, month = p["date"].split("-")[:2]
    e = lambda s: html.escape(s or "", quote=True)
    sub = f'<br><span class="rl-sub">{e(p["subtitle"])}</span>' if p.get("subtitle") else ""
    return (f'    <a href="{e(p["url"])}" target="_blank" rel="noopener">\n'
            f'      <span class="rl-date">{MONTHS[int(month) - 1]} {year}</span><span class="rl-kind">Essay</span>\n'
            f'      <span><strong>{e(p["title"])}</strong>{sub}</span>\n'
            f'    </a>\n')


m = re.search(r'(<div class="row-list" id="latest-list">\n)(.*?)(  </div>)', page, re.S)
if not m:
    raise SystemExit("index.html: #latest-list not found")
rows = re.findall(r'    <a href=.*?</a>\n', m.group(2), re.S)
listed = {html.unescape(re.search(r'href="([^"]+)"', r).group(1)) for r in rows}
newest = max((p["date"] for p in posts if p["url"] in listed), default="")
if not newest:
    raise SystemExit("index.html: no listed row matches data/substack_posts.json")

# >= so a second post dated the same day as the newest listed one still gets a row
new = [p for p in posts if p["date"] >= newest and p["url"] not in listed | SKIP_URLS]
new.sort(key=lambda p: p["date"], reverse=True)
rows = [row(p) for p in new] + rows
while len(rows) > MAX_ROWS:  # drop the oldest essay, never an event or op-ed
    essays = [i for i, r in enumerate(rows) if 'rl-kind">Essay<' in r]
    if not essays:
        break
    rows.pop(essays[-1])
if new:
    page = page[:m.start(2)] + "".join(rows) + page[m.end(2):]

for label, n in (("tools", len(tools)), ("posts", len(posts))):
    page, hits = re.subn(rf"<b>\d+</b><span>{label}</span>", f"<b>{n}</b><span>{label}</span>", page)
    if hits != 1:
        raise SystemExit(f"index.html: expected one '{label}' count, found {hits}")

if page != before:
    HOME.write_text(page, encoding="utf-8")
print(f"update_latest: {len(new)} post(s) added, {len(tools)} tools, {len(posts)} posts")
