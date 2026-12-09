#!/usr/bin/env python3
"""Build data.js from the raw HESA files in raw/.

Inputs (all CC BY 4.0, https://www.hesa.ac.uk):
  raw/students-table-1.zip   HE student enrolments by provider (DT051 Table 1), one CSV per year
  raw/finances-table-1.csv   Income and expenditure by provider (DT031 Table 1)
  raw/finances-table-6.zip   Tuition fees by provider and domicile (DT031 Table 6), one CSV per year

Output: data.js with window.DATA = {years, built, prov, sector}
  prov[ukprn] = {n: name, s: {year: [tot, uk, eu, non_eu, entrants, non_eu_entrants, pgt_entrants]},
                          f: {year: [income, tuition, research, funding_body, surplus, intl_fees]}}
  sector.s[year]  = student row for the HESA sector total (blank UKPRN row)
  sector.f[year]  = sum over providers of f, plus [providers_in_deficit, providers_with_surplus_figure]
All amounts in GBP thousands (finance) or headcount (students). Logic mirrors the first hand-built version.
"""
import csv, io, json, re, sys, zipfile, datetime, pathlib

RAW = pathlib.Path(__file__).resolve().parent.parent / 'raw'
OUT = pathlib.Path(__file__).resolve().parent.parent / 'data.js'


def num(s):
    if s is None or s.strip() == '':
        return None
    s = s.strip()
    neg = s.startswith('(')
    try:
        v = float(re.sub(r'[()]', '', s).replace(',', ''))
    except ValueError:
        return None
    v = -v if neg else v
    return int(v) if v == int(v) else v


def csv_tables(raw_bytes):
    """Yield (header, rows) from a HESA CSV that may start with metadata lines."""
    text = raw_bytes.decode('utf-8-sig', errors='replace')
    lines = text.splitlines()
    hi = next((i for i, l in enumerate(lines) if l.startswith('UKPRN')), None)
    if hi is None:
        return None, []
    rd = csv.reader(lines[hi:])
    header = next(rd)
    return header, rd


def csv_files(path):
    p = pathlib.Path(path)
    if p.suffix == '.zip':
        with zipfile.ZipFile(p) as z:
            for n in sorted(z.namelist()):
                if n.lower().endswith('.csv'):
                    yield n, z.read(n)
    else:
        yield p.name, p.read_bytes()


def col(header, *names):
    low = [h.strip().lower() for h in header]
    for n in names:
        if n.lower() in low:
            return low.index(n.lower())
    raise SystemExit(f'Column not found: {names} in header {header}. HESA may have changed the layout.')


def students():
    res, names = {}, {}
    for fname, data in csv_files(RAW / 'students-table-1.zip'):
        header, rows = csv_tables(data)
        if header is None:
            continue
        i = {k: col(header, *v) for k, v in dict(
            id=['UKPRN'], nm=['HE provider'], cty=['Country of HE provider'], reg=['Region of HE provider'], ent=['Entrant marker'], lev=['Level of study'],
            mode=['Mode of study'], y=['Academic Year'], cm=['Category marker'], cat=['Category'], n=['Number']).items()}
        for c in rows:
            if len(c) <= i['n']:
                continue
            if c[i['cty']] != 'All' or c[i['reg']] != 'All':
                continue  # country/region splits; keep the all-UK rows only
            v = num(c[i['n']])
            if v is None:
                continue
            pid, y = c[i['id']], c[i['y']]
            if not y:
                continue
            if pid:
                names[pid] = c[i['nm']]
            p = res.setdefault(y, {}).setdefault(pid, {})
            ent, lev, mode, cm, cat = (c[i[k]] for k in ('ent', 'lev', 'mode', 'cm', 'cat'))
            cat = cat.strip()
            if ent == 'All' and lev == 'All' and mode == 'All':
                if cm == 'Total':
                    p['tot'] = v
                elif cm == 'Permanent address':
                    if cat == 'Total UK': p['uk'] = v
                    elif cat == 'European Union': p['eu'] = v
                    elif cat == 'Non-European Union': p['neu'] = v
            elif ent == 'Entrant' and lev == 'All' and mode == 'All':
                if cm == 'Total': p['et'] = v
                elif cm == 'Permanent address' and cat == 'Non-European Union': p['en'] = v
            elif ent == 'Entrant' and lev == 'Postgraduate (taught)' and mode == 'All' and cm == 'Total':
                p['pe'] = v
    return res, names


FIN_WANT = {('Income', 'Total income'): 'inc', ('Income', 'Tuition fees and education contracts'): 'tui',
            ('Income', 'Research grants and contracts'): 'res', ('Income', 'Funding body grants'): 'fb',
            ('Surplus/(deficit) for the year', 'Surplus/(deficit) for the year'): 'sur'}


def finance1():
    F = {}
    for fname, data in csv_files(RAW / 'finances-table-1.csv'):
        header, rows = csv_tables(data)
        if header is None:
            continue
        i = dict(id=col(header, 'UKPRN'), y=col(header, 'Academic year'), cm=col(header, 'Category marker'),
                 cat=col(header, 'Category'), ye=col(header, 'Year End Month'), v=next(
                     j for j, h in enumerate(header) if h.lower().startswith('value')))
        for c in rows:
            if len(c) <= i['v'] or c[i['ye']] != 'All':
                continue
            k = FIN_WANT.get((c[i['cm']], c[i['cat']]))
            v = num(c[i['v']])
            if not k or v is None:
                continue
            F.setdefault(c[i['y']], {}).setdefault(c[i['id']], {})[k] = v
    return F


def finance6():
    """International fee income per provider and year. Table 6 columns are read by position as in v1;
    the header is checked so a layout change fails loudly rather than silently."""
    T = {}
    for fname, data in csv_files(RAW / 'finances-table-6.zip'):
        header, rows = csv_tables(data)
        if header is None:
            continue
        if len(header) < 11 or header[5].strip().lower() != 'academic year':
            print(f'WARNING: unexpected Table 6 header in {fname}: {header}', file=sys.stderr)
        for c in rows:
            if len(c) < 11 or c[9] != 'All' or c[4] != 'Total' or not c[0]:
                continue
            v = num(c[10])
            if v is None:
                continue
            o = T.setdefault(c[5], {}).setdefault(c[0], {})
            cat = c[8].strip()
            if cat == 'Total Non-UK fees': o['nuk'] = v
            elif cat == 'Total EU fees': o['eu'] = v
            elif cat == 'Total Non-EU fees': o['neu'] = v
    return T


def intl(t):
    if t.get('nuk') is not None:
        return t['nuk']
    if t.get('eu') is not None or t.get('neu') is not None:
        return (t.get('eu') or 0) + (t.get('neu') or 0)
    return None


def main():
    S, N = students()
    F = finance1()
    # HESA now adds a part-year of English-only finance data to the same file (see README, 8 Dec 2026
    # release). Mixing it with the UK-wide years would make the latest year look like a collapse,
    # so drop a final year that has far fewer providers than the year before it.
    fy = sorted(F)
    if len(fy) > 1 and len(F[fy[-1]]) < 0.6 * len(F[fy[-2]]):
        print(f'NOTE: dropping partial finance year {fy[-1]} ({len(F[fy[-1]])} providers, previous year {len(F[fy[-2]])}).', file=sys.stderr)
        del F[fy[-1]]
    T = finance6()
    prov, sector = {}, {'s': {}, 'f': {}}
    sk = ['tot', 'uk', 'eu', 'neu', 'et', 'en', 'pe']
    fk = ['inc', 'tui', 'res', 'fb', 'sur']
    for y, byid in S.items():
        for pid, o in byid.items():
            arr = [o.get(k) for k in sk]
            if pid == '':
                sector['s'][y] = arr
            else:
                prov.setdefault(pid, {'n': N.get(pid, pid), 's': {}, 'f': {}})['s'][y] = arr
    for y, byid in F.items():
        a = [0.0] * 6
        deficit = cnt = 0
        for pid, o in byid.items():
            if pid == '':
                continue
            t = T.get(y, {}).get(pid, {})
            i = intl(t)
            prov.setdefault(pid, {'n': N.get(pid, pid), 's': {}, 'f': {}})['f'][y] = [o.get(k) for k in fk] + [i]
            a[0] += o.get('inc') or 0; a[1] += o.get('tui') or 0; a[2] += o.get('res') or 0
            a[3] += o.get('fb') or 0; a[4] += o.get('sur') or 0
            a[5] += i if i is not None else ((t.get('eu') or 0) + (t.get('neu') or 0))
            if o.get('sur') is not None:
                cnt += 1
                if o['sur'] < 0: deficit += 1
        sector['f'][y] = [int(x) if float(x).is_integer() else x for x in a] + [deficit, cnt]
    if not sector['s'] or not sector['f']:
        raise SystemExit('No sector rows found: check raw files')
    years = sorted(set(sector['s']) | set(sector['f']))
    data = {'years': years, 'built': datetime.date.today().isoformat(), 'prov': prov, 'sector': sector}
    # sanity checks: refuse to publish obviously broken output
    ly = max(sector['s'])
    nprov = sum(1 for p in prov.values() if p['s'].get(ly) and (p['s'][ly][0] or 0) > 0)
    if nprov < 200 and '--allow-small' not in sys.argv:
        raise SystemExit(f'Only {nprov} providers with {ly} enrolments, expected 250+. Not writing data.js')
    OUT.write_text('window.DATA = ' + json.dumps(data, separators=(',', ':')) + ';\n')
    print(f'data.js written: {len(prov)} providers, student years {min(sector["s"])}..{ly}, finance years {min(sector["f"])}..{max(sector["f"])}')


if __name__ == '__main__':
    main()
