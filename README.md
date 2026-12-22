# State Capacity Ecosystem (statecapacityecosystem.com)

Last refreshed: Nov 30 2026. This file describes the site as it is now. Read it before changing anything; several collaborators edit this repo.

## What this repo is

The public site for the State Capacity Ecosystem (SCE), a network of people and organizations working on government capacity.

- **Live site:** https://statecapacityecosystem.com/ (GitHub Pages from `TalR24/statecapacityecosystem`, `main` branch, repo root; `CNAME` pins the domain).
- **Substack:** https://substack.statecapacityecosystem.com/
- **Maintainers:** Tal Roded builds the site and its visualization layer. The SCE team (Henry Grunzweig curates the organization sheet) owns the underlying database.
- **Related repos:** `TalR24/state-capacity-ecosystem` is the private work repo (CRM and archives) and never deploys. `TalR24/nycur-data-premium` holds the `sce-connect` Cloudflare Worker (`sce_connect_worker/`, deployed by `deploy_sce_connect.yml`) that every form on this site posts to. `TalR24/nycur-data-website` serves path-preserving redirect stubs at the old data.nycuriosity.com URLs, runs the monthly SCE email (`sce_monthly.yml`) and generates this site's `llms.txt`, JSON-LD and `sitemap.xml` from its `seo/` scripts.

## Site map

Every page is a hand-authored static HTML file. The shared header (brand mark, Ecosystem, Events, Community and About with dropdowns, and a Join the Slack button that links to `/community/slack/`) and the footer are generated into every chrome page by `data/sync_chrome.py`; the look comes from `assets/sce.css` (see Design tokens).

| Section | Path | What it holds |
|---|---|---|
| Home | `/` (`index.html`) | Narrative bands: hero, problem, mission and vision, who is in the room, three-pillar loop, why it works, record stats, partners, latest, build with us |
| Events | `/events/` | Events hub; `hackathons/` (with `civic-tech-build-night/` and the rehosted `tideline/`; `public-engagement/`, the Sept 30 2026 recap, and the rehosted `hearts-and-minds/` and `budget-requests/` under it), `sponsors-checklist/`, `demo-nights/` (hub, plus `december-2026/` for the Dec 10 2026 State Capacity Demo Night) and `salons/` (Coming soon). All are in the Events menu |
| Ecosystem | `/ecosystem/` | Landing with the search entry and change feed; `search/`, `organizations/` (Organization Directory), `connect/`, `affinity-map/`, `methodology/` |
| Community | `/community/` | Landing; `slack/` (the Slack page, which holds the Get involved form), `substack/` (post hub, `mamdani-ai-priorities/` and the grocery prototype, hosted as-is), `playbooks/` (docx and pptx downloads), `proof-points/` |
| About | `/about/` | Mission, what we run, the team, a Get in touch link to the Get involved form |
| Redirects | `databases/` (index plus four subfolders), vacated paths | Meta-refresh stubs that keep query and hash; never delete one |
| Old roadmap | `/roadmap/` | The Oct 2026 roadmap page fed by `data/roadmap.csv`. `noindex`, not in the sitemap or any menu, replaced by `/internal/tracker/`. Its removal is on the `internal-tracker` branch, waiting for Henry's confirmation |
| Meta | `404.html`, `robots.txt`, `sitemap.xml`, `llms.txt`, `CNAME`, `.nojekyll` | Generated or fixed files (see SEO below) |

Other folders:

- `assets/`: `sce.css` (the design system), `sce-nav.js` (header dropdowns on touch), `sce-search.js` (the one search engine), `sce_logo.png` (favicon), `proof-points/` (640x360 JPG preview per tool).
- `data/`: the pipeline, described next.
- `.github/`: workflows and the site-health docs.

## Internal tracker

`/internal/tracker/` (`internal/tracker/index.html`) is the team's read-only tracker. It is `noindex, nofollow`, excluded from `sitemap.xml`, and linked from no page, nav or footer; it carries no site chrome.

- **Data:** the Tracker tab (gid 836269501) of the team Google Sheet; the whole document is published to the web. Columns: group, kind, title, owner, when, status, workstream, partner, note.
- **CSV URL:** `TRACKER_CSV_URL` at the top of the page script holds the tab's published CSV URL (`pub?gid=836269501&single=true&output=csv`). If the fetch fails or the response does not start with the `group,kind,title` header the page falls back to `/data/tracker.csv`.
- **Refresh the fallback:** export the Tracker tab as CSV over `data/tracker.csv` and commit it. The file is public in the repo.
- **Testing:** `?today=YYYY-MM-DD` overrides today for the overdue marker; `?share=1&partner=NAME` opens the share view.

## Data and build pipeline

Two source files, edited by people, never by scripts:

- `data/directory.csv`: the organization sheet (Henry's export). Ten columns read by name: Org Name, Primary Segment, Secondary Segments, Focus, Description, Funding Model, Funding Detail, Website, Problem Area, Problem Topic. Curation rules (Henry): organizations are never removed (a closed one stays and its Description starts with `Defunct (Mon YYYY)`), a paused program's Description has a sentence starting `Paused:`, and a renamed organization keeps `(fmr. Old Name)` in Org Name. Focus holds the government level: Federal, State, Local (renamed from City in Dec 2026). The builds (`build_affinity.py`, `build_people.py`) and the `sce-connect` Worker accept both City and Local and always emit Local, in the order Federal, State, Local; front-end pages also map old `geo=City` URL params to Local. Once Henry's Local-only CSV has landed, City support can be dropped.
- `data/connect_submissions.csv`: the Connect directory of people and opportunities, published from Henry's curated CSV. The in-page form sends new submissions to the CRM for review (see Connect under decisions).

Scripts (run from the repo root; `data/requirements-build.txt` lists numpy and sentence-transformers):

| Script | Reads | Writes |
|---|---|---|
| `data/build_affinity.py` | `directory.csv` | `affinity.json`, `directory.json`, `affinity_search.json` (`--require-embeddings` fails instead of falling back to TF-IDF) |
| `data/build_people.py` | `connect_submissions.csv` | `connect.json` (including `contact_preference`) |
| `data/build_changes.py` | the JSON above | `changes.json` (per-org website and hash, `last_refreshed`, and the last 12 refresh diffs). Rows match on normalized website, then name, then the `(fmr. Old Name)` tag, so a rename is one update with `previous_name`, never a removal plus an addition. `--diff OLD.csv NEW.csv` prints a diff without writing |
| `data/build_substack.py` | Substack archive API (cursor paging, `limit=25`; offset and `limit=50` return HTTP 400 since late Oct 2026) | `substack_posts.json` |
| `data/update_latest.py` | `substack_posts.json`, `proof_points.json` | adds a row to the homepage Latest list for each new Substack post and sets the homepage `tools` and `posts` counts in `index.html`. The list stays at 11 rows: the oldest essay drops off, events and op-eds stay. To keep a post out, add its URL to `SKIP_URLS` in the script |
| `data/update_stats.py` | `affinity.json` | patches stat strings in `ecosystem/methodology/index.html` and this README |
| `data/build_static_snapshots.py` | the JSON files | pre-rendered copies of JS-built content on 8 pages (see below) |
| `data/notify_new_connect.py` | old and new `connect.json` | emails new Connect entries that carry a contact address |
| `data/site_health.py` | the whole repo | monthly drift report (see `.github/SITE_HEALTH.md`) |
| `data/candidates/build_civictech_guide_candidates.py` | Civic Tech Field Guide export | the review CSV for Henry (see `data/candidates/README.md`) |

`data/proof_points.json` is hand-maintained (15 tools). File order is display order, and the homepage shows the first eight. An entry with `"shown_at": "demo-night-2026-12"` carries the "Demo Night · Dec 2026" tag and answers the gallery's "Shown at Demo Night" filter (`?shown=demo-night-2026-12`); the tag labels live in `SHOWN_LABELS` in both the gallery script and `proof_points_grid()`, which must match. Every other `data/*.json` is generated; never hand-edit it. The builds are deterministic: the same CSV gives the same JSON.

### Affinity score

Source of truth: `data/build_affinity.py`. Text model: `sentence-transformers/all-MiniLM-L6-v2`, about 90 MB, downloaded on first run and cached.

```
score = 0.40 x P(description embedding cosine)
      + 0.30 x P(rarity-weighted topic Jaccard)
      + 0.15 x P(named-funder Jaccard)
      + 0.15 x P(segment Jaccard)
```

`P(v)` is the percentile rank among all positive values of that signal across every candidate pair (0 stays 0). Without it the tag signals decide nearly every edge, because a Jaccard over two or three tags is often 1.0.

- **Description (0.40):** embedding cosine of `name. description Topics: ...`.
- **Topics (0.30):** Jaccard over the 36 Problem Topics, each weighted `log(N / df)` so rare topics count more. Problem Areas are not a scored signal.
- **Funders (0.15):** Jaccard over funders from the `KNOWN_FUNDERS` list (with aliases) plus a regex for names ending in Foundation, Fund, Ventures, Philanthropies, Trust or Initiative. Zero when either organization has no detected funder.
- **Segments (0.15):** plain Jaccard over primary and secondary segments, no primary-segment boost.
- **Edges:** each organization keeps its K=6 strongest pairs; the edge set is the union. `mutual` marks pairs where each is in the other's top six. No score floor and no per-organization edge limit, so hubs exist. Each edge stores its shared topics, funders and terms.
- **Status:** `sunset` (shown as Closed) when the description starts with `Defunct (`; `paused` (shown as Paused) when a sentence starts with `Paused:`; `active` otherwise. `status_note` holds the date in the parentheses or the Paused sentence. `STATUS_OVERRIDES` still wins when set.

Current dataset stats (refreshed by `data/update_stats.py`; do not reword these four lines, the script matches them):
- 341 orgs, 1,422 kept edges
- Funder coverage: 82/341 orgs
- Max edge: 0.92, median: 0.73 (kept edges; the map opens at the 25th percentile)

Other facts from `affinity.json`: 7 Problem Areas, 36 Problem Topics, 11 segments, 624 mutual edges, 4 closed and 1 paused organizations.

### Search

`assets/sce-search.js` is the only search engine. It serves the Ecosystem landing modal, `/ecosystem/search/` and the directory search box, fetching `directory.json`, `affinity_search.json` and `connect.json` lazily. Ranking is TF-IDF cosine in the browser plus a name-substring bonus and multiplicative boosts (topic or area named in the query, place match, level match, funding intent). The default tab is a guided sentence builder (`SCESearch.mountGuide()`, goals in `SCESearch.GOALS`); the keyword tab carries `mode=search` in its URL.
For 341 orgs with rich curator-assigned tags, TF-IDF in the browser is the right split: the affinity score uses embeddings at build time, and the query has to be scored with nothing to download.
Keep the tokenizer (minimum 3 letters except `ai ml ux hr dc ev`, same stopword list) identical in `build_affinity.py`, the Affinity Map page and `sce-search.js`; `site_health.py` checks this.

### Static snapshots

Crawlers that do not run JavaScript read pre-rendered copies of JS-built blocks. `data/build_static_snapshots.py` writes them between `<!-- static:<id>:start/end -->` markers inside the element the page JS fills (the JS replaces them on load), mirroring `seo/static_snapshot.py` in the data site (this repo cannot import it). Pages: `index.html` (segment chips and the tool band), `community/index.html`, `community/proof-points/`, `ecosystem/` (change feed), `ecosystem/organizations/`, `ecosystem/connect/`, `ecosystem/methodology/`, `ecosystem/affinity-map/`. The script raises if a marker is missing, so keep the markers when editing those pages.

## Automation

| Workflow | Schedule (UTC) | What it does |
|---|---|---|
| `.github/workflows/refresh_state_capacity.yml` | daily 11:00, or manual (`force_rebuild`) | Rebuilds org JSON, stats and the change feed when `directory.csv` is newer than `affinity.json`; rebuilds `connect.json` and emails new entries when the Connect CSV changed; refreshes `substack_posts.json` (a network error keeps the old list; a 4xx from the archive API also keeps it but fails the run at the end, so an API change is noticed); rebuilds static snapshots; commits whatever changed |
| `.github/workflows/site_health.yml` | 1st of the month 13:00, or manual | Runs `data/site_health.py` and opens or updates the `Site health: YYYY-MM` issue (label `site-health`); fails on hard failures |
| `.github/workflows/send_note.yml` | manual only | Emails a short note from the hub Gmail account |

Outside this repo:
- The "SCE site health review" Claude routine runs on the 1st at 14:05 UTC, opens at most one facts-only PR (`site-health/YYYY-MM`) and comments findings on the issue. Prompt: `.github/site_health_routine_prompt.md`.
- `sce_monthly.yml` in `nycur-data-website` (1st, 15:30 UTC) sends the single combined monthly email (site health, the review's PR and comment, Search Console data).
- Secrets, by name: `GMAIL_USER`, `GMAIL_APP_PASSWORD` (Connect notifications and `send_note.yml`). The workflows need repo Workflow permissions set to read and write.

### SEO files

`sitemap.xml` (26 URLs), `llms.txt` and the JSON-LD blocks are generated from the data site: run `python3 seo/build_sitemap.py --site sce` there after adding or renaming a page. Never hand-edit `sitemap.xml` or `llms.txt`. Every page needs the head contract (title, description, canonical, og tags); `data/site_health.py` checks it.

## Common tasks

- **Refresh organization data:** replace `data/directory.csv`, run `python3 data/build_affinity.py`, `python3 data/build_changes.py`, `python3 data/update_stats.py`, `python3 data/build_static_snapshots.py`, commit the results. The daily workflow does the same when the CSV is newer than `affinity.json`.
- **Refresh Connect data:** replace `data/connect_submissions.csv`, run `python3 data/build_people.py`.
- **Add an event:** for a hackathon, copy `events/hackathons/civic-tech-build-night/` and follow the HTML-comment checklist at the top of the file; for a demo night, copy `events/demo-nights/december-2026/`. Add a card or panel to the Events hub and the section hub, a row to the homepage Latest list, and regenerate the sitemap. The homepage carries one `div.evt-banner` above the header (styles in `assets/sce.css`) for the next event or the newest piece of news: on Nov 26 2026 it was pointed at the Dec 10 2026 State Capacity Demo Night's Luma page. After an event, remove or replace the banner and turn the event's page, hub panel, Events card and Latest row into past tense. The highlighted event (the homepage "For agencies and sponsors" band and the strip at the top of the Events page) is chosen by hand and does not change when a new event is added.
- **Add a Proof Points tool:** add an entry to `data/proof_points.json` with an `image` (640x360 JPG in `assets/proof-points/`), then run `build_static_snapshots.py` and `update_latest.py`, which sets the homepage tool count.
- **Refresh the rehosted Budget Requests:** `.github/workflows/refresh_budget_requests.yml` does this daily at 10:00 UTC (and from the Actions tab), committing only when the copy changes. By hand: pull `github.com/michaelzoorob/nyc-cb-budget-requests` next to this repo, run `python3 data/rehost_budget_requests.py ../nyc-cb-budget-requests`. It copies the pages, prefixes the app's root links with the rehost path, adds the SEO head and credit line to its map page, and fails if any root link is left.
- **Add a Substack companion prototype:** host it as-is at `community/substack/<post>/` (no chrome injected), add a card to `community/substack/index.html`. Collaborator prototypes arrive through the private work repo's `substack_projects/` folder; confirm the permission line and credits first.
- **Change the header or footer:** edit the strings in `data/sync_chrome.py`, run `python3 data/sync_chrome.py`, then `site_health.py`.
- **Check before pushing:** `python3 data/site_health.py`, and syntax-check inline scripts after JS edits (a `const` that shadows a parameter blanks the whole page, silently):

```bash
node -e "
const fs=require('fs');const html=fs.readFileSync('PATH/index.html','utf8');
[...html.matchAll(/<script(?:\s[^>]*)?>([\s\S]*?)<\/script>/g)].map(m=>m[1]).filter(s=>s.trim()&&!s.includes('cdn.jsdelivr.net'))
.forEach((s,i)=>{try{new Function(s);console.log('script',i,'OK')}catch(e){console.log('script',i,'SYNTAX ERROR:',e.message)}});"
```

- **Push:** `git fetch && git pull` first (collaborators push through the GitHub web UI), stage explicit paths only (`git add <file>`, never `git add .` or `-A`; the folder carries `.DS_Store` and local backup files), then commit and push. Pushes authenticate with a token in the local remote; never write it down or commit it.

## Page behavior worth knowing

- **Organization Directory:** columns are Organization, Segment, Secondary Segments, Description (180 characters), Problem Area, Problem Topic; everything else is in the row detail (closest peers, Connect people, Suggest an edit, "See in network"). Filters: segment, geography, area, topic, Hide sunset organizations. URL state: `q, seg, geo, area, topic, hidesunset, page, org, add`. Suggest an organization and Suggest an edit post to the `sce-connect` Worker (`/directory`) and ask for the submitter's email; the suggestion lands in the CRM's Directory Submissions table for review. The Download CSV button serves `data/directory.csv`.
- **Connect:** a separate dataset from the organizations. The form never holds an Airtable token (one sat in the page until Nov 26 2026 and was removed; anything in page source is public). All three site forms (Connect, the Get involved form on `community/slack/`, and the Directory's Suggest an organization form) post to the `sce-connect` Cloudflare Worker at `https://connect-api.statecapacityecosystem.com` (source in the premium repo, `sce_connect_worker/`), which writes to the CRM's intake tables; the site links to no Airtable form or Google Form. Every Join the Slack link is `/community/slack/` and every Get in touch link is `/community/slack/?contact=1`, which opens the same Get involved form with the Slack box unchecked (`SLACK` and `CONTACT` in `data/sync_chrome.py`); that form posts to `/get-involved`. The Worker matches each submission to a contact in the CRM or creates one, and its field lists must stay in step with the forms' options. `CONNECT_SUBMIT_URL` in `ecosystem/connect/index.html` points at that Worker, which validates the fields and writes one row to the CRM's Connect Submissions table (Status = New) for Henry to review; while that constant is empty the form opens an email to the SCE inbox with the responses filled in. Approved entries reach the site only through `data/connect_submissions.csv`, which Henry uploads. A blank Contact cell means Facilitated: the row shows a "Request intro" link (mailto plus clipboard). Contact cells must be a bare email or URL. URL state: `q, role, area, topic, offering, page, entry, add`.
- **Affinity Map:** D3 force graph. Mutual edges solid, one-way edges at 45% opacity, sunset nodes hollow. Controls: search, weight slider (default 25th percentile), segment chips, geography, area, topic, cross-segment only, hide sunset, Organizations or Funders view, path finder, neighborhood and 2-hop views. Clicking an edge explains the four component scores. URL state: `q, w, seg, geo, area, topic, cross, hidesunset, view, ego, hops, sel`.
- **Methodology:** describes only the current method. Any change to the score, weights, edge selection or map goes into this page in the same commit. `update_stats.py` patches two sentences here ("Approximately N of M organizations ..." and "N nodes and M edges, with a maximum edge score of X and a median of Y"); keep their shape. No links to Claude conversations.
- **Proof Points:** gallery from `data/proof_points.json`, filters via `?source=` and `?area=`.
- **Playbooks:** two sections, "Playbooks: run it yourself" and "Partner with us"; agency links point to `/community/playbooks/#partner`.

## Design tokens

SCE has its own brand, separate from NYCuriosity. Since Oct 15 2026 the whole site follows Henry Grunzweig's homepage redesign ("SCE Homepage v2" design canvas). The system lives in **`assets/sce.css`**, linked last in every chrome page head, so it overrides each page's own `:root` tokens:

- **Type:** one family, Carlito (the metric twin of Calibri), 18px root and body, line height 1.5. No Inter, no Roboto Mono.
- **Color:** cream ground `#F4EFE4`; white bands `#FFFFFF` with `#DDD8CC` hairlines; charcoal `#1A1918` for text and dark bands; gold `#D4A853` is the action color (primary buttons, label bars, the final call-to-action band); dark bronze `#6E4E1E` for labels and icons; muted text `#4A4740`. Legacy names (`--blue`, `--orange`) now resolve to bronze.
- **Sections:** every section opens with a 40x4px gold bar and an uppercase bronze label (`.kicker`, `.section-label`, `.hero-eyebrow`), then a headline that is a complete sentence stating the takeaway. Bands alternate cream, white and charcoal; the page ends on a gold band before the footer when it has a closing call to action.
- **Buttons:** 48-52px tall, 6px radius. Gold fill (`.btn-primary`) for the one primary action in a block; 2px ink outline (`.btn-outline`, `.sce-btn` and every legacy action-link class) for the rest; `.btn-dark` on gold bands.
- **Homepage hero (Tal, Oct 18 2026):** headline `clamp(30px, 3.4vw, 46px)`, lede `clamp(17px, 1.5vw, 19px)`, the three "We…" lines `clamp(16px, 1.4vw, 18px)`, all spanning the full 1200px wrap (no narrower max-width); set in the homepage's own `home-css` block.
- **Every page, wide text and tight spacing (Tal, Oct 27 2026):** inner-page heroes follow the homepage: h1 `clamp(30px, 3.6vw, 48px)`, lede `clamp(17px, 1.5vw, 19px)`, no max-width on heroes, ledes, section notes or `h2.h-section`; bands 64/56px, hero 24px top, main 16/56px. All in the last block of `assets/sce.css`; form and modal widths keep their caps. Directory, Connect and Affinity Map put the gold primary action and the sibling-page buttons in one `.hero-ctas` row (no "Also explore" strip). Connect shows each contact as a "Reach out" link with the full address in its tooltip.
- **Cards:** white, 1px hairline, 10-12px radius, lift shadow on hover only. No colored left rails.
- **Header and footer:** light cream header with the network-node mark, four nav items with dropdowns, one dark "Join the Slack" button; dark footer with the tagline "Connecting the people making government work better." Both are generated by `data/sync_chrome.py`.

Segment colors encode data and are not rethemed. The map lives in `SEGMENT_COLORS` in `ecosystem/affinity-map/index.html` and `ecosystem/organizations/index.html`, in `data/build_static_snapshots.py`, and as inline dots on the Methodology page; change all four together: Research `#2563eb`, Government `#0891b2`, Philanthropy `#dc2626`, Fellowships `#d97706`, Community `#7c3aed`, GovTech `#16a34a`, Advocacy `#db2777`, Digital Services & Consulting `#0d9488`, Investor `#9333ea`, Capacity Building `#ca8a04`, Ecosystems `#65a30d`.

## Rules that govern the site

1. **Copy:** no em dashes or double hyphens in prose, no "not just X, it's Y" framing, no weasel words. The owner writes new prose; automated reviews report copy problems and fix facts only (dates, counts, links).
2. **Names:** Henry Grunzweig (no "e" between z and w). The database is credited to "the SCE team", never to Henry personally. Visitors read "organizations", never "org" or "orgs"; "Org Name" stays as the sheet's column label.
3. **Weights** stay 0.40 / 0.30 / 0.15 / 0.15 with no primary-segment boost. Change them only on Tal's request, with the Methodology page updated in the same commit.
4. **No filters** for Funding Model or Named Funder on the directory (inconsistent source data, clutter). Funder text is still searchable.
5. **No links to Claude conversations** anywhere on the public site.
6. **Do not invent URLs** (Slack, Community, event pages). Use `.pending` styling for a placeholder card until the real URL exists.
7. **Rehosted projects** (TIDELINE, Hearts & Minds, Budget Requests) only with the builders' written permission, credited on the rehosted page and the event card, linked back to the source repo.
8. **No Support or Buy Me a Coffee button** in subpage headers.
9. **Substack target** is always the SCE publication, never NYCuriosity.
10. **Terminology:** the page is "Organization Directory"; the feature keeps the proper noun "Connect" ("Add Yourself to Connect"). Connect uses neutral words ("entry", "Name"), never "person" or "practitioners".
11. **Links as buttons:** standalone links use `class="sce-btn"` (or `.btn-primary` / `.btn-outline` on new markup); a card with exactly one link becomes clickable as a whole through the `:has` rule in `assets/sce.css` (add a new card class there).
12. **Hosted prototypes** (tideline, hearts-and-minds, budget-requests, grocery, the Mamdani prototypes) are served as-is with no chrome injected.
13. **Rounded counts in copy** (Henry, Dec 9 2026): "N+ organizations" and "N+ people and opportunities" are the live counts rounded DOWN to the nearest 5 (341 → "340+", 68 → "65+"), so copy stays true between refreshes. `update_stats.py` patches every such string on every chrome page (the refresh workflow runs it when either CSV changes and stages all modified pages), `sync_chrome.py` derives the nav dropdown text, and `site_health.py` flags any stale one. Exact figures stay where they are measurements: Methodology statistics, the tables' "Showing x of y", segment bars.
14. **Dated backup CSVs** in `data/` are local working files; the tracked source is `directory.csv`.
15. **Design system and chrome (decision #30, Oct 15 2026):** follow `assets/sce.css` and the homepage. Never paste page-level fonts, colors, header or footer markup; extend `sce.css`. The header and footer come only from `data/sync_chrome.py` (edit its strings, run it, then `site_health.py` checks parity). Mission and vision match the homepage word for word: mission "Connect the people working to improve government. Help them build tools government can use."; vision "A government with the technology and talent to deliver for the people it serves."
16. **Copy register:** the homepage is the model. Short plain sentences in the "we" voice, who it is for and what they get, real numbers, headlines as complete sentences. Name the audience the way the homepage does (public servants, technologists, researchers, funders).

## Ideas not built

- A documented-relationships layer (explicit partnerships) over the inferred affinity edges.
- A curated Funders column in Henry's sheet to replace regex extraction (about a quarter of organizations have a detected funder; the Methodology page gives the current figure).
- Query-side embeddings for search (a transformers.js model of about 23 MB loaded on the first search).
- Tap-to-select with a slide-up panel for the map on phones.

## External pointers

- Source Airtable (Henry's curation): https://airtable.com/appo3EaOAi7JjI2VZ/shrAswoPpY3sbZIY7/tblcsGZwPK5O5TXjb/viwQZffbnIJ8f4zjT
- Site repo: https://github.com/TalR24/statecapacityecosystem
- Monthly health process: `.github/SITE_HEALTH.md`

## Glossary

- **Affinity:** composite score 0 to 1 for how alike two organizations are. An inference from public descriptions, not a documented relationship.
- **TF-IDF:** term frequency times inverse document frequency; rare distinctive words weigh more than common ones. Used for browser search.
- **Jaccard:** intersection over union of two sets; used for topics, funders and segments.
- **Problem Area / Problem Topic:** 7 coarse buckets and 36 fine tags; Topic maps to `problem_statements` in the JSON.
- **Sunset:** the internal status code for Closed (description starts with `Defunct (`); kept in the data, hollow on the map, hideable. **Paused** is the second non-active status.
- **Mutual edge:** each organization is in the other's top six.
