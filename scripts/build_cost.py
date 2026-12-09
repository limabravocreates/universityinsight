"""Build cost.js (where the money goes) from HESA Finance Table 1.

Input:  raw/finances-table-1.csv, the same file build_data.py reads
        (https://www.hesa.ac.uk/data-and-analysis/finances/table-1.csv, CC BY 4.0).
        HESA blocks automated downloads, so download it in a normal browser.
Output: cost.js = window.COST = {year, cats, prov: {ukprn: [..7 values..]}, sector: [..7 values..]}
        Values are GBP thousands for the latest finance year in data.js, in this order:
        staff costs, other operating expenses, depreciation and amortisation,
        interest and other finance costs, restructuring costs, total expenditure, total income.
Rows with Year End Month = All are used (HESA repeats each provider-year under its own year-end
month and under All). The sector is the sum over the providers that appear in data.js, so it
covers the same provider set as the rest of the site.
"""
import csv, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MIN_PROVIDERS = 200
CATS = ['Staff costs', 'Other operating expenses', 'Depreciation and amortisation',
        'Interest and other finance costs', 'Restructuring costs', 'Total expenditure', 'Total income']

def num(s):
    s = (s or '').strip()
    if not s:
        return None
    neg = s.startswith('(') and s.endswith(')')
    try:
        v = float(re.sub(r'[(),\u00a3 ]', '', s))
    except ValueError:
        return None
    return -v if neg else v

def main(src=None):
    src = Path(src) if src else ROOT / 'raw' / 'finances-table-1.csv'
    data = json.loads((ROOT / 'data.js').read_text(encoding='utf-8').split('=', 1)[1].strip().rstrip(';'))
    year = sorted(data['sector']['f'])[-1]
    ids = {k for k, p in data['prov'].items() if p.get('f', {}).get(year)}
    prov = {}
    with open(src, encoding='utf-8-sig', newline='') as fh:
        rows = csv.reader(fh)
        for r in rows:
            if r and r[0] == 'UKPRN':
                break
        else:
            sys.exit('Header row (UKPRN) not found in ' + str(src))
        for r in rows:
            if len(r) < 10 or r[8] != 'All' or r[4] != year or r[7] not in CATS or r[0] not in ids:
                continue
            prov.setdefault(r[0], [None] * 7)[CATS.index(r[7])] = num(r[9])
    prov = {k: v for k, v in prov.items() if v[5] and v[5] > 0}
    if len(prov) < MIN_PROVIDERS:
        sys.exit('Only %d providers have expenditure for %s, expected 200+' % (len(prov), year))
    sector = [sum(v[i] or 0 for v in prov.values()) for i in range(7)]
    out = {'year': year, 'cats': CATS, 'prov': prov, 'sector': sector}
    (ROOT / 'cost.js').write_text('window.COST = ' + json.dumps(out, separators=(',', ':')) + ';\n', encoding='utf-8')
    print('cost.js written:', len(prov), 'providers,', year)

if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else None)
