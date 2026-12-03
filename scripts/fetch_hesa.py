#!/usr/bin/env python3
"""Download the three HESA source files into raw/. Exit 2 if HESA's bot protection blocks us.
Plain HTTP first; --browser uses a real headless Chromium (Playwright) which can pass the challenge."""
import sys, pathlib, urllib.request, urllib.error

RAW = pathlib.Path(__file__).resolve().parent.parent / 'raw'
BASE = 'https://www.hesa.ac.uk/data-and-analysis'
FILES = {'students-table-1.zip': f'{BASE}/students/table-1.zip',
         'finances-table-1.csv': f'{BASE}/finances/table-1.csv',
         'finances-table-6.zip': f'{BASE}/finances/table-6.zip'}
PAGES = {'students-table-1.zip': f'{BASE}/students/table-1', 'finances-table-1.csv': f'{BASE}/finances/table-1',
         'finances-table-6.zip': f'{BASE}/finances/table-6'}


def plain():
    for name, url in FILES.items():
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (benchmarker data refresh)'})
        try:
            data = urllib.request.urlopen(req, timeout=300).read()
        except urllib.error.HTTPError as e:
            print(f'{name}: HTTP {e.code} (likely bot challenge)', file=sys.stderr)
            return False
        if data[:15].lower().startswith(b'<!doctype html') or data[:5] == b'<html':
            print(f'{name}: got a web page, not data', file=sys.stderr)
            return False
        (RAW / name).write_bytes(data)
        print(f'{name}: {len(data):,} bytes')
    return True


def browser():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = b.new_context(user_agent='Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/124 Safari/537.36')
        page = ctx.new_page()
        for name, url in FILES.items():
            page.goto(PAGES[name], wait_until='domcontentloaded')
            page.wait_for_timeout(8000)  # let any challenge finish
            r = ctx.request.get(url, timeout=300000)
            body = r.body()
            if r.status != 200 or body[:5].lower() in (b'<!doc', b'<html'):
                print(f'{name}: status {r.status}, challenge not passed', file=sys.stderr)
                return False
            (RAW / name).write_bytes(body)
            print(f'{name}: {len(body):,} bytes')
        b.close()
    return True


if __name__ == '__main__':
    RAW.mkdir(exist_ok=True)
    ok = browser() if '--browser' in sys.argv else plain()
    sys.exit(0 if ok else 2)
