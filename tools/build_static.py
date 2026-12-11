#!/usr/bin/env python3
"""Pre-render long.caves as plain HTML so search engines (and no-JS readers) get real tables.

    python3 tools/build_static.py          # run from the repo root after updating the data

Writes:
  lists/*.html       modern-style pages, one per ranking, plus one per US state for longest/deepest
  caverbob/*.html    Caverbob-style pages (plain Excel-like tables), one per list
  sitemap.xml, robots.txt
Nothing here needs JavaScript. The interactive app (index.html) is untouched.
"""
import json, os, re, html, datetime, shutil, sys, hashlib
from urllib.parse import urlparse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = os.environ.get('SITE_BASE', 'https://greenman126.github.io/CaveList/')
if not BASE.endswith('/'):
    BASE += '/'
PATH = urlparse(BASE).path or '/'


def asset_v(name):
    """Cache-busting version for an asset = hash of its content, so browsers never keep a stale style.css/app.js."""
    return hashlib.md5(open(os.path.join(ROOT, name), 'rb').read()).hexdigest()[:8]


CSS_V = asset_v('style.css')      # '/CaveList/' on GitHub Pages, '/' on a custom domain
MI, FT = 0.000621371, 3.28084
MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
TYPE = {'lava': 'Lava', 'underwater': 'Underwater', 'gypsum': 'Gypsum', 'sea': 'Sea', 'salt': 'Salt', 'ice': 'Ice', 'piping': 'Piping',
        'talus': 'Talus', 'chalk_tufa': 'Chalk/Tufa', 'sandstone_quartzite': 'Sandstone/Quartzite', 'conglomerate_schist': 'Conglomerate/Schist'}
e = lambda s: html.escape(str(s if s is not None else ''), quote=True)
isusa = lambda c: c in ('USA', 'United States')


def num(v):
    try:
        n = float(v)
        return n if n else None
    except (TypeError, ValueError):
        return None


def load(name):
    return json.load(open(os.path.join(ROOT, name), encoding='utf-8'))['data']


caves, pits, chambers = load('caves_data.json'), load('pits_data.json'), load('chambers_data.json')
spel_doc = json.load(open(os.path.join(ROOT, 'speleothems_data.json'), encoding='utf-8'))
SPEL = spel_doc['data']
caves = [r for r in caves if r.get('status') != 'superseded']   # renamed/stale rows stay in the file but are never ranked
meta = {}
try:
    meta = json.load(open(os.path.join(ROOT, 'meta.json')))
except OSError:
    pass
UPDATED = meta.get('updated') or datetime.date.today().isoformat()


def fdate(d):
    if not d:
        return ''
    m = re.match(r'(\d{4})-(\d{1,2})', d)
    if m:
        return f"{MON[int(m[2]) - 1]}-{m[1][2:]}"
    m = re.match(r'(\d{1,2})/\d{1,2}/(\d{4})', d)
    return f"{MON[int(m[1]) - 1]}-{m[2][2:]}" if m else d


def n0(n):
    return '' if n is None else f"{round(n):,}"


def n1(n, d=1):
    return '' if n is None else f"{n:,.{d}f}"


def slug(s):
    return re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')


def ranked(rows, key):
    rows = [r for r in rows if num(r.get(key)) is not None]
    rows.sort(key=lambda r: -num(r[key]))
    return rows


# ---------------------------------------------------------------- list definitions
def cave_cols(world):
    c = [('#', 'rank', lambda r, i: str(i), 'num'), ('Name', None, lambda r, i: r['cave_name'], 'name')]
    if world:
        c.append(('Country', None, lambda r, i: r['country'], ''))
    c += [('State / province', None, lambda r, i: r['state'], ''), ('County', None, lambda r, i: r['county'], ''),
          ('Length (mi)', None, lambda r, i: n1(num(r['length_meters']) and num(r['length_meters']) * MI, 2), 'num'),
          ('Length (m)', None, lambda r, i: n0(num(r['length_meters'])), 'num primary'),
          ('Depth (ft)', None, lambda r, i: n0(num(r['depth_meters']) and num(r['depth_meters']) * FT), 'num'),
          ('Depth (m)', None, lambda r, i: n1(num(r['depth_meters'])), 'num'),
          ('Type', None, lambda r, i: TYPE.get(r['type'], 'Limestone' if not r['type'] else r['type']), ''),
          ('Source', None, lambda r, i: r['source'], ''), ('Date', None, lambda r, i: fdate(r['date']), '')]
    return c


PIT_COLS = [('#', 0, lambda r, i: str(i), 'num'), ('Cave', 0, lambda r, i: r['Cave'], 'name'), ('Pit / climb', 0, lambda r, i: r['Name'], ''),
            ('Country', 0, lambda r, i: r['Country'], ''), ('State / province', 0, lambda r, i: r['State'], ''), ('County', 0, lambda r, i: r['County'], ''),
            ('Depth (ft)', 0, lambda r, i: n0(num(r['Meters']) and num(r['Meters']) * FT), 'num'), ('Depth (m)', 0, lambda r, i: n1(num(r['Meters'])), 'num primary'),
            ('Freefall (m)', 0, lambda r, i: n1(num(r['Freefall'])), 'num'), ('Source', 0, lambda r, i: r['Source'], ''), ('Updated', 0, lambda r, i: fdate(r['Updated']), '')]
CH_COLS = [('#', 0, lambda r, i: str(i), 'num'), ('Cave / chamber', 0, lambda r, i: r['cave_name'], 'name'), ('Country', 0, lambda r, i: r['country'], ''),
           ('Area (m²)', 0, lambda r, i: n0(num(r['area_m2'])), 'num primary'), ('Volume (million m³)', 0, lambda r, i: n1(num(r['volume_million_m3']), 2), 'num primary'),
           ('Height (m)', 0, lambda r, i: n0(num(r['height_m'])), 'num'), ('L × W × H (m)', 0, lambda r, i: r['dimensions_str'], ''),
           ('Source', 0, lambda r, i: r['source'], ''), ('Date', 0, lambda r, i: fdate(r['date']), '')]


def usa(rows, k='country'):
    return [r for r in rows if isusa(r[k])]


LISTS = []   # slug, title, h1, description, rows, cols


def add(sl, title, desc, rows, cols):
    LISTS.append(dict(slug=sl, title=title, desc=desc, rows=rows, cols=cols))


add('world-longest', 'Longest Caves in the World', 'The longest known caves in the world ranked by surveyed length, with country, state, depth, type and source.',
    ranked(caves, 'length_meters'), cave_cols(True))
add('world-deepest', 'Deepest Caves in the World', 'The deepest known caves in the world ranked by vertical depth, with length, country, type and source.',
    ranked(caves, 'depth_meters'), cave_cols(True))
add('usa-longest', 'Longest Caves in the USA', 'The longest caves in the United States ranked by surveyed length, by state and county.',
    ranked(usa(caves), 'length_meters'), cave_cols(False))
add('usa-deepest', 'Deepest Caves in the USA', 'The deepest caves in the United States ranked by vertical depth, by state and county.',
    ranked(usa(caves), 'depth_meters'), cave_cols(False))
add('world-pits', 'Deepest Pits in the World', 'The deepest cave pits and shafts in the world, 250 m and deeper.',
    [r for r in ranked(pits, 'Meters') if num(r['Meters']) >= 250], PIT_COLS)
add('usa-pits', 'Deepest Pits and Dome Climbs in the USA', 'US cave pits, shafts and dome climbs ranked by depth.',
    ranked(usa(pits, 'Country'), 'Meters'), PIT_COLS)
add('world-chambers-area', 'Largest Cave Chambers by Area', 'The largest cave chambers in the world ranked by floor area.',
    ranked([r for r in chambers if r['data_type'] == 'Chamber (Area Rank)'], 'area_m2'), CH_COLS)
add('world-chambers-volume', 'Largest Cave Chambers by Volume', 'The largest cave chambers in the world ranked by volume.',
    ranked([r for r in chambers if r['data_type'] == 'Chamber (Volume Rank)'], 'volume_million_m3'), CH_COLS)
add('world-trunk-passages', 'Largest Trunk Passages', 'The largest cave trunk passages in the world.',
    ranked([r for r in chambers if r['data_type'] == 'Trunk'], 'volume_million_m3'), CH_COLS)

SPEL_COLS = [('Feature', 0, lambda r, i: r['feature'], 'name'), ('Length', 0, lambda r, i: r['measure'], 'num primary'),
             ('Location', 0, lambda r, i: r['location'], ''), ('Note', 0, lambda r, i: r['note'], '')]
add('world-cave-formations', 'Longest Cave Formations (Speleothems)',
    'The longest and tallest cave formations in the world: columns, stalagmites, stalactites, soda straws, gours, flowstone and gypsum. Compiled by Dave Bunnell.',
    sorted(SPEL, key=lambda r: -r['meters']), SPEL_COLS)

# per-state pages for USA longest + deepest
states = sorted({r['state'] for r in usa(caves) if r['state']})
STATE_PAGES = []
for st in states:
    for kind, key, word in (('longest', 'length_meters', 'Longest'), ('deepest', 'depth_meters', 'Deepest')):
        rows = ranked([r for r in usa(caves) if r['state'] == st], key)
        if len(rows) >= 3:
            sl = f"usa-{kind}-{slug(st)}"
            add(sl, f"{word} Caves in {st}", f"The {word.lower()} known caves in {st}, ranked by {'surveyed length' if kind == 'longest' else 'depth'}, with county, source and date.",
                rows, [c for c in cave_cols(False) if c[0] != 'State / province'])
            STATE_PAGES.append((st, kind, sl))

NAV = [('world-longest', 'World longest'), ('world-deepest', 'World deepest'), ('usa-longest', 'USA longest'), ('usa-deepest', 'USA deepest'),
       ('world-pits', 'World pits'), ('usa-pits', 'USA pits'), ('world-chambers-area', 'Chambers (area)'),
       ('world-chambers-volume', 'Chambers (volume)'), ('world-trunk-passages', 'Trunk passages'), ('world-cave-formations', 'Formations')]
HASH = {'world-longest': 'world/longest', 'world-deepest': 'world/deepest', 'usa-longest': 'usa/longest', 'usa-deepest': 'usa/deepest',
        'world-pits': 'world/pits', 'usa-pits': 'usa/pits', 'world-chambers-area': 'world/chambers', 'world-chambers-volume': 'world/volume',
        'world-trunk-passages': 'world/passages', 'world-cave-formations': 'world/speleothems'}


# ---------------------------------------------------------------- modern pages
def table(cols, rows, start=0):
    head = ''.join(f'<th scope="col" class="{"num" if "num" in c[3] else ""}">{e(c[0])}</th>' for c in cols)
    body = []
    for i, r in enumerate(rows, start + 1):
        tds = ''.join(f'<td data-label="{e(c[0])}" class="{c[3]}">{e(c[2](r, i)) or "<span class=na>–</span>"}</td>' for c in cols)
        body.append(f'<tr>{tds}</tr>')
    return f'<table><thead><tr>{head}</tr></thead><tbody>\n' + '\n'.join(body) + '\n</tbody></table>'


PER = 500


def pname(sl, p):
    return f"{sl}.html" if p == 1 else f"{sl}-p{p}.html"


def page(L, p=1, pages=1):
    sl = L['slug']
    url = f"{BASE}lists/{pname(sl, p)}"
    allrows = L['rows']
    L = dict(L, rows=allrows[(p - 1) * PER:p * PER])
    start = (p - 1) * PER
    desc = f"{L['desc']} {len(allrows):,} entries." if len(allrows) > 3 else L['desc']
    nav = ' '.join(f'<a class="nav-link{" active" if s == sl else ""}" href="{s}.html">{e(t)}</a>' for s, t in NAV)
    ld = json.dumps({"@context": "https://schema.org", "@type": "Dataset", "name": L['title'], "description": desc, "url": url,
                     "creator": {"@type": "Person", "name": "Bob Gulden"}, "dateModified": UPDATED,
                     "isBasedOn": "https://cave-exploring.com/index.php/long-and-deep-caves-of-the-world/"})
    extra_credit = '<strong>Formations list compiled by Dave Bunnell</strong> (<a href="http://www.goodearthgraphics.com/virtcave/largest.htm">goodearthgraphics.com</a>). ' if sl == 'world-cave-formations' else ''
    pager = ''
    if pages > 1:
        links = ' '.join(f'<a class="btn{" primary" if q == p else ""}" href="{pname(sl, q)}">{(q - 1) * PER + 1}–{min(q * PER, len(allrows))}</a>' for q in range(1, pages + 1))
        pager = f'<nav class="pagination-controls" aria-label="Pages">{links}</nav>'
    prevnext = (f'<link rel="prev" href="{BASE}lists/{pname(sl, p - 1)}">' if p > 1 else '') + (f'<link rel="next" href="{BASE}lists/{pname(sl, p + 1)}">' if p < pages else '')
    ptitle = f" (page {p})" if p > 1 else ''
    inter = HASH.get(sl)
    inter_link = f'<a class="btn primary" href="../index.html#/{inter}">Open the interactive version (filter, sort, CSV)</a>' if inter else \
        '<a class="btn primary" href="../index.html#/usa/longest">Open the interactive version (filter, sort, CSV)</a>'
    return f'''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(L['title'])}{ptitle} · long.caves</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{url}">{prevnext}
<meta property="og:type" content="website"><meta property="og:title" content="{e(L['title'])}{ptitle} · long.caves"><meta property="og:description" content="{e(desc)}"><meta property="og:url" content="{url}"><meta property="og:image" content="{BASE}img/icon-192.png"><meta name="twitter:card" content="summary">
<link rel="icon" type="image/png" sizes="32x32" href="../img/favicon-32.png">
<link rel="stylesheet" href="../style.css?v={CSS_V}">
<script type="application/ld+json">{ld}</script>
<style>thead th{{padding:11px 12px;font:600 12px/1.2 var(--sans);text-transform:uppercase;letter-spacing:.05em}}td[data-label="Type"],td[data-label="Date"],td[data-label="Updated"]{{white-space:nowrap}}td{{max-width:none;overflow-wrap:break-word}}.nav .cats{{gap:4px 18px}}.nav-link{{font-size:14px}}</style></head>
<body>
<div class="utility"><div class="wrap"><span>Explore, Study, &amp; Protect Caves.</span><a href="https://caves.org/">caves.org</a></div></div>
<header class="mainbar"><div class="wrap">
<a class="brand" href="../index.html"><img src="../img/nss-logo.png" width="150" height="78" alt="National Speleological Society logo"><span class="brandtext">long.caves<small>Longest and deepest caves of the world</small></span></a>
<nav class="nav" aria-label="Rankings"><div class="cats" style="flex-wrap:wrap">{nav}</div></nav></div></header>
<main class="container">
<div class="view-head"><h1 style="font-size:30px;letter-spacing:1px">{e(L['title'])}{ptitle}</h1><span class="badge-date">{len(allrows):,} entries · data refreshed {e(UPDATED)}</span></div>
<p style="margin:0 0 14px">{e(L['desc'])} {inter_link}</p>
<div class="table-container" style="max-height:none">
{table(L['cols'], L['rows'], start)}
</div>
{pager}</main>
<footer class="site-footer"><div class="wrap"><p>{extra_credit}Data: <a href="https://cave-exploring.com/index.php/long-and-deep-caves-of-the-world/">Long and Deep Caves of the World</a>, originally compiled by Bob Gulden for the Geology and Geography Section of the National Speleological Society and now maintained at cave-exploring.com. Cave locations are not published.</p>
<p class="muted"><a href="index.html">All lists</a> · <a href="../caverbob/index.html">Caverbob style</a> · The NSS name and logo are registered trademarks of the National Speleological Society.</p></div></footer>
</body></html>
'''


def index_page():
    groups = ''.join(f'<li><a href="{s}.html">{e(t)}</a></li>' for s, t in NAV)
    by_state = {}
    for st, kind, sl in STATE_PAGES:
        by_state.setdefault(st, {})[kind] = sl
    st_html = ''.join(f'<li>{e(st)}: ' + ' · '.join(f'<a href="{sl}.html">{k}</a>' for k, sl in v.items()) + '</li>' for st, v in sorted(by_state.items()))
    return f'''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>All cave rankings · long.caves</title>
<meta name="description" content="Index of longest and deepest cave rankings for the world and for every US state, plus deep pits and largest chambers.">
<link rel="canonical" href="{BASE}lists/index.html"><link rel="stylesheet" href="../style.css?v={CSS_V}"></head>
<body><div class="utility"><div class="wrap"><span>Explore, Study, &amp; Protect Caves.</span><a href="https://caves.org/">caves.org</a></div></div>
<main class="container"><h1 style="font-family:var(--serif);font-size:34px">All cave rankings</h1>
<p><a href="../index.html">Interactive version</a> · <a href="../caverbob/index.html">Caverbob style</a></p>
<h2>Worldwide and USA</h2><ul>{groups}</ul>
<h2>By US state</h2><ul>{st_html}</ul></main></body></html>
'''


# ---------------------------------------------------------------- Caverbob pages
def bob_cave_cols(world):
    c = [('', '#', lambda r, i: str(i), 'c'), ('', 'CAVE NAME', lambda r, i: r['cave_name'] + (f"   ({TYPE[r['type']]})" if r['type'] in TYPE else ''), 'l')]
    if world:
        c.append(('', 'COUNTRY', lambda r, i: r['country'], 'l'))
    return c + [('', 'STATE', lambda r, i: r['state'], 'l'), ('', 'COUNTY', lambda r, i: r['county'], 'l'),
                ('LENGTH', 'MILES', lambda r, i: f"{num(r['length_meters']) * MI:.3f}" if num(r['length_meters']) else '', 'c b'),
                ('LENGTH', 'METERS', lambda r, i: str(round(num(r['length_meters']))) if num(r['length_meters']) else '', 'c'),
                ('DEPTH', 'FEET', lambda r, i: str(round(num(r['depth_meters']) * FT)) if num(r['depth_meters']) else '0', 'c'),
                ('DEPTH', 'METERS', lambda r, i: f"{num(r['depth_meters']):.1f}" if num(r['depth_meters']) else '0.0', 'c'),
                ('', 'SOURCE', lambda r, i: r['source'], 'l'), ('', 'DATE', lambda r, i: fdate(r['date']), 'c')]


BOB_PITS = [('', '#', lambda r, i: str(i), 'c'), ('', 'CAVE', lambda r, i: r['Cave'], 'l'), ('', 'PIT / CLIMB', lambda r, i: r['Name'], 'l'),
            ('', 'COUNTRY', lambda r, i: r['Country'], 'l'), ('', 'STATE', lambda r, i: r['State'], 'l'), ('', 'COUNTY', lambda r, i: r['County'], 'l'),
            ('DEPTH', 'FEET', lambda r, i: str(round(num(r['Meters']) * FT)), 'c b'), ('DEPTH', 'METERS', lambda r, i: n1(num(r['Meters'])), 'c'),
            ('FREEFALL', 'METERS', lambda r, i: n1(num(r['Freefall'])), 'c'), ('', 'SOURCE', lambda r, i: r['Source'], 'l'), ('', 'DATE', lambda r, i: fdate(r['Updated']), 'c')]
BOB_CH = [('', '#', lambda r, i: str(i), 'c'), ('', 'CAVE / CHAMBER', lambda r, i: r['cave_name'], 'l'), ('', 'COUNTRY', lambda r, i: r['country'], 'l'),
          ('AREA', 'SQ METERS', lambda r, i: str(round(num(r['area_m2']))) if num(r['area_m2']) else '', 'c b'),
          ('VOLUME', 'MILLION M3', lambda r, i: n1(num(r['volume_million_m3']), 2), 'c b'), ('L x W x H', 'METERS', lambda r, i: r['dimensions_str'], 'c'),
          ('', 'SOURCE', lambda r, i: r['source'], 'l'), ('', 'DATE', lambda r, i: fdate(r['date']), 'c')]

BOB = [('usa-long', 'USA Longest', 'USA LONGEST CAVES', [r for r in ranked(usa(caves), 'length_meters') if num(r['length_meters']) >= 1609.344], bob_cave_cols(False),
        'Caves Mapped/Surveyed at 1 mile+ in length (5280 feet, 1609 meters)'),
       ('usa-deep', 'USA Deepest', 'USA DEEPEST CAVES', ranked(usa(caves), 'depth_meters'), bob_cave_cols(False), None),
       ('world-long', 'World Longest', 'WORLD LONGEST CAVES', ranked(caves, 'length_meters'), bob_cave_cols(True), None),
       ('world-deep', 'World Deepest', 'WORLD DEEPEST CAVES', ranked(caves, 'depth_meters'), bob_cave_cols(True), None),
       ('pits', 'Pits & Climbs', 'DEEPEST PITS AND DOME CLIMBS', ranked(pits, 'Meters'), BOB_PITS, None),
       ('chambers', 'Chambers (area)', 'LARGEST CAVE CHAMBERS BY AREA', ranked([r for r in chambers if r['data_type'] == 'Chamber (Area Rank)'], 'area_m2'), BOB_CH, None),
       ('volume', 'Chambers (volume)', 'LARGEST CAVE CHAMBERS BY VOLUME', ranked([r for r in chambers if r['data_type'] == 'Chamber (Volume Rank)'], 'volume_million_m3'), BOB_CH, None),
       ('passages', 'Trunk Passages', 'LARGEST TRUNK PASSAGES', ranked([r for r in chambers if r['data_type'] == 'Trunk'], 'volume_million_m3'), BOB_CH, None)]

BOB_CSS = '''body{margin:0;background:#fff;color:#000;font-family:Arial,sans-serif;font-size:10pt}a{color:blue}.top{padding:6px 8px}.top a,.top b{margin-right:14px}
table{border-collapse:collapse}.banner td{background:#C4D79B;border:.5pt solid #963634;color:navy;font-weight:700;text-align:center;padding:2px 4px;white-space:nowrap}
.banner td.t{font-size:11pt;text-decoration:underline}.banner td.s{font-weight:400}.data{margin-top:18px}
.data th{color:navy;font-size:11pt;font-weight:700;text-decoration:underline;text-align:center;vertical-align:bottom;padding:0 6px;white-space:nowrap}.data th.g{text-decoration:none}
.data td{border:.5pt solid #000;padding:1px 4px;white-space:nowrap;height:15px}.l{text-align:left}.c{text-align:center}.b{font-weight:700}.wrap{overflow-x:auto;padding:0 8px 40px}'''


def bob_page(key, label, title, rows, cols, extra):
    url = f"{BASE}caverbob/{key}.html"
    n = len(cols)
    top = '<b>long.caves · Caverbob style</b>' + ' '.join(f'<b>[{e(l)}]</b>' if k == key else f'<a href="{k}.html">{e(l)}</a>' for k, l, *_ in BOB) + \
          ' | <a href="../index.html">Back to the modern long.caves</a>'
    lines = [f'<tr><td colspan="{n}">&nbsp;</td></tr>', f'<tr><td colspan="{n}" class="t">{e(title)}   Originally compiled by Bob Gulden</td></tr>']
    if extra:
        lines.append(f'<tr><td colspan="{n}" class="t">{e(extra)}</td></tr>')
    lines += [f'<tr><td colspan="{n}" class="s">{len(rows):,} entries · send updates and corrections to the list maintainers at cave-exploring.com</td></tr>',
              f'<tr><td colspan="{n}" class="s">Originally at http://www.caverbob.com</td></tr>', f'<tr><td colspan="{n}" class="s">Do not ask for cave locations. They are not published here.</td></tr>']
    h1 = ''.join(f'<th class="g">{e(c[0])}</th>' for c in cols)
    h2 = ''.join(f'<th>{e(c[1])}</th>' for c in cols)
    body = '\n'.join('<tr>' + ''.join(f'<td class="{c[3]}">{e(c[2](r, i))}</td>' for c in cols) + '</tr>' for i, r in enumerate(rows, 1))
    return f'''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title.title())} · Caverbob style · long.caves</title>
<meta name="description" content="{e(title.capitalize())} in the classic Caverbob spreadsheet layout. {len(rows):,} entries.">
<link rel="canonical" href="{url}"><style>{BOB_CSS}</style></head>
<body><div class="top">{top}</div><div class="wrap">
<table class="banner" style="width:100%">{''.join(lines)}</table>
<table class="data"><thead><tr>{h1}</tr><tr>{h2}</tr></thead><tbody>
{body}
</tbody></table></div></body></html>
'''


def bob_index():
    li = ''.join(f'<li><a href="{k}.html">{e(l)}</a></li>' for k, l, *_ in BOB)
    return f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Caverbob style lists · long.caves</title><meta name="description" content="Longest and deepest cave lists in the classic Caverbob spreadsheet layout.">' \
           f'<link rel="canonical" href="{BASE}caverbob/index.html"><style>{BOB_CSS}</style></head><body><div class="top"><b>long.caves · Caverbob style</b> <a href="../index.html">Back to the modern long.caves</a></div><ul>{li}</ul></body></html>'


# ---------------------------------------------------------------- write
def write(path, s):
    full = os.path.join(ROOT, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    open(full, 'w', encoding='utf-8').write(s)
    return path


for d in ('lists', 'caverbob'):
    shutil.rmtree(os.path.join(ROOT, d), ignore_errors=True)
urls = [BASE]
for L in LISTS:
    pages = max(1, -(-len(L['rows']) // PER))
    for p in range(1, pages + 1):
        urls.append(f"{BASE}{write('lists/' + pname(L['slug'], p), page(L, p, pages))}")
urls.append(f"{BASE}{write('lists/index.html', index_page())}")
for key, label, title, rows, cols, extra in BOB:
    urls.append(f"{BASE}{write(f'caverbob/{key}.html', bob_page(key, label, title, rows, cols, extra))}")
urls.append(f"{BASE}{write('caverbob/index.html', bob_index())}")
sm = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + \
     ''.join(f'<url><loc>{e(u)}</loc><lastmod>{UPDATED}</lastmod></url>\n' for u in urls) + '</urlset>\n'
write('sitemap.xml', sm)
write('robots.txt', f'User-agent: *\nAllow: /\nSitemap: {BASE}sitemap.xml\n')

# ---- pre-render the first rows of the interactive page so its raw HTML has real content
def inject_index():
    path = os.path.join(ROOT, 'index.html')
    h = open(path, encoding='utf-8').read()
    L = LISTS[0]
    hdr = ''.join(f'<th scope="col" class="{c}"><span class="sortbtn">{t}</span></th>' for t, c in
                  (('#', 'num'), ('Name', ''), ('Country', ''), ('State / province', ''), ('Length', 'num'), ('Depth', 'num'), ('Type', '')))
    def ln(r):
        n = num(r['length_meters'])
        return f"{n / 1000:,.2f} km" if n >= 10000 else f"{n:,.1f} m"
    body = ''.join('<tr>' + ''.join(f'<td class="{c}">{e(v)}</td>' for v, c in (
        (str(i), 'num'), (r['cave_name'], 'name'), (r['country'], ''), (r['state'], ''), (ln(r), 'num primary'),
        (f"{num(r['depth_meters']):,.1f} m" if num(r['depth_meters']) else '–', 'num'), (TYPE.get(r['type'], 'limestone'), ''))) + '</tr>'
        for i, r in enumerate(L['rows'][:100], 1))
    h = re.sub(r'(<thead id="thead">)(<!--S-->.*?<!--/S-->)?', lambda m: f'{m.group(1)}<!--S--><tr>{hdr}</tr><!--/S-->', h, count=1, flags=re.S)
    h = re.sub(r'(<tbody id="tbody">)(<!--S-->.*?<!--/S-->|<tr><td class="empty">Loading…</td></tr>)', lambda m: f'{m.group(1)}<!--S-->{body}<!--/S-->', h, count=1, flags=re.S)
    # every absolute URL in the head follows SITE_BASE
    h = re.sub(r'(<link rel="canonical" href=")[^"]*(")', lambda m: f'{m.group(1)}{BASE}{m.group(2)}', h, count=1)
    h = re.sub(r'(<meta property="og:url" content=")[^"]*(")', lambda m: f'{m.group(1)}{BASE}{m.group(2)}', h, count=1)
    h = re.sub(r'(<meta property="og:image" content=")[^"]*(")', lambda m: f'{m.group(1)}{BASE}img/icon-192.png{m.group(2)}', h, count=1)
    h = re.sub(r'("@type":"WebSite","name":"long.caves","url":")[^"]*(")', lambda m: f'{m.group(1)}{BASE}{m.group(2)}', h, count=1)
    h = re.sub(r'style\.css(\?v=[^"]*)?"', f'style.css?v={CSS_V}"', h, count=1)
    h = re.sub(r'app\.js(\?v=[^"]*)?"', f'app.js?v={asset_v("app.js")}"', h, count=1)
    links = ''.join(f'<li><a href="lists/{s}.html">{e(t)}</a></li>' for s, t in NAV)
    stl = ''.join(f'<li><a href="lists/{sl}.html">{e(k.title())} caves in {e(st)}</a></li>' for st, k, sl in STATE_PAGES)
    block = (f'<!--B--><nav class="wrap" aria-label="All lists as plain pages"><h2 style="font-family:var(--serif);font-size:24px">Browse every list as a plain page</h2>'
             f'<ul>{links}<li><a href="caverbob/index.html">Caverbob-style lists</a></li><li><a href="lists/index.html">Every state</a></li></ul>'
             f'<details><summary>Caves by US state</summary><ul>{stl}</ul></details></nav><!--/B-->')
    h = re.sub(r'[ \t]*<!--B-->.*?<!--/B-->\n', '', h, flags=re.S)          # drop the previous block, including its own line
    h = h.replace('  <footer class="site-footer">', f'  {block}\n  <footer class="site-footer">', 1)
    open(path, 'w', encoding='utf-8').write(h)


inject_index()
write('404.html', f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Page not found · long.caves</title><meta name="robots" content="noindex"><link rel="stylesheet" href="{PATH}style.css"></head><body><main class="container"><h1 style="font-family:var(--serif)">Page not found</h1><p><a href="{PATH}">Go to long.caves</a> · <a href="{PATH}lists/index.html">All lists</a></p></main></body></html>')
# old page URLs: redirect to the interactive view, canonical to the matching static list
for old, (sl, hashv) in {'deepest': ('world-deepest', 'world/deepest'), 'pits': ('world-pits', 'world/pits'), 'chambers': ('world-chambers-area', 'world/chambers'),
                         'usa_longest': ('usa-longest', 'usa/longest'), 'usa_deepest': ('usa-deepest', 'usa/deepest'), 'usa_pits': ('usa-pits', 'usa/pits')}.items():
    write(f'{old}.html', f'<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8"><title>long.caves</title>\n<meta http-equiv="refresh" content="0; url=index.html#/{hashv}">\n'
          f'<link rel="canonical" href="{BASE}lists/{sl}.html">\n<script>location.replace("index.html#/{hashv}");</script></head>\n'
          f'<body><p>This page moved: <a href="index.html#/{hashv}">long.caves</a>.</p></body></html>\n')
cb = open(os.path.join(ROOT, 'caverbob.html'), encoding='utf-8').read()
cb = re.sub(r'(<link rel="canonical" href=")[^"]*(")', lambda m: f'{m.group(1)}{BASE}caverbob/index.html{m.group(2)}', cb, count=1)
cb = re.sub(r'caverbob\.js(\?v=[^"]*)?"', f'caverbob.js?v={asset_v("caverbob.js")}"', cb, count=1)
open(os.path.join(ROOT, 'caverbob.html'), 'w', encoding='utf-8').write(cb)
print(f"wrote {len(LISTS)} list pages ({len(STATE_PAGES)} state pages), {len(BOB)} caverbob pages, sitemap with {len(urls)} URLs")
