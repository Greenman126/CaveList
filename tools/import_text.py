#!/usr/bin/env python3
"""Import a copy-pasted ("dirty") cave list into caves_data.json.

Usage: import_text.py <repo_dir> <file.txt> [--write]

The text is one value per line or tab-separated rows, as pasted from a cave-exploring.com table:
TYPE, RANK, CAVE NAME, COUNTRY, STATE, COUNTY, Length (mi), Length (m), Depth (ft), Depth (m), SOURCE, DATE.

Cleaning rules (every decision is written to tools/import_report.json):
- rows are re-assembled even if the paste dropped the TYPE column or trailing empty cells
- length and depth are cross-checked between their two units; a row whose units disagree is
  repaired when the correct pair can be identified, otherwise the existing record's value is kept
- '?' where an accented letter was lost is treated as a wildcard when matching names
- records are matched on name + country + state; nothing is ever deleted
"""
import json, os, re, sys, collections, datetime, difflib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from parse_lists import norm

repo, path = sys.argv[1], sys.argv[2]
WRITE = '--write' in sys.argv
MI, FT = 1609.344, 3.28084
TYPE = {'UW': 'underwater', 'G': 'gypsum', 'L': 'lava', 'C': 'conglomerate_schist', 'Q': 'sandstone_quartzite',
        'CT': 'chalk_tufa', 'S': 'salt', 'T': 'talus', 'P': 'piping', 'SEA': 'sea', 'I': 'ice'}


def num(x):
    try:
        return float(str(x).replace(',', '').strip())
    except ValueError:
        return None


def close(a, b, tol=0.02):
    return a is not None and b is not None and abs(a - b) <= tol * max(abs(a), abs(b), 1e-9) + 0.6


lines = open(path, encoding='utf-8', errors='replace').read().replace('\r', '').split('\n')
# header = the 12 single-word lines at the top; rows are tab separated after it
start = next(i for i, l in enumerate(lines) if '\t' in l)
rows = [l.split('\t') for l in lines[start:] if l.strip()]

report = {'parsed': 0, 'skipped': [], 'repaired': [], 'kept_existing': [], 'duplicates': [], 'new': [], 'changed': [], 'unmatched_wildcards': []}
recs = []
for f in rows:
    f = [x.strip() for x in f]
    # TYPE column dropped by the paste: first cell is the rank
    if re.fullmatch(r'\d+', f[0]):
        f = [''] + f
    elif f[0] in ('-', ''):
        f[0] = ''
    else:
        f[0] = f[0].upper()
    if len(f) < 11:
        f += [''] * (12 - len(f))
    if not re.fullmatch(r'\d+', f[1]):
        report['skipped'].append(f[:4]); continue
    typ, rank, name, country, state, county, mi, m, ft, dm, source, date = (f + [''] * 12)[:12]
    country, state, county = ['' if x in ('-', '?') else x for x in (country, state, county)]
    source = '' if source in ('-', '.', '???"', '') else source
    if len(f) > 12:                      # source text contained a tab; fold the overflow back in
        source = ' '.join(f[10:-1]); date = f[-1] if re.fullmatch(r'\d{4}-\d{2}', f[-1]) else ''
        if not date: source = ' '.join(f[10:])
    note = []
    Lm, Lmi, Dft, Dm = num(m), num(mi), num(ft), num(dm)
    # ---- length: miles vs meters
    if Lm is not None and Lmi is not None and not close(Lm, Lmi * MI) and Lmi != 0 and Lm != 0:
        if close(Lm * MI, Lmi * 1, 1):       # unreachable guard, kept simple
            pass
        if close(Lmi, Lm / MI):
            pass
        elif Lm < 1000 and close(Lmi * MI / 1000, Lm):   # meters typed in km (e.g. 439.7 for 439,700)
            note.append(f'length_m {Lm} looks like km; using {Lmi} mi'); Lm = round(Lmi * MI, 1)
        elif close(Lmi / 3.28084, Lm):      # "miles" cell actually holds feet
            note.append('length cells were feet/meters'); Lm = Lm
        else:
            note.append(f'length mismatch mi={Lmi} m={Lm}'); Lm = 'BAD'
    elif Lm is None and Lmi is not None:
        Lm = round(Lmi * MI, 1)
    if Lm == 0:
        Lm = None
    # ---- depth: feet vs meters
    if Dm is not None and Dft is not None and Dm != 0 and Dft != 0 and not close(Dm, Dft / FT):
        if close(Dm, Dft / FT, 0.15):        # slightly off, trust meters
            note.append(f'depth ft {Dft} vs m {Dm}: kept meters')
        else:
            note.append(f'depth mismatch ft={Dft} m={Dm}'); Dm = 'BAD' if Dm == Dft else Dm
    elif Dm is None and Dft is not None:
        Dm = round(Dft / FT, 1)
    if Dm == 0:
        Dm = None
    # country/state shifted (blank STATE column collapsed by the paste)
    rec = {'type': TYPE.get(typ, typ.lower()), 'cave_name': name, 'country': country, 'state': state, 'county': county,
           'length_meters': Lm, 'depth_meters': '' if Dm in (None, 'BAD') else (str(int(Dm)) if float(Dm).is_integer() else str(Dm)),
           'source': source, 'date': date, 'comment': '', '_rank': int(rank), '_note': note, '_bad': 'BAD' in (Lm, Dm)}
    recs.append(rec)
report['parsed'] = len(recs)

# ---- obvious duplicates inside the paste (same name ignoring '?' / accents, same country-ish, same depth in meters)
def fold(s):
    return re.sub(r'[^a-z0-9]', '', norm(s).replace('?', ''))
seen = {}
keep = []
for r in recs:
    k = (fold(r['cave_name']), r['depth_meters'])
    if k not in seen:   # a damaged name ('?' for a lost letter) still matches its clean twin
        for k2, a2 in seen.items():
            if k2[1] == r['depth_meters'] and r['depth_meters'] and (('?' in a2['cave_name'] or '?' in r['cave_name']) and
               re.fullmatch(re.escape(norm(a2['cave_name'])).replace('\\?', '.?'), norm(r['cave_name'])) or
               re.fullmatch(re.escape(norm(r['cave_name'])).replace('\\?', '.?'), norm(a2['cave_name']))):
                k = k2; break
    if k in seen:
        a = seen[k]
        # prefer the row whose own units agree and whose text is not mangled
        good_a = not a['_note'] and '?' not in a['cave_name']
        good_r = not r['_note'] and '?' not in r['cave_name']
        loser = r if good_a or not good_r else a
        winner = a if loser is r else r
        report['duplicates'].append({'kept': f"#{winner['_rank']} {winner['cave_name']}", 'dropped': f"#{loser['_rank']} {loser['cave_name']}", 'why': 'same name and depth'})
        if loser is a:
            keep[keep.index(a)] = r; seen[k] = r
        continue
    seen[k] = r; keep.append(r)
recs = keep
# Paka Sala (Slovenia) / Pala Skala (Montenegro): same record pasted twice under two countries
pairs = collections.defaultdict(list)
for r in recs:
    pairs[(r['length_meters'], r['depth_meters'], r['source'].split()[0] if r['source'] else '', r['date'])].append(r)
for k, g in pairs.items():
    if len(g) > 1 and k[1]:
        report['duplicates'].append({'possible': [f"#{x['_rank']} {x['cave_name']} ({x['country']})" for x in g], 'action': 'both kept: review'})

# ---- merge
cur_path = os.path.join(repo, 'caves_data.json')
doc = json.load(open(cur_path, encoding='utf-8'))
cur = doc['data']


def wild(name):
    return re.compile('^' + re.escape(fold(name)).replace('\\?', '.') + '$') if '?' in name else None


def find(r):
    cands = [c for c in cur if norm(c['cave_name']) == norm(r['cave_name']) and norm(c['country']) == norm(r['country'])]
    if not cands:
        cands = [c for c in cur if fold(c['cave_name']) == fold(r['cave_name']) and norm(c['country']) == norm(r['country'])]
    if not cands and '?' in r['cave_name']:
        pat = re.compile('^' + re.escape(norm(r['cave_name'])).replace('\\?', '.') + '$')
        cands = [c for c in cur if pat.match(norm(c['cave_name'])) and norm(c['country']) == norm(r['country'])]
    if not cands:                        # same cave listed under a different country spelling ("France / Spain")
        cands = [c for c in cur if norm(c['cave_name']) == norm(r['cave_name']) and (norm(c['state']) == norm(r['state']) or not r['state'])]
    if len(cands) > 1:
        s = [c for c in cands if norm(c['state']) == norm(r['state'])]
        cands = s or cands
    if len(cands) > 1:
        cands = [min(cands, key=lambda c: abs((c['length_meters'] or 0) - (r['length_meters'] if isinstance(r['length_meters'], float) else 0)))]
    return cands[0] if cands else None


def sim(a, b):
    a, b = re.sub(r'[^a-z0-9 ]', ' ', norm(a)), re.sub(r'[^a-z0-9 ]', ' ', norm(b))
    return difflib.SequenceMatcher(None, a, b).ratio()


def find_renamed(r, taken):
    """The source renamed a cave: same country, near-identical depth and a similar name."""
    d = num(r['depth_meters'])
    best = None
    for c in cur:
        if id(c) in taken or norm(c['country']) != norm(r['country']) or c.get('status') == 'superseded':
            continue
        cd = num(c['depth_meters'])
        sc = sim(c['cave_name'], r['cave_name'])
        if (d and cd and abs(cd - d) <= 1.5 and sc >= 0.45) or sc >= 0.85:
            if best is None or sc > best[0]:
                best = (sc, c)
    return best[1] if best else None


def damaged(s):
    return '?' in s


matched = set()
pre = {}
for r in recs:                               # pass 1: exact matches claim their records first
    ex = find(r)
    pre[id(r)] = ex
    if ex is not None:
        matched.add(id(ex))
renames = []
for r in recs:
    ex = pre[id(r)]
    if ex is None:
        ex = find_renamed(r, matched)
        if ex is not None:
            matched.add(id(ex))
            renames.append({'old': ex['cave_name'], 'new': r['cave_name'], 'country': r['country']})
            ex['cave_name'] = r['cave_name']
            ex['state'] = r['state'] or ex['state']
        pre[id(r)] = ex
report['renamed'] = renames
for r in recs:
    ex = pre[id(r)]
    bad_len = r['length_meters'] == 'BAD'
    if bad_len:
        report['kept_existing'].append({'cave': r['cave_name'], 'why': r['_note']})
    if ex is None:
        twin = next((c for c in cur if c['length_meters'] and r['length_meters'] and c['length_meters'] == r['length_meters']
                     and str(c['depth_meters']) == str(r['depth_meters']) and c['date'] == r['date'] and norm(c['cave_name']) != norm(r['cave_name'])), None)
        if twin:
            if '?' in twin['cave_name'] and '?' not in r['cave_name'] and norm(r['cave_name']).startswith(norm(twin['cave_name']).split('?')[0]):
                report.setdefault('renamed', []).append({'old': twin['cave_name'], 'new': r['cave_name'], 'country': r['country']}); twin['cave_name'] = r['cave_name']
            report['duplicates'].append({'skipped_new': r['cave_name'], 'looks_like_copy_of': twin['cave_name'], 'why': 'identical length, depth and date as another record: likely a pasted-over row; not added'})
            continue
        r2 = {k: v for k, v in r.items() if not k.startswith('_')}
        if bad_len:
            r2['length_meters'] = None
        r2.setdefault('status', '')
        if damaged(r2['cave_name']) or damaged(r2['source']):
            report['unmatched_wildcards'].append(r2['cave_name'])
        cur.append(r2)
        matched.add(id(r2))
        report['new'].append({'notes': r['_note'], 'rank': r['_rank'], 'cave': r['cave_name'], 'country': r['country'], 'depth_m': r['depth_meters'], 'len_m': r2['length_meters']})
        continue
    if r['date'] and ex.get('date') and r['date'] < ex['date']:
        report.setdefault('older_than_existing_skipped', []).append(r['cave_name'])
        continue
    diffs = {}
    for f in ('length_meters', 'depth_meters', 'type', 'source', 'date', 'county'):
        a, b = ex.get(f), r.get(f)
        if f == 'length_meters':
            if bad_len or b is None:
                continue
            if a is None or abs(float(a) - float(b)) > 0.5:
                diffs[f] = (a, b)
        elif f == 'depth_meters':
            if not b:
                continue
            if num(a) is None or abs(num(a) - num(b)) > 0.05:
                diffs[f] = (a, b)
        elif f == 'source':
            if b and not damaged(b) and a != b:
                diffs[f] = (a, b)
        elif f == 'date':
            if b and a != b:
                diffs[f] = (a, b)
        elif f == 'county':
            if b and not damaged(b) and a != b:
                diffs[f] = (a, b)
        elif f == 'type' and b and a != b:
            diffs[f] = (a, b)
    if diffs:
        report['changed'].append({'cave': ex['cave_name'], 'state': ex['state'], 'notes': r['_note'], 'diffs': diffs})
        for f, (a, b) in diffs.items():
            ex[f] = b
    if r['_note']:
        report['repaired'].append({'cave': r['cave_name'], 'notes': r['_note']})

stale = [c for c in cur if id(c) not in matched and num(c['depth_meters']) and num(c['depth_meters']) >= min(num(x['depth_meters']) for x in recs if num(x['depth_meters']))
         and c.get('status') != 'superseded']
for c in stale:
    c['status'] = 'superseded'
    c['comment'] = (c.get('comment') or '') + ' [Not in the current world deepest list as of import ' + datetime.date.today().isoformat() + '; hidden from rankings, kept in the data file.]'
mind = min(num(r['depth_meters']) for r in recs if num(r['depth_meters']))
report['marked_superseded'] = [{'cave': c['cave_name'], 'country': c['country'], 'depth_m': c['depth_meters'], 'date': c['date']} for c in stale]
report['depth_range_min'] = mind
out = os.path.join(repo, 'tools', 'import_report.json')
json.dump(report, open(out, 'w'), indent=1, default=str, ensure_ascii=False)
print({k: (len(v) if isinstance(v, list) else v) for k, v in report.items()})
if WRITE:
    json.dump(doc, open(cur_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    meta = json.load(open(os.path.join(repo, 'meta.json')))
    meta.update({'updated': datetime.date.today().isoformat(), 'caves': len(cur)})
    json.dump(meta, open(os.path.join(repo, 'meta.json'), 'w'), indent=1)
    print('written', len(cur))
