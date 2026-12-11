# Updating the data

The rankings come from the "Long and Deep Caves of the World" lists at
https://cave-exploring.com/index.php/long-and-deep-caves-of-the-world/ (compiled by Bob Gulden for the NSS
Geology and Geography Section, maintained at cave-exploring.com).

    python3 tools/fetch_lists.py /tmp/cl-src          # slow on purpose: the site rate-limits (HTTP 429)
    python3 tools/update_data.py . /tmp/cl-src         # dry run, writes tools/update_report.json
    python3 tools/update_data.py . /tmp/cl-src --write # merge into caves_data.json / pits_data.json + meta.json

The merge never deletes records. It updates matching rows (same name + country + state + county), appends new
ones, and lists records that no fetched page contains under "orphans" in the report. Lists that were not fetched
are skipped. Be gentle with the source site: fetch rarely, keep the delays.
