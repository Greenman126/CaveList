#!/usr/bin/env python3
"""Sanity checks for long.caves. Run from the repo root: python3 tools/check.py
Exit code 1 if anything is wrong. Used by .github/workflows/check.yml and before every push."""
import glob, json, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
problems = []


def bad(msg):
    problems.append(msg)


# 1. data files parse and have the fields the app needs
need = {'caves_data.json': ['cave_name', 'country', 'state', 'county', 'length_meters', 'depth_meters', 'type', 'source', 'date'],
        'pits_data.json': ['Cave', 'Name', 'Meters', 'Country', 'State', 'County'],
        'chambers_data.json': ['cave_name', 'country', 'data_type', 'area_m2', 'volume_million_m3'],
        'speleothems_data.json': ['feature', 'measure', 'meters', 'location']}
data = {}
for f, fields in need.items():
    try:
        data[f] = json.load(open(f, encoding='utf-8'))['data']
    except Exception as e:
        bad(f'{f}: cannot load ({e})'); continue
    for i, r in enumerate(data[f]):
        miss = [k for k in fields if k not in r]
        if miss:
            bad(f'{f}[{i}] {r.get("cave_name") or r.get("Cave")}: missing {miss}'); break
cv = data.get('caves_data.json', [])
if cv:
    if not all(r['cave_name'].strip() for r in cv):
        bad('caves_data.json: empty cave_name')
    for r in cv:
        for k in ('length_meters',):
            if r[k] not in (None, '') and not isinstance(r[k], (int, float)):
                bad(f'non-numeric {k}: {r["cave_name"]} = {r[k]!r}')
    keys = [(r['cave_name'], r['country'], r['state'], r['county']) for r in cv]
    if len(keys) != len(set(keys)):
        bad('duplicate cave records (same name/country/state/county)')
meta = json.load(open('meta.json'))
if cv and meta.get('caves') != len(cv):
    bad(f'meta.json says {meta.get("caves")} caves but caves_data.json has {len(cv)}: run the import/update with --write')

# 2. generated pages are up to date (rebuild and compare)
base = os.environ.get('SITE_BASE', 'https://greenman126.github.io/CaveList/')
before = subprocess.run(['git', 'status', '--porcelain'], capture_output=True, text=True).stdout
subprocess.run([sys.executable, 'tools/build_static.py'], check=True, capture_output=True, env=dict(os.environ, SITE_BASE=base))
after = subprocess.run(['git', 'status', '--porcelain'], capture_output=True, text=True).stdout
if before != after:
    bad('generated pages were out of date: run python3 tools/build_static.py and commit the result')

# 3. every internal link and asset resolves
for f in glob.glob('**/*.html', recursive=True):
    s = open(f, encoding='utf-8').read()
    for m in re.finditer(r'(?:href|src)="([^"#]+)', s):
        u = m.group(1)
        if u.startswith(base):
            p = u[len(base):]
        elif re.match(r'(https?:|mailto:|data:|/)', u):
            continue
        else:
            p = os.path.normpath(os.path.join(os.path.dirname(f), u))
        p = p.split('?')[0] or 'index.html'
        if not os.path.exists(p):
            bad(f'{f}: broken link {u}')
# 4. every sitemap URL has a file
for loc in re.findall(r'<loc>(.*?)</loc>', open('sitemap.xml').read()):
    p = loc[len(base):] if loc.startswith(base) else None
    if p is None:
        bad(f'sitemap URL not under SITE_BASE: {loc}')
    elif p and not os.path.exists(p):
        bad(f'sitemap URL has no file: {loc}')
# 5. app scripts parse (needs node; skipped if absent)
for js in ('app.js', 'caverbob.js'):
    try:
        subprocess.run(['node', '--check', js], check=True, capture_output=True)
    except FileNotFoundError:
        break
    except subprocess.CalledProcessError as e:
        bad(f'{js}: {e.stderr.decode()[:200]}')

if problems:
    print('PROBLEMS:'); [print(' -', p) for p in problems[:40]]; sys.exit(1)
print('all checks passed')
