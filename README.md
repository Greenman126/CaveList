# long.caves

Interactive rankings of the longest and deepest caves in the world and the USA, plus deepest pits, largest chambers and trunk passages.
A static website (no server, no build service). Live: https://greenman126.github.io/CaveList/ (moving to https://long.caves.org/).

- Run it locally: `python3 -m http.server 8000` in this folder, then open http://localhost:8000/
- Check everything before pushing: `python3 tools/check.py`
- Update the data and rebuild the plain-HTML/SEO pages: see **HANDOVER.md** (start here) and `tools/README.md`.
- Instructions for the bot or person maintaining it: **AGENTS.md**.

Data: the Long and Deep Caves of the World lists (https://cave-exploring.com/index.php/long-and-deep-caves-of-the-world/), originally compiled by Bob Gulden. Cave locations are never published.
