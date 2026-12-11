# AGENTS.md: rules for the bot (or person) running long.caves

Read HANDOVER.md first. This file is the short version of the rules.

## Golden rules
1. **Never delete cave records.** Merges only update or add. Records that a current list no longer contains are reported and may be marked `"status": "superseded"` (hidden from rankings, kept in the file). Do not remove them.
2. **Never publish cave locations** (coordinates, entrance descriptions, directions). The data has none; keep it that way.
3. **After ANY change to a data file, `app.js`, `style.css` or `index.html`, run:**
   ```
   python3 tools/build_static.py     # regenerates lists/, caverbob/, sitemap.xml, robots.txt, 404.html and the head of index.html
   python3 tools/check.py            # must print "all checks passed"
   ```
   CI (`.github/workflows/check.yml`) runs the same check and fails if generated pages are stale.
4. **Change the site address in one place:** `SITE_BASE`, e.g. `SITE_BASE=https://long.caves.org/ python3 tools/build_static.py`.
   Keep the default in `tools/build_static.py` and the `SITE_BASE` env in `tools/check.py` in sync with the live address.
5. Work on a branch and open a pull request. Do not push straight to `main` unless a human says so.
6. Be gentle with cave-exploring.com: it blocks (HTTP 429, about 1 hour) if fetched quickly. One page every few minutes, never retry in a tight loop.
7. Review every data diff. Look for implausible jumps (e.g. a length that changes by more than 50 %), duplicate caves, and `?` characters that replaced accented letters.

## Where things are
- App: `index.html`, `app.js` (views in `VIEWS`), `style.css` (NSS brand colors in `:root`), `fonts/`, `img/`.
- Data: `caves_data.json`, `pits_data.json`, `chambers_data.json`, `meta.json`.
- Tools: `tools/fetch_lists.py` (download), `tools/update_data.py` (merge downloaded HTML; honors `tools/curation.json`), `tools/import_text.py` (merge a pasted text table), `tools/build_static.py`, `tools/check.py`.
- Generated (do not edit by hand): `lists/`, `caverbob/`, `sitemap.xml`, `robots.txt`, `404.html`, the old redirect pages (`deepest.html`, `pits.html`, `chambers.html`, `usa_*.html`), and the canonical/social tags in `index.html` and `caverbob.html`.

## Adding data from a pasted table
```
python3 tools/import_text.py . pasted.txt          # dry run, writes tools/import_report.json
# read the report: duplicates, repaired rows, rows skipped because the existing record is newer
python3 tools/import_text.py . pasted.txt --write
python3 tools/build_static.py && python3 tools/check.py
```
The importer cross-checks miles against meters and feet against meters, repairs shifted columns, drops copy-pasted twin rows, and never moves a record to an older date.

## Brand
The site follows https://caves.org/brand-guidelines/: NSS Red #924444, Cave Cream #FFFEF3, Slate Blue #334356, Flowstone #E7E5D7, Sora and EB Garamond, 3 px corners, logo at least 120 px wide and never recolored or cropped.
The Caverbob-style pages are intentionally NOT on-brand (a tribute to the original Excel pages).
