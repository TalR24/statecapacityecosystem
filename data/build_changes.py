#!/usr/bin/env python3
"""Maintains data/changes.json: a rolling change feed of the org directory,
built from data/directory.csv. Idempotent when the directory is unchanged.

Organizations are never removed from the directory (closed ones stay, marked
"Defunct (Mon YYYY)"), and a renamed organization keeps its old name as
"(fmr. Old Name)". So rows are matched across refreshes on their Website
(normalized domain plus path) first and on Org Name only as a fallback: a row
whose website matches but whose name differs is ONE "updated" event with the
previous name recorded, never a removal plus an addition.

Matching order (each pass only sees rows the earlier passes left unmatched):
  1. same name and same website
  2. same website, when exactly one old and one new row carry it (a rename)
  3. same name (the website changed)
  4. the new name's "(fmr. Old Name)" names an old row (a rename with a new website)
Rows left over are added (new) or removed (old).

State format: {"<Org Name>": {"site": "<normalized website>", "hash": "<sha1>"}}.
The older format ({"<Org Name>": "<sha1>"}) is upgraded on read, with websites
taken from the last committed directory.csv.

Usage:
  python3 data/build_changes.py                  # normal daily run
  python3 data/build_changes.py --diff OLD NEW   # print the diff of two CSV files, change nothing
"""

import csv
import hashlib
import json
import re
import subprocess
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIRECTORY_CSV = ROOT / "data" / "directory.csv"
CHANGES_JSON = ROOT / "data" / "changes.json"

MAX_ENTRIES = 12
FIELDS = ["Org Name", "Primary Segment", "Secondary Segments", "Focus", "Description",
          "Funding Model", "Funding Detail", "Website", "Problem Area", "Problem Topic"]


FMR_RE = re.compile(r"\(fmr\.?\s+([^)]+)\)", re.IGNORECASE)


def norm_site(website):
    """Domain plus path: lowercase, no scheme, no www., no query, fragment or trailing slash."""
    w = (website or "").strip().lower()
    w = re.sub(r"^[a-z][a-z0-9+.-]*://", "", w)
    w = re.sub(r"^www\.", "", w)
    w = re.split(r"[?#]", w)[0].rstrip("/")
    return w


def read_rows(text):
    reader = csv.DictReader(text.lstrip("﻿").splitlines())
    rows = {}
    for row in reader:
        name = (row.get("Org Name") or "").strip()
        if name:
            rows[name] = row
    return rows


def row_hash(row):
    joined = "|".join(row.get(f, "") for f in FIELDS)
    return hashlib.sha1(joined.encode("utf-8")).hexdigest()


def snapshot(rows):
    return {name: {"site": norm_site(row.get("Website")), "hash": row_hash(row)} for name, row in rows.items()}


def committed_rows(ref="HEAD"):
    """The directory.csv at a git ref, used for field-level diffs and state upgrades."""
    try:
        out = subprocess.run(["git", "show", f"{ref}:data/directory.csv"],
                             cwd=ROOT, capture_output=True, text=True, check=True)
        return read_rows(out.stdout)
    except Exception:
        return {}


def upgrade_state(state):
    """Old state mapped name -> hash; add each name's website from the committed CSV."""
    if not state or all(isinstance(v, dict) for v in state.values()):
        return state
    prev = committed_rows()
    return {name: (v if isinstance(v, dict) else {"site": norm_site((prev.get(name) or {}).get("Website")), "hash": v})
            for name, v in state.items()}


def match(old, new):
    """old/new: {name: {"site", "hash"}}. Returns (pairs [(old_name, new_name)], added, removed)."""
    old_left, new_left = set(old), set(new)
    pairs = []

    # 1. same name and same website
    for name in sorted(new_left & old_left):
        if old[name]["site"] == new[name]["site"]:
            pairs.append((name, name))
    for o, n in pairs:
        old_left.discard(o)
        new_left.discard(n)

    # 2. same website, one old and one new row on it: a rename
    by_site_old, by_site_new = defaultdict(list), defaultdict(list)
    for name in old_left:
        if old[name]["site"]:
            by_site_old[old[name]["site"]].append(name)
    for name in new_left:
        if new[name]["site"]:
            by_site_new[new[name]["site"]].append(name)
    for site, news in by_site_new.items():
        olds = by_site_old.get(site, [])
        if len(news) == 1 and len(olds) == 1:
            pairs.append((olds[0], news[0]))
            old_left.discard(olds[0])
            new_left.discard(news[0])

    # 3. same name (the website changed)
    for name in sorted(new_left & old_left):
        pairs.append((name, name))
        old_left.discard(name)
        new_left.discard(name)

    # 4. "(fmr. Old Name)" in the new name points at an unmatched old row: a rename
    #    that also moved to a new website (e.g. DebtBook -> Monetary, Nov 2026)
    for name in sorted(new_left):
        for former in FMR_RE.findall(name):
            former = former.strip()
            hit = next((o for o in sorted(old_left) if o == former or FMR_RE.sub("", o).strip() == former), None)
            if hit:
                pairs.append((hit, name))
                old_left.discard(hit)
                new_left.discard(name)
                break

    return pairs, sorted(new_left), sorted(old_left)


def diff_fields(old_row, new_row):
    return [k for k in FIELDS if (old_row or {}).get(k, "") != (new_row or {}).get(k, "")]


def diff(old_state, new_rows, old_rows):
    """Returns (added, removed, edited_records) between a state and the current rows."""
    new_state = snapshot(new_rows)
    pairs, added, removed = match(old_state, new_state)
    edited = []
    for o, n in sorted(pairs, key=lambda p: p[1]):
        if old_state[o]["hash"] == new_state[n]["hash"] and o == n:
            continue
        rec = {"name": n, "fields": diff_fields(old_rows.get(o), new_rows.get(n)) if o in old_rows else []}
        if o != n:
            rec["previous_name"] = o
            if "Org Name" not in rec["fields"]:
                rec["fields"] = ["Org Name"] + rec["fields"]
        edited.append(rec)
    return added, removed, edited


def load_changes():
    if CHANGES_JSON.exists():
        return json.loads(CHANGES_JSON.read_text())
    return {"state": {}, "entries": []}


def make_entry(day, added, removed, edited):
    return {"date": day, "added": added, "removed": removed, "edited": edited,
            "counts": {"added": len(added), "removed": len(removed), "edited": len(edited)}}


def main():
    if len(sys.argv) == 4 and sys.argv[1] == "--diff":
        old_rows = read_rows(Path(sys.argv[2]).read_text(encoding="utf-8"))
        new_rows = read_rows(Path(sys.argv[3]).read_text(encoding="utf-8"))
        added, removed, edited = diff(snapshot(old_rows), new_rows, old_rows)
        print(json.dumps(make_entry("diff", added, removed, edited), indent=2))
        return

    rows = read_rows(DIRECTORY_CSV.read_text(encoding="utf-8"))
    changes = load_changes()
    state = upgrade_state(changes.get("state", {}))
    entries = changes.get("entries", [])
    today = date.today().isoformat()

    if not state:
        changes["state"] = snapshot(rows)
        changes["entries"] = entries
        changes["last_refreshed"] = today
        CHANGES_JSON.write_text(json.dumps(changes, indent=2))
        print(f"build_changes: initialized state with {len(rows)} organizations, no entry recorded")
        return

    added, removed, edited = diff(state, rows, committed_rows())
    if not added and not removed and not edited:
        changes["state"] = state
        CHANGES_JSON.write_text(json.dumps(changes, indent=2))
        print("build_changes: no changes detected, state unchanged")
        return

    new_entry = make_entry(today, added, removed, edited)
    if entries and entries[0].get("date") == today:
        ex = entries[0]
        merged_added = sorted(set(ex.get("added", [])) | set(added))
        merged_removed = sorted(set(ex.get("removed", [])) | set(removed))
        merged = {e["name"]: e for e in ex.get("edited", [])}
        for rec in edited:
            prev = merged.get(rec["name"], {})
            rec = dict(rec, fields=sorted(set(prev.get("fields", [])) | set(rec["fields"]), key=FIELDS.index))
            if prev.get("previous_name") and "previous_name" not in rec:
                rec["previous_name"] = prev["previous_name"]
            merged[rec["name"]] = rec
        entries[0] = make_entry(today, merged_added, merged_removed, [merged[n] for n in sorted(merged)])
    else:
        entries.insert(0, new_entry)

    changes["entries"] = entries[:MAX_ENTRIES]
    changes["state"] = snapshot(rows)
    changes["last_refreshed"] = today
    CHANGES_JSON.write_text(json.dumps(changes, indent=2))
    print(f"build_changes: {len(added)} added, {len(removed)} removed, {len(edited)} updated "
          f"({sum(1 for e in edited if 'previous_name' in e)} renamed); entry recorded for {today}")


if __name__ == "__main__":
    main()
