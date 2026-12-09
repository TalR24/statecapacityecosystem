#!/usr/bin/env python3
"""
Patch hardcoded stat strings after a CSV rebuild.
Run from the repo root (not from data/).
Called by the GitHub Actions refresh workflow after build_affinity.py and build_people.py.
"""
import json
import re
from pathlib import Path

aff  = json.loads(Path("data/affinity.json").read_text())
dirs = json.loads(Path("data/directory.json").read_text())

s          = aff["stats"]
org_count  = s["org_count"]
edge_count = s["edge_count"]
max_w      = round(s["max_weight"], 2)
median_w   = round(s["median_weight"], 2)
topics     = {t for o in dirs for t in o.get("problem_statements", [])}
funded     = sum(1 for o in dirs if o.get("named_funders"))


def sub(text, pattern, replacement, label, flags=re.DOTALL):
    result, n = re.subn(pattern, replacement, text, flags=flags)
    if n == 0:
        raise ValueError(f"Pattern not found in {label!r}:\n  {pattern!r}")
    print(f"  {label}: {n} match(es) replaced")
    return result


# ── 1. methodology/index.html ──
p = Path("ecosystem/methodology/index.html")
html = p.read_text()
html = sub(
    html,
    r"Approximately \d+ of \d+ organizations have at least one named funder detected",
    f"Approximately {funded} of {org_count} organizations have at least one named funder detected",
    "ecosystem/methodology/index.html (funder callout)",
)
html = sub(
    html,
    r"<strong>\d+ nodes and [\d,]+ edges</strong>, with a maximum edge score of \d+\.\d+ and a median of \d+\.\d+",
    f"<strong>{org_count} nodes and {edge_count:,} edges</strong>, "
    f"with a maximum edge score of {max_w:.2f} and a median of {median_w:.2f}",
    "ecosystem/methodology/index.html (dataset stats line)",
)
p.write_text(html)

# ── 2. README.md (project README — four stat locations) ──
p = Path("README.md")
md = p.read_text()
md = sub(
    md,
    r"- \d+ orgs, [\d,]+ kept edges",
    f"- {org_count} orgs, {edge_count:,} kept edges",
    "project README.md (current dataset stats)",
)
md = sub(
    md,
    r"- Funder coverage: \d+/\d+ orgs",
    f"- Funder coverage: {funded}/{org_count} orgs",
    "project README.md (funder coverage)",
)
md = sub(
    md,
    r"For \d+ orgs with rich curator-assigned tags",
    f"For {org_count} orgs with rich curator-assigned tags",
    "project README.md (TF-IDF trade-off note)",
)
md = sub(
    md,
    r"- Max edge: \d+\.\d+, median: \d+\.\d+",
    f"- Max edge: {max_w:.2f}, median: {median_w:.2f}",
    "project README.md (max edge and median)",
)
p.write_text(md)

# ── 3. Rounded "N00+ organizations" label (nav dropdown, meta tags, heroes, cards) ──
# Derived from the live count, rounded down to the nearest hundred (Henry, Dec 2026).
# The nav dropdown text itself comes from data/sync_chrome.py, which reads the same
# count; this patch keeps already-written pages in step without a chrome rerun.
ORG_LABEL = f"{org_count // 100 * 100}+"
LABEL_RE = re.compile(r"(?<![\d,])\d+00\+(?=(?: state capacity)? organizations| ORGANIZATIONS)")
SKIP = ("community/substack/", "events/hackathons/public-engagement/budget-requests/",
        "events/hackathons/public-engagement/hearts-and-minds/", "events/hackathons/civic-tech-build-night/tideline/")
n_files = 0
for page in sorted(Path(".").rglob("index.html")):
    rel = page.as_posix()
    if rel.startswith(SKIP) or rel.startswith((".git/", "node_modules/")):
        continue
    text = page.read_text()
    new = LABEL_RE.sub(ORG_LABEL, text)
    if new != text:
        page.write_text(new)
        n_files += 1
print(f"  rounded label {ORG_LABEL}: {n_files} page(s) patched")

print(
    f"\nAll stats updated: {org_count} orgs · {edge_count:,} edges · "
    f"{len(topics)} topics · {funded}/{org_count} funded"
)
