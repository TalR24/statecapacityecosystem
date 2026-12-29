#!/usr/bin/env python3
"""Rehost Budget Requests (github.com/michaelzoorob/nyc-cb-budget-requests) under
/events/hackathons/public-engagement/budget-requests/.

The app is served as-is (README rule 12) with two additions on its map home page:
an SEO head and a credit line, as on the rehosted Hearts & Minds. Its pages link to
each other with root paths ("/dashboard/", "/fy2026/", "/plan/", "/summary/",
"/stories/", "/"),
so this script prefixes those with the rehost path.

Re-run after the source repo refreshes its data:

    python3 data/rehost_budget_requests.py ../nyc-cb-budget-requests
"""
import pathlib
import re
import shutil
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
PREFIX = "/events/hackathons/public-engagement/budget-requests"
DEST = ROOT / PREFIX.lstrip("/")
SITE = "https://statecapacityecosystem.com"

# Only the pages and the data they load. The pipeline, labeling tools and build
# scripts stay in the source repo.
PAGES = ["index.html", "dashboard/index.html", "home/index.html",
         "plan/index.html", "plan/planner.json", "summary/index.html",
         "stories/index.html"]

DESC = ("Every NYC community board's Capital and Expense Budget Requests since 2019 "
        "and the agency response to each, from NYC Open Data and the Register PDFs. "
        "Winner of the State Capacity Hackathon: Public Engagement.")

HEAD = f"""<meta name="description" content="{DESC}">
<meta property="og:description" content="{DESC}">
<link rel="canonical" href="{SITE}{PREFIX}/">
<meta property="og:type" content="website">
<meta property="og:url" content="{SITE}{PREFIX}/">
<meta property="og:title" content="Budget Requests · What every NYC community board asked the City for">
<meta property="og:image" content="{SITE}/assets/proof-points/budget-requests.jpg">
<meta name="twitter:card" content="summary_large_image">
"""

CREDIT = ('<p class="sce-credit" style="font-size:11px;line-height:1.45;color:#64748b;margin:6px 0 0;">'
          'Built by Michael Zoorob, Vishnu Reddy and Sara Venkatraman at the <a href="/events/hackathons/public-engagement/" style="color:inherit;">'
          'State Capacity Hackathon: Public Engagement</a>, September 30, 2026. Winner. '
          'Republished on the State Capacity Ecosystem site with permission. '
          '<a href="https://github.com/michaelzoorob/nyc-cb-budget-requests" target="_blank" '
          'rel="noopener" style="color:inherit;">Source ↗</a></p>')

# Quoted root paths to the app's own pages: "/dashboard/...", '/fy2026/', "/".
PAGE_PATH = re.compile(r"""(["'])/((?:dashboard|summary|plan|home|stories|fy20\d\d)/)""")
ROOT_HREF = re.compile(r"""href=(["'])/\1""")


def rewrite(text):
    text = PAGE_PATH.sub(lambda m: f"{m.group(1)}{PREFIX}/{m.group(2)}", text)
    text = ROOT_HREF.sub(lambda m: f"href={m.group(1)}{PREFIX}/{m.group(1)}", text)
    # home/ redirects to the map: location.replace("/"+location.search+...)
    text = text.replace('location.replace("/"+', f'location.replace("{PREFIX}/"+')
    # plan/ only links "Back" to a referring dashboard page under the app's own root.
    text = text.replace(r"/^\/(dashboard|fy\d{4})\//",
                        "/^" + PREFIX.replace("/", r"\/") + r"\/(dashboard|fy\d{4})\//")
    return text


# A page whose whole job is to send the visitor elsewhere: home/ (the map is now the home page)
# and the newest fy20xx/ (it is the dashboard).
REDIRECT = re.compile(r'location\.replace\("(' + re.escape(PREFIX) + r'/[^"]*)"\+')


def redirect_target(text):
    m = REDIRECT.search(text)
    return m.group(1) if m and len(text) < 3000 else None


def sub_head(text, rel):
    """Every other page names its own address (canonical and og:url) and has a description, so
    search engines index the rehosted copy under this site and the SEO check passes. The source
    pages carry neither a canonical nor og:url, and two of them have no description.

    The redirect pages are marked as stubs instead (noindex, canonical to the target, a meta
    refresh for readers that run no JavaScript), which keeps them out of the sitemap and llms.txt.
    Until Dec 29 2026 they were listed there as three pages with one description."""
    if "<title>" not in text:
        sys.exit(f"could not place the SEO head on {rel}: no <title>")
    target = redirect_target(text)
    if target:
        add = (f'<meta name="robots" content="noindex">\n'
               f'<link rel="canonical" href="{SITE}{target}">\n'
               f'<meta http-equiv="refresh" content="0; url={target}">\n')
        return text.replace("<title>", add + "<title>", 1)
    url = f"{SITE}{PREFIX}/{rel[:-len('index.html')]}"
    add = ""
    if 'rel="canonical"' not in text:
        add += f'<link rel="canonical" href="{url}">\n'
    if 'property="og:url"' not in text:
        add += f'<meta property="og:url" content="{url}">\n'
    if 'name="description"' not in text:
        add += f'<meta name="description" content="{DESC}">\n'
    return text.replace("<title>", add + "<title>", 1)


def main():
    src = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ROOT.parent / "nyc-cb-budget-requests")
    pages = PAGES + sorted(p.relative_to(src).as_posix() for p in src.glob("fy20[0-9][0-9]/index.html"))
    # stories/ loads its data (trends, phrase search, one file per year) by relative path.
    pages += sorted(p.relative_to(src).as_posix() for p in src.glob("stories/*.json"))
    missing = [p for p in pages if not (src / p).is_file()]
    if missing:
        sys.exit(f"missing in {src}: {missing}")
    if DEST.exists():
        shutil.rmtree(DEST)
    for rel in pages:
        out = DEST / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        if not rel.endswith(".html"):
            shutil.copyfile(src / rel, out)
            continue
        text = rewrite((src / rel).read_text(encoding="utf-8"))
        if rel == "index.html":
            text = text.replace('<link rel="icon" href="data:,">',
                                '<link rel="icon" type="image/png" href="/assets/sce_logo.png">', 1)
            text = text.replace("<title>", HEAD + "<title>", 1)
            text = re.sub(r'(<p class="sub">.*?</p>)', lambda m: m.group(1) + "\n" + CREDIT, text,
                          count=1, flags=re.S)
            if "sce-credit" not in text or 'rel="canonical"' not in text:
                sys.exit("could not place the SEO head or credit on index.html")
        else:
            text = sub_head(text, rel)
        out.write_text(text, encoding="utf-8")
    # Any root path the rewrite missed would point at the SCE site root.
    left = []
    for p in DEST.rglob("*.html"):
        t = p.read_text(encoding="utf-8")
        for m in re.finditer(r"""(["'])/(dashboard|summary|plan|home|stories|fy20\d\d)/""", t):
            left.append(f"{p.relative_to(ROOT)}: {t[m.start():m.start()+40]!r}")
        for m in re.finditer(r"""href=(["'])/\1""", t):
            left.append(f"{p.relative_to(ROOT)}: {t[m.start():m.start()+40]!r}")
    if left:
        sys.exit("unrewritten root paths:\n" + "\n".join(left))
    sitemap = (ROOT / "sitemap.xml").read_text(encoding="utf-8") if (ROOT / "sitemap.xml").exists() else ""
    unlisted = [rel for rel in pages if rel.endswith("index.html")
                and not redirect_target((DEST / rel).read_text(encoding="utf-8"))
                and f"<loc>{SITE}{PREFIX}/{rel[:-len('index.html')]}</loc>" not in sitemap]
    if unlisted:  # the sitemap is generated in the data site repo (seo/build_sitemap.py --site sce), so only say so
        print(f"::warning::{len(unlisted)} rehosted page(s) are not in sitemap.xml: {', '.join(unlisted)}")
    print(f"rehosted {len(pages)} files to {DEST.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
