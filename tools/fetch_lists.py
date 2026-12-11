#!/usr/bin/env python3
"""Polite fetch of the cave-exploring.com list pages (slow, retries on rate limit)."""
import os, time, urllib.request, urllib.error, sys

B = 'https://cave-exploring.com/index.php/long-and-deep-caves-of-the-world/'
PAGES = ['usa-long-cave-list', 'usa-deep-caves', 'usa-domes-and-climbs', 'world-long-caves', 'world-deep-caves',
         'world-underwater-caves', 'world-lava-tubes', 'world-piping-caves', 'world-longest-sea-caves',
         'world-longest-gypsum-caves', 'longest-non-traditional-caves', 'world-deep-pits',
         'world-deepest-freefall-pits', 'world-largest-chamber-by-area', 'world-largest-chambers-by-volume',
         'world-largest-passages', 'longest-cave-formations-speleothems', 'world-longest-caves-by-country',
         'usa-long-caves-by-state']
D = (sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'src')).rstrip('/') + '/'
os.makedirs(D, exist_ok=True)
UA = 'Mozilla/5.0 (X11; Linux x86_64) CaveListUpdater (personal, low-rate)'

def good(p):
    return os.path.exists(p) and os.path.getsize(p) > 5000

PAUSE = int(os.environ.get('PAUSE', '240'))
START = int(os.environ.get('START_DELAY', '0'))
time.sleep(START)
for p in PAGES:
    out = D + p + '.html'
    if good(out):
        continue
    for attempt in range(8):
        try:
            req = urllib.request.Request(B + p + '/', headers={'User-Agent': UA})
            data = urllib.request.urlopen(req, timeout=60).read()
            if len(data) > 5000:
                open(out, 'wb').write(data)
                print('ok', p, len(data), flush=True)
                break
            print('limited', p, data[:40], flush=True)
        except urllib.error.HTTPError as e:
            wait = int(e.headers.get('Retry-After', '3600')) + 120 if e.code == 429 else 300
            print('http', e.code, p, 'waiting', wait, flush=True)
            time.sleep(wait)
            continue
        except Exception as e:
            print('err', p, e, flush=True)
        time.sleep(300)
    time.sleep(PAUSE)
print('done')
