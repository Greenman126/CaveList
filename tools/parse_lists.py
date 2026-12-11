#!/usr/bin/env python3
"""Parse cave-exploring.com TablePress pages into rows (list of dict keyed by lowercase header)."""
import re, html, json, sys, unicodedata

def clean(t):
    t = html.unescape(re.sub(r'<[^>]+>', '', t))
    return re.sub(r'\s+', ' ', t.replace('\xa0', ' ')).strip()

def parse(path):
    s = open(path, errors='replace').read()
    m = re.search(r'<table[^>]*tablepress[^>]*>.*?</table>', s, flags=re.S)
    if not m:
        return None, []
    t = m.group(0)
    head = [clean(c) for c in re.findall(r'<th[^>]*>(.*?)</th>', t.split('</thead>')[0], flags=re.S)]
    rows = []
    body = t.split('<tbody', 1)[1]
    for r in re.findall(r'<tr.*?</tr>', body, flags=re.S):
        cells = [clean(c) for c in re.findall(r'<td[^>]*>(.*?)</td>', r, flags=re.S)]
        if cells:
            rows.append(dict(zip(head, cells)))
    return head, rows

def norm(s):
    s = unicodedata.normalize('NFD', s or '').lower()
    s = ''.join(c for c in s if unicodedata.category(c) != 'Mn')
    return re.sub(r'[^a-z0-9]+', ' ', s).strip()

if __name__ == '__main__':
    for p in sys.argv[1:]:
        h, r = parse(p)
        print(p, h, len(r))
        if r:
            print('  ', r[0])
