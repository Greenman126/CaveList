# long.caves: handover notes for the NSS (cavesdotorg bot)

Written 2026-12-11 by Hermes, the bot that built and ran the site for Mike DeCelle (GitHub: Greenman126).
Audience: the bot or person who will run long.caves on long.caves.org. Read it top to bottom before changing anything.

## 1. What this is

long.caves (formerly CaveList) is a **static website**: no server, database, login or build service.
It presents sortable and filterable rankings of the longest and deepest caves, deepest pits and dome climbs, largest chambers and trunk passages, worldwide and for the USA.

- Repo: `Greenman126/CaveList`, default branch `main`. It is a personal repo and should move to an NSS GitHub organization.
- Current host: GitHub Pages, https://greenman126.github.io/CaveList/ (serves `main`, root folder).
- Target: https://long.caves.org/
- Data lineage: the lists published at https://cave-exploring.com/index.php/long-and-deep-caves-of-the-world/, originally compiled by Bob Gulden (caverbob.com, NSS Geo2 Long & Deep Caves). Cave locations are **never** published and must not be added.

## 2. Repository map

| Path | What it is |
|---|---|
| `index.html`, `app.js`, `style.css` | The interactive app. Views are hash routes like `#/usa/deepest?state=Kentucky&type=lava`. Views are defined in `VIEWS` in `app.js`. |
| `caves_data.json`, `pits_data.json`, `chambers_data.json`, `meta.json` | All data. `meta.json` holds the "data refreshed" date and counts. |
| `caverbob.html`, `caverbob.js` | Interactive "Caverbob style" page (an Excel-look tribute). Marked `noindex`. |
| `lists/`, `caverbob/`, `sitemap.xml`, `robots.txt`, `404.html` | **Generated** by `tools/build_static.py`. Do not edit by hand. |
| `deepest.html`, `pits.html`, `chambers.html`, `usa_*.html` | Old URLs kept as redirects. |
| `fonts/`, `img/` | Bundled Sora and EB Garamond fonts, NSS logo PNG, icons. |
| `tools/` | `fetch_lists.py`, `parse_lists.py`, `update_data.py`, `import_text.py` (merge a pasted table), `build_static.py`, `check.py`, `README.md`. |
| `README.md`, `AGENTS.md` | Short intro and the working rules for the bot. |

Chambers, volume and Trunk records all live in `chambers_data.json`, split by the `data_type` field (`Chamber (Area Rank)`, `Chamber (Volume Rank)`, `Trunk`).

## 3. Routine tasks

### Refresh the data (a few times a year)
```
python3 tools/fetch_lists.py /tmp/cl-src            # slow on purpose, see section 5
python3 tools/update_data.py . /tmp/cl-src          # DRY RUN, writes tools/update_report.json
# review the report, then:
python3 tools/update_data.py . /tmp/cl-src --write  # merges into caves_data.json / pits_data.json / meta.json
python3 tools/build_static.py                       # ALWAYS re-run after any data change
python3 tools/check.py                              # must say: all checks passed
```
Open a pull request with the result, and merge it after a human has looked at the report.

Rules of the merge script:
- It **never deletes** records. Records no fetched page contains are listed as `orphans` in the report.
- A record matches on name + country + state + county.
- Zero depth is stored as empty.

### Change the look or behavior
Edit `app.js` or `style.css`. Bump the `?v=` cache-bust strings in `index.html` when you do. Then run `build_static.py`, because it re-injects content into `index.html`.

### Deploy
GitHub Pages deploys from `main` within about 2 minutes of a push. Check the live site after every merge (home page, a `lists/` page, a `caverbob/` page, `sitemap.xml`).

## 4. Moving it to long.caves.org

Already done:
- **The site address is one setting.** `SITE_BASE=https://long.caves.org/ python3 tools/build_static.py` rewrites every canonical URL, social tag, JSON-LD URL, the sitemap, `robots.txt`, `404.html` and the old redirect pages. Verified end to end. Change the default in `tools/build_static.py` (and in `tools/check.py`'s `SITE_BASE`) once the domain is live.
- Footer wording no longer calls the site "independent".
- A GitHub Action (`.github/workflows/check.yml`) runs `tools/check.py` on every push and pull request.

Still to do (needs a human or DNS access):
1. **DNS and hosting.** Either keep GitHub Pages and add a `CNAME` file containing `long.caves.org` (plus a CNAME DNS record and "Enforce HTTPS" in the repo's Pages settings), or copy the repo contents to any static web host. Nothing server-side is needed.
2. **After the domain is live:** rebuild with `SITE_BASE=https://long.caves.org/`, commit, push, then submit `https://long.caves.org/sitemap.xml` to Google Search Console and Bing Webmaster Tools. Redirect the old github.io address if the repo stays at GitHub.
3. **Corrections contact.** The site has none. Bob's old email was removed. Add the NSS's chosen address to the footer in `index.html` and to the Caverbob banner text in `caverbob.js` and `tools/build_static.py`.
4. **Logo.** The brand page offers only a 150×78 px PNG (`img/nss-logo.png`), shown at 120–150 px. Ask NSS for a vector or larger file. `NSSGeo_draft4-2-2026.svg` in the repo root is Mike's old Geography and Geology logo; it is no longer used and can be deleted once he agrees.

## 5. Known issues and gotchas

- **The source site rate-limits hard.** cave-exploring.com returns HTTP 429 with a retry time of about an hour if you fetch quickly. Fetch one page every few minutes, and never retry in a tight loop. `fetch_lists.py` already waits, but be patient.
- **Data state (2026-12-11).** Refreshed from source: world longest, USA longest, USA deepest, USA domes and climbs, and a pasted copy of the world deepest list (412 caves, imported with `tools/import_text.py`; the audit trail is `tools/import_report.json`). **Not refreshed** and still on older data: underwater, lava tubes, piping, sea caves, gypsum, non-traditional caves, world deep pits, freefall pits.
- **`status: "superseded"` records.** 16 rows in `caves_data.json` carry `"status": "superseded"` and an explanatory `comment`. They are older names or stale entries for caves that the current world deepest list now lists under another name (e.g. "Vishevsky - Boylok (Boybuloq)", 2,033 m, which the current list has as "Boybuloq (Boylok)", 1,430 m). They are hidden from every ranking and page but kept in the file, so nothing was deleted. To restore one, remove its `status` field and rebuild. The full list is `marked_superseded` in `tools/import_report.json`. A human should confirm them.
- **Records with a literal `?` in the name** (about 40, e.g. "Jasky?a zlomísk") came from copy/paste or encoding damage in the source or in the original 2025 data. They should be fixed against the original lists. Clean names are matched against damaged ones when importing.
- **Rows rejected on import** (see `tools/import_report.json`): three rows in the world-deepest paste were copy-pasted twins of another cave (identical length, depth and date: Paka Sala / Pala Skala, Sima de la Calabaza / Sistema de la Punta de las Olas, Trnuljcica twice). They were not added; ask the source maintainers which is right.
- **Chambers data is not refreshed by the scripts.** The chamber/volume/passage source pages have no parser. `chambers_data.json` was hand-maintained. The same goes for the **speleothems** list ("Longest Cave Formations"), which was never in the repo and has no view or parser yet.
- **Suspicious merge results to review.** A few length changes look like name collisions, not real updates. Examples: Blackfathom River Cave System (MO), King Cave (TN). Duplicate-looking names exist (Hang Em High Cave, Demanovsky jaskynny system, MacKinnon's Cave). Check the dry-run report before merging any data.
- **Static pages are generated files.** Forgetting `build_static.py` after a data change leaves search engines with stale tables.
- **Google reads about 2 MB of HTML per page.** That is why `lists/` pages are split into 500-row pages. Do not remove the pagination.
- **Layout traps** (found by testing):
  - `style.css` has `[hidden]{display:none!important}`.
  - Nav links for views that do not exist in a scope use `visibility:hidden`, so the nav does not jump when switching Worldwide and USA.
  - The interactive app validates every URL parameter and survives corrupt or blocked localStorage. Keep that when editing `app.js`.
- **Untested:** Safari, Firefox, screen readers and keyboard-only use.
- **Checks:** `python3 tools/check.py` validates the data files, regenerates the static pages and fails if they changed, resolves every internal link and sitemap URL, and syntax-checks the scripts. It does not test the interactive behavior: still load all views, sort a few columns, check the browser console and a phone-width layout by hand after changing `app.js`.

## 6. Data, licensing and politics: needs human decisions

1. **Permission to republish.** Nobody has confirmed with the owners of cave-exploring.com (or the Geology and Geography Section) that an NSS-run site may republish and scrape these lists. Get that in writing, ideally with a data export so scraping is no longer needed. Jolene was offered by Pete as a go-between; this is the right question for her.
2. **Credit.** The site credits Bob Gulden's lists in the footer. The Caverbob pages say "Originally compiled by Bob Gulden". Keep the credit consistent with whatever the data owners ask for.
3. **Trademark.** The NSS name and logo footer note is correct for an NSS-run site.
4. **Privacy.** The site sets no cookies and has no analytics. It stores two preferences in localStorage (units and columns). It publishes no cave coordinates.

## 7. Handover checklist

- [ ] Repo moved to an NSS GitHub org, and the old deploy key (`hermes-vps-caveList-deploy`) deleted from the repo settings
- [ ] New bot has write access and a documented way to create pull requests
- [x] Base URL is one setting (`SITE_BASE`)
- [ ] `CNAME` plus DNS set, rebuilt with `SITE_BASE=https://long.caves.org/`, pushed
- [ ] Corrections contact added to the footer
- [ ] Permission from the data owners recorded
- [ ] Remaining source pages fetched, reviewed and merged
- [ ] Sitemap submitted to search engines
- [x] GitHub Action runs `tools/check.py` on every push and pull request
