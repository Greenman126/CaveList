#!/usr/bin/env python3
"""Merge cave-exploring.com list pages into CaveList's JSON files.

Usage: update_data.py <repo_dir> <src_dir> [--write]
Reads cached HTML pages in src_dir (see fetch_lists.py), merges into
<repo>/caves_data.json and <repo>/pits_data.json. Never deletes records;
reports records that are no longer found in any fetched list.
Without --write it only prints/writes the report.
"""
import json, sys, os, re, collections, datetime, difflib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from parse_lists import parse, norm

repo, src = sys.argv[1], sys.argv[2]
WRITE = '--write' in sys.argv
TYPE = {'': '', '-': '', 'UW': 'underwater', 'G': 'gypsum', 'L': 'lava', 'C': 'conglomerate_schist',
        'Q': 'sandstone_quartzite', 'CT': 'chalk_tufa', 'S': 'salt', 'T': 'talus', 'P': 'piping',
        'SEA': 'sea', 'I': 'ice', 'IC': 'ice'}
# Forced type for pages that are a single category (code column may be blank there)
PAGE_TYPE = {'world-underwater-caves': 'underwater', 'world-lava-tubes': 'lava', 'world-piping-caves': 'piping',
             'world-longest-sea-caves': 'sea', 'world-longest-gypsum-caves': 'gypsum'}
LONG_PAGES = ['world-long-caves', 'usa-long-cave-list', 'usa-deep-caves', 'world-deep-caves',
              'world-underwater-caves', 'world-lava-tubes', 'world-piping-caves', 'world-longest-sea-caves',
              'world-longest-gypsum-caves', 'longest-non-traditional-caves']

def num(x):
    try:
        return float(str(x).replace(',', '').strip())
    except Exception:
        return None

CUR = {}
_cp = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'curation.json')
if os.path.exists(_cp):
    CUR = json.load(open(_cp, encoding='utf-8'))
SKIP = {(norm(n), norm(c)) for n, c in CUR.get('skip', [])}          # rows known to be copy-paste errors in the source
ALIAS = {norm(a): b for a, b in CUR.get('alias', {}).items()}        # damaged source name -> clean name we store
LOOSE_PAGES = {'world-longest-sea-caves', 'world-piping-caves'}      # pages whose columns do not carry state/county the way our records do


def blank(x):
    return '' if (x or '').strip() in ('-', '?', '.') else (x or '').strip()


def key(r):
    return (norm(r['cave_name']), norm(r['country']), norm(r['state']), norm(r['county']))

def key3(r):
    return key(r)[:3]

def row_to_rec(r, page):
    if page == 'world-longest-sea-caves':
        r = {'CAVE NAME': r.get('Cave Name'), 'COUNTRY': r.get('Country'), 'Length (m)': r.get('Length (m)'), 'Length (ft)': r.get('Length (ft)')}
    elif page == 'world-piping-caves':
        cs = (r.get('Country/State') or '').split('/')
        r = {'CAVE NAME': r.get('Cave Name'), 'COUNTRY': cs[0].strip(), 'Length (m)': r.get('Length (m)'), 'Length (mi)': r.get('Length (mi)'),
             'Depth (m)': r.get('Depth (m)'), 'Depth (ft)': r.get('Depth (ft)'), 'SOURCE': r.get('Reference'), 'COMMENT': r.get('comment')}
    name = r.get('CAVE NAME') or r.get('CAVE') or r.get('Cave Name') or ''
    name = ALIAS.get(norm(name), name)
    code = (r.get('TYPE') or '').strip().upper().rstrip('.')
    typ = TYPE.get(code)
    if typ is None:
        typ = code.lower()
    if not typ and page in PAGE_TYPE:
        typ = PAGE_TYPE[page]
    L = num(r.get('Length (m)'))
    if L is None and num(r.get('Length (mi)')) is not None:
        L = round(num(r.get('Length (mi)')) * 1609.344, 1)
    D = r.get('Depth(m)') or r.get('Depth (m)') or ''
    if not D and num(r.get('Depth (ft)')) is not None:
        D = str(round(num(r.get('Depth (ft)')) / 3.28084, 2))
    if num(D) is not None and num(D) == 0:
        D = ''
    return {'type': typ, 'cave_name': name, 'country': blank(r.get('COUNTRY', '')), 'state': blank(r.get('STATE', '')),
            'county': blank(r.get('COUNTY', '')), 'length_meters': L, 'depth_meters': D,
            'source': blank(r.get('SOURCE', '')), 'date': r.get('DATE', r.get('Date', '')) or '', 'comment': r.get('COMMENT', r.get('Comment', ''))}

cur_path = os.path.join(repo, 'caves_data.json')
cur_doc = json.load(open(cur_path))
cur = cur_doc['data']
by4 = collections.defaultdict(list)
by3 = collections.defaultdict(list)
by_nc = collections.defaultdict(list)
for c in cur:
    if c.get('status') == 'superseded':
        continue                                   # hidden rows are never revived or updated
    by4[key(c)].append(c)
    by3[key3(c)].append(c)
    by_nc[(norm(c['cave_name']), norm(c['country']), c.get('type', ''))].append(c)

report = {'pages': {}, 'new': [], 'changed': [], 'orphans': [], 'ambiguous': [], 'unknown_types': []}
seen_ids = set()
incoming = {}  # key4 -> rec (best by date)
for page in LONG_PAGES:
    p = os.path.join(src, page + '.html')
    if not os.path.exists(p) or os.path.getsize(p) < 5000:
        report['pages'][page] = 'missing'
        continue
    h, rows = parse(p)
    report['pages'][page] = len(rows)
    for r in rows:
        rec = row_to_rec(r, page)
        if not rec['cave_name'] or (norm(rec['cave_name']), norm(rec['country'])) in SKIP:
            if rec['cave_name']:
                report.setdefault('skipped_by_curation', []).append(rec['cave_name'])
            continue
        rec['_loose'] = page in LOOSE_PAGES
        rec['_page_type'] = PAGE_TYPE.get(page)
        k = key(rec)
        old = incoming.get(k)
        if old is None or (rec['date'] or '') > (old['date'] or ''):
            incoming[k] = rec

def c_type(rec):
    return rec.get('type', '')


def pick_existing(rec):
    if rec.get('_loose'):                         # match on name + country only, then on a very similar name in the same country
        m = by_nc.get((norm(rec['cave_name']), norm(rec['country']), rec['_page_type']))   # same name AND same cave type, or it is a different cave
        if not m:
            same = [c for c in cur if c.get('status') != 'superseded' and norm(c['country']) == norm(rec['country']) and c.get('type') == rec['_page_type']]
            best = max(((difflib.SequenceMatcher(None, norm(c['cave_name']), norm(rec['cave_name'])).ratio(), c) for c in same), key=lambda t: t[0], default=(0, None))
            m = [best[1]] if best[0] >= 0.88 else None
        if m:
            return m[0] if len(m) == 1 else min(m, key=lambda c: abs((c['length_meters'] or 0) - (rec['length_meters'] or 0)))
        return None
    m = by4.get(key(rec))
    if m:
        return m[0] if len(m) == 1 else min(m, key=lambda c: abs((c['length_meters'] or 0) - (rec['length_meters'] or 0)))
    m = by3.get(key3(rec))
    if m:
        # an existing record whose own exact entry is also in the incoming lists is a different cave (e.g. two King Caves in
        # different Tennessee counties); do not let a near-match overwrite it
        def other_cave(c):
            a, b = c.get('length_meters'), rec.get('length_meters')
            return key(c) in incoming and key(c) != key(rec) and a and b and abs(a - b) / max(a, b) > 0.3
        m = [c for c in m if not other_cave(c)]
    if m:
        if len(m) == 1:
            return m[0]
        cn = norm(rec['county'])
        mm = [c for c in m if cn and (cn in norm(c['county']) or norm(c['county']) in cn) and norm(c['county'])]
        if len(mm) == 1:
            return mm[0]
        report['ambiguous'].append((rec['cave_name'], rec['state'], rec['county'], len(m)))
        return 'AMBIG'
    same = [c for c in by_nc.get((norm(rec['cave_name']), norm(rec['country']), c_type(rec)), []) if rec['length_meters'] and c['length_meters'] and abs(c['length_meters'] - rec['length_meters']) <= 1]
    if len(same) == 1:                            # same name, country and length: the state is just spelled differently
        return same[0]
    return None

FIELDS = ['type', 'county', 'length_meters', 'depth_meters', 'source', 'date', 'comment']
for k, rec in incoming.items():
    ex = pick_existing(rec)
    if ex == 'AMBIG':
        continue
    if ex is None:
        cur.append(rec)
        report['new'].append({k2: rec[k2] for k2 in ('cave_name', 'country', 'state', 'length_meters', 'depth_meters', 'date', 'type')})
        continue
    seen_ids.add(id(ex))
    if rec['date'] and ex.get('date') and rec['date'] < ex['date']:
        report.setdefault('older_than_existing_skipped', []).append(ex['cave_name'])
        continue
    diffs = {}
    for f in FIELDS:
        a, b = ex.get(f), rec.get(f)
        if f in ('length_meters',):
            if b in (None, '', 0, 0.0):
                continue                              # an empty or zero length in the source never overwrites a known one
            if a is None or abs(float(a) - float(b)) > 0.5:
                diffs[f] = (a, b)
        elif f == 'depth_meters':
            if (num(a) is None or num(a) == 0) and (num(b) is None or num(b) == 0):
                continue
            if num(a) is None or num(b) is None or abs(num(a) - num(b)) > 0.05:
                diffs[f] = (a, b)
        elif rec.get('_loose') and f in ('county', 'date', 'type', 'comment'):
            continue
        elif f in ('comment', 'source', 'date', 'type', 'county'):
            if (a or '') != (b or '') and (b or '') != '':
                diffs[f] = (a, b)
    if diffs:
        report['changed'].append({'cave': ex['cave_name'], 'state': ex['state'], 'country': ex['country'], 'diffs': diffs})
        for f, (a, b) in diffs.items():
            ex[f] = b

fetched_ok = all(isinstance(v, int) for v in report['pages'].values())
for c in cur:
    if id(c) not in seen_ids and key(c) not in incoming:
        report['orphans'].append((c['cave_name'], c['country'], c['state'], c['length_meters'], c['date']))

# ---- pits (USA domes & climbs; world pits when fetched) ----
pits_path = os.path.join(repo, 'pits_data.json')
pits_doc = json.load(open(pits_path))
pits = pits_doc['data']
pk = lambda p: (norm(p.get('Cave') or ''), norm(p.get('Name') or ''), norm(p.get('State') or ''), norm(p.get('County') or ''))
pidx = {pk(p): p for p in pits}
report['pits'] = {'new': 0, 'changed': 0, 'pages': {}}
for page, country in (('usa-domes-and-climbs', 'USA'), ('world-deep-pits', None), ('world-deepest-freefall-pits', None)):
    pth = os.path.join(src, page + '.html')
    if not os.path.exists(pth) or os.path.getsize(pth) < 5000:
        report['pits']['pages'][page] = 'missing'
        continue
    h, rows = parse(pth)
    report['pits']['pages'][page] = len(rows)
    for r in rows:
        meters = num(r.get('METERS') or r.get('Meters') or r.get('Depth(m)') or r.get('Depth (m)'))
        feet = num(r.get('FEET') or r.get('Feet') or r.get('Depth (ft)'))
        if meters is None and feet is not None:
            meters = round(feet / 3.28084, 1)
        rec = {'Cave': r.get('CAVE') or r.get('Cave') or r.get('CAVE NAME') or '', 'Name': r.get('NAME') or r.get('Name') or r.get('PIT') or '',
               'Meters': meters, 'Country': country or r.get('COUNTRY') or r.get('Country') or '',
               'State': r.get('STATE') or r.get('State') or '', 'County': r.get('COUNTY') or r.get('County') or '',
               'Source': r.get('SOURCE') or r.get('Source') or '', 'Updated': r.get('Updated') or r.get('UPDATED') or r.get('DATE') or None,
               'Freefall': None, 'Comment': r.get('COMMENT') or None}
        if page == 'world-deepest-freefall-pits':
            rec['Freefall'] = meters
        if not rec['Cave'] and not rec['Name']:
            continue
        ex = pidx.get(pk(rec))
        if ex is None:
            pits.append(rec); pidx[pk(rec)] = rec; report['pits']['new'] += 1
        else:
            ch = False
            for f in ('Meters', 'Source', 'Updated', 'Comment'):
                if rec[f] not in (None, '') and rec[f] != ex.get(f):
                    if f == 'Meters' and ex.get(f) is not None and abs(float(ex[f]) - float(rec[f])) < 0.5:
                        continue
                    ex[f] = rec[f]; ch = True
            if page == 'world-deepest-freefall-pits' and rec['Freefall'] and ex.get('Freefall') != rec['Freefall']:
                ex['Freefall'] = rec['Freefall']; ch = True
            report['pits']['changed'] += int(ch)

rep_path = os.path.join(repo, 'tools', 'update_report.json')
json.dump(report, open(rep_path, 'w'), indent=1, default=str)
print({k: (len(v) if isinstance(v, list) else v) for k, v in report.items() if k != 'changed'}, 'changed', len(report['changed']))
if WRITE:
    json.dump(cur_doc, open(cur_path, 'w'), ensure_ascii=False, indent=2)
    json.dump(pits_doc, open(pits_path, 'w'), ensure_ascii=False, indent=2)
    meta = {'updated': datetime.date.today().isoformat(), 'source': 'https://cave-exploring.com/index.php/long-and-deep-caves-of-the-world/',
            'caves': len(cur), 'pits': len(pits)}
    json.dump(meta, open(os.path.join(repo, 'meta.json'), 'w'), indent=1)
    print('written', meta)
