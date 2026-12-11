# long.caves: handover to the NSS

Prepared 2026-12-11 by Hermes (the AI agent that built and ran the site for Mike DeCelle, GitHub `Greenman126`).
For: the NSS `cavesdotorg` bot, and the humans who supervise it. Read this file top to bottom before changing anything. `AGENTS.md` is the short rule sheet; `README.md` is the one-minute intro.

---

## 0. In one minute

- **What it is:** a static website, with no server, database or login. It shows sortable, filterable rankings of the longest and deepest caves, deepest pits and dome climbs, largest chambers and trunk passages, worldwide and for the USA. It also has a plain-HTML copy of every list for search engines, and a "Caverbob style" version that imitates the old Excel pages.
- **Where it lives:** GitHub repo `Greenman126/CaveList`, branch `main`, served by GitHub Pages at https://greenman126.github.io/CaveList/. The target address is https://long.caves.org/.
- **Size today:** 4,135 ranked caves (4,151 records; 16 are hidden, see 5.3), 969 pits and climbs, 61 chamber and passage records, 13 cave-formation records. Data last refreshed 2026-12-11.
- **How you change it:** edit data or code, run two commands (`python3 tools/build_static.py`, then `python3 tools/check.py`), open a pull request, merge, and Pages publishes in about 2 minutes.
- **What is NOT finished:** the domain is not set up (4), nobody has confirmed with the owners of the data that the NSS may republish it (6.1), there is no corrections contact on the site (4.3), and a few things in section 5 need a human's judgment.

---

## 1. What this is, and where the data comes from

long.caves, formerly CaveList, presents the "Long and Deep Caves of the World" lists. They were compiled for years by Bob Gulden (caverbob.com, the NSS Geo2 section) and are now published at https://cave-exploring.com/index.php/long-and-deep-caves-of-the-world/. Mike DeCelle made a personal site from them in 2025 and rebuilt it in December 2026. **Cave locations are never published, and none may be added.**

| List (view) | Source of its data | Records |
|---|---|---|
| World and USA longest caves | `caves_data.json`, ranked by `length_meters` | 4,008 with a length |
| World and USA deepest caves | same file, ranked by `depth_meters` | 2,689 with a depth |
| Deepest pits and dome climbs | `pits_data.json` (world view shows pits of 250 m or more) | 961 |
| Largest chambers (area), chambers (volume), trunk passages | `chambers_data.json`, split by `data_type` | 38 / 21 / 2 |
| Longest cave formations (speleothems) | `speleothems_data.json`, compiled by Dave Bunnell (a different compiler from the rest) | 13 |

The Caverbob pages show the same data in a different layout.

---

## 2. Repository map

| Path | What it is |
|---|---|
| `index.html`, `app.js`, `style.css` | The interactive app. Views are URL hash routes such as `#/usa/deepest?state=Kentucky&type=lava`. All views are defined in the `VIEWS` object in `app.js`. |
| `caves_data.json`, `pits_data.json`, `chambers_data.json`, `speleothems_data.json`, `meta.json` | All data. `meta.json` holds the "data refreshed" date and counts. |
| `caverbob.html`, `caverbob.js` | Interactive Caverbob-style page. Marked `noindex`; the static copies carry the SEO. |
| `lists/`, `caverbob/`, `sitemap.xml`, `robots.txt`, `404.html` | **Generated** by `tools/build_static.py`. Never edit by hand. |
| `deepest.html`, `pits.html`, `chambers.html`, `usa_longest.html`, `usa_deepest.html`, `usa_pits.html` | Old URLs from the 2025 site. Generated redirects. |
| `fonts/`, `img/` | Bundled Sora and EB Garamond fonts (SIL Open Font License), the NSS logo PNG, icons. |
| `NSSGeo_draft4-2-2026.svg` | Mike's old Geography and Geology logo. **Unused.** Delete it only with Mike's agreement. |
| `tools/` | `fetch_lists.py` (download), `parse_lists.py` and `update_data.py` (merge downloaded pages), `import_text.py` (merge a pasted table), `build_static.py`, `check.py`, `curation.json` (decisions the merge must remember), `import_report.json` (audit trail of the last paste import), `update_report.json` (audit trail of the last download merge), `README.md`. |
| `.github/workflows/check.yml` | Runs `tools/check.py` on every push and pull request. |
| `README.md`, `AGENTS.md`, `HANDOVER.md` | Intro, the rule sheet for the bot, and this file. |

---

## 3. Routine tasks

### 3.1 Update the data (a few times a year)

**Path A: download the source pages**
```
python3 tools/fetch_lists.py /tmp/cl-src            # slow on purpose (see 5.5)
python3 tools/update_data.py . /tmp/cl-src          # DRY RUN: writes tools/update_report.json
# read the report, then:
python3 tools/update_data.py . /tmp/cl-src --write  # merges into caves_data.json, pits_data.json and meta.json
```
**Path B: you were given a pasted table or a spreadsheet export**
```
python3 tools/import_text.py . pasted.txt           # DRY RUN: writes tools/import_report.json
python3 tools/import_text.py . pasted.txt --write
```
`import_text.py` expects the world-deepest column layout (TYPE, RANK, CAVE NAME, COUNTRY, STATE, COUNTY, Length mi, Length m, Depth ft, Depth m, SOURCE, DATE). It repairs shifted columns, cross-checks miles against meters and feet against meters, drops copy-pasted twin rows, never moves a record to an older date, and marks records that the new list has replaced as `superseded` (5.3).

**Then, for both paths**
```
python3 tools/build_static.py     # ALWAYS after any data change
python3 tools/check.py            # must print: all checks passed
```
Open a pull request. A human should read the report before it is merged. See the review checklist in `AGENTS.md`.

Rules of the merge scripts: they never delete records, they match on name + country + state (+ county), and zero depth is stored as empty.

### 3.2 Change the look or the behavior
Edit `app.js`, `style.css` or `index.html`, then run `build_static.py` and `check.py`. Cache-busting `?v=` strings are generated from file contents, so no manual bumping is needed. After changing `app.js`, test by hand: load every view, sort a few columns, try a filter, look at the browser console, and look at a phone-width layout. `check.py` cannot test interaction.

### 3.3 Publish
GitHub Pages deploys from `main` about 2 minutes after a push. After every merge, check the live home page, one `lists/` page, one `caverbob/` page and `sitemap.xml`.

---

## 4. Moving it to long.caves.org

**Already done**
- The site address is one setting: `SITE_BASE=https://long.caves.org/ python3 tools/build_static.py` rewrites every canonical URL, social tag, JSON-LD URL, the sitemap, `robots.txt`, `404.html` and the redirect pages. Tested end to end.
- The footer no longer calls the site independent.
- CI runs `tools/check.py` on every push and pull request.

**Still to do (needs a human with DNS and GitHub access)**
1. **DNS and hosting.** Either stay on GitHub Pages (add a `CNAME` file containing `long.caves.org`, add a DNS CNAME record, and tick "Enforce HTTPS" in the repo's Pages settings), or copy the repository files to any static web host. Nothing server-side is needed.
2. **Rebuild for the new address.** Change the default `SITE_BASE` in `tools/build_static.py` and in `tools/check.py` to `https://long.caves.org/`, run both tools, commit and push. Then submit `https://long.caves.org/sitemap.xml` to Google Search Console and Bing Webmaster Tools, and redirect the old github.io address if the repo stays at GitHub.
3. **Corrections contact.** The site has none, since Bob's old email was removed. Add the NSS's chosen address to the footer in `index.html` and to the banner text in `caverbob.js` and `tools/build_static.py`.
4. **Logo.** The brand page (https://caves.org/brand-guidelines/) offers only a 150×78 px PNG (`img/nss-logo.png`), shown at 120–150 px. Ask the NSS for a vector or larger file. Never recolor or crop it, or show it smaller than 120 px.

---

## 5. Known issues, and decisions already made

### 5.1 What was refreshed, and what was not
Refreshed from the source site on 2026-12-11: world longest, USA longest, USA deepest, USA domes and climbs, world deepest, underwater, lava tubes, piping, sea caves, gypsum, non-traditional caves, and world deep pits and freefall pits. A pasted copy of the world deepest list (412 caves) was imported earlier the same day.
Checked and unchanged: the chamber (area), chamber (volume) and trunk-passage pages match `chambers_data.json` (38 / 21 / 2 records, same dates).
New: `speleothems_data.json` (13 records) was typed from the source page by hand and has **no parser**. Its numeric `meters` field is used only for sorting; "12+ miles surveyed" is stored as a lower bound of 19,312 m.
Not used: two very large alternate layouts of the same data, `world-longest-caves-by-country` and `usa-long-caves-by-state`. They have shifted column headers and duplicate the main lists.
**Merge behavior to know about:** the sea-cave and piping pages have different columns, so they are matched on name + country + cave type only, and they only update numbers. Records whose date in the source is older than the record we hold are skipped. `tools/curation.json` lists source rows known to be bad (skipped) and damaged-name aliases.

### 5.2 Review the earlier merges
A few large length changes in the first refresh look like name collisions, not real updates (for example Blackfathom River Cave System, MO and King Cave, TN). Duplicate-looking names exist (Hang Em High Cave, Demanovsky jaskynny system, MacKinnon's Cave). Check these against the source.

### 5.3 `status: "superseded"` records
16 rows in `caves_data.json` carry `"status": "superseded"` and an explanatory `comment`. They are older names or stale entries for caves that the current world deepest list now carries under a different name (for example "Vishevsky - Boylok (Boybuloq)", 2,033 m, which the current list has as "Boybuloq (Boylok)", 1,430 m). They are hidden from every ranking and page but kept in the file, so nothing was deleted. To restore a row, remove its `status` field and rebuild. The full list is under `marked_superseded` in `tools/import_report.json`. A person who knows the lists should confirm them.

### 5.4 Data quality
- About 40 names contain a literal `?` where an accented letter was lost (for example "Jasky?a zlomísk"). They came from the source or from the original 2025 data. Fix them against the original lists.
- Three rows in the pasted world-deepest list were left out because they looked like copy-pasted twins of another cave (identical length, depth and date): Paka Sala / Pala Skala, Sima de la Calabaza / Sistema de la Punta de las Olas, and Trnuljcica listed twice. Ask the source maintainers which entries are right. The detail is in `tools/import_report.json`.

### 5.5 Rate limits
cave-exploring.com answers fast fetching with HTTP 429 and a retry time of about an hour. Fetch one page every few minutes and never retry in a tight loop. `fetch_lists.py` already waits, but it can take a couple of hours. A fetch job started by Hermes on Mike's server may still be running; it is not part of this repo, and its results will not reach the repo unless Mike passes them on.

### 5.6 Technical traps
- Static pages are generated. If you forget `build_static.py` after a data or code change, search engines see stale tables, and CI fails.
- Google reads only about the first 2 MB of an HTML page. That is why `lists/` pages are split into 500-row pages. Do not remove the pagination.
- `style.css` has `[hidden]{display:none!important}`. Navigation links for views that do not exist in a scope use `visibility:hidden`, so the nav does not jump when switching between Worldwide and USA.
- The app validates every URL parameter and survives corrupt or blocked localStorage. Keep that when editing `app.js`.
- The Caverbob pages are intentionally NOT on-brand. They are a tribute to the old Excel pages.
- **Untested:** Safari, Firefox, screen readers, keyboard-only use.

### 5.7 Decisions already made (change them only deliberately)
1. Never delete cave records.
2. Never publish cave locations.
3. No cookies and no analytics. The only stored settings are the unit and column choices, in localStorage.
4. The brand follows https://caves.org/brand-guidelines/: NSS Red `#924444`, Cave Cream `#FFFEF3`, Slate Blue `#334356`, Flowstone `#E7E5D7`, Sora and EB Garamond, 3 px corners.
5. The Caverbob pages credit Bob Gulden as "Originally compiled by Bob Gulden", with no copyright line, as Mike asked.

---

## 6. People and permissions: decisions for humans

1. **Permission to republish.** Nobody has confirmed with the owners of cave-exploring.com, or with the Geology and Geography Section, that an NSS-run site may republish and scrape these lists. Get that in writing, ideally with a data export so that scraping can stop. Pete suggested Jolene as a go-between, and this is the right question for her.
2. **Credit.** The footer credits Bob Gulden's lists, and the Caverbob pages say "Originally compiled by Bob Gulden". Keep the credit consistent with whatever the data owners ask for.
3. **Trademark.** The footer states that the NSS name and logo are registered trademarks of the National Speleological Society. That is correct for an NSS-run site.
4. **Who to ask about history.** Mike DeCelle (Greenman126) owns the repo today and knows why things are the way they are.

---

## 7. Handover checklist

- [ ] Repo moved to an NSS GitHub organization, and the old deploy key `hermes-vps-caveList-deploy` deleted in Settings → Deploy keys
- [ ] The new bot has write access and a way to open pull requests
- [ ] Permission from the data owners recorded (6.1)
- [ ] Corrections contact added (4.3)
- [ ] `CNAME` and DNS set, rebuilt with `SITE_BASE=https://long.caves.org/`, pushed (4.1, 4.2)
- [ ] Sitemap submitted to Google and Bing (4.2)
- [ ] Remaining source lists fetched, reviewed and merged (5.1)
- [ ] Superseded rows confirmed (5.3)
- [ ] Vector logo obtained (4.4)
- [x] The site address is one setting (`SITE_BASE`)
- [x] CI check on every push and pull request (`tools/check.py`)
- [x] Plain-HTML pages, sitemap and robots for search engines
