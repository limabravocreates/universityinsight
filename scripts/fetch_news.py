#!/usr/bin/env python3
"""Refresh news.js: recent headlines per university from Google News RSS (no key needed).

Rules
- Looks up every provider with latest-year enrolments (up to TOP_N), one request each, politely paced. A provider with no matching headline gets a second, broader query.
- Keeps an item only if the provider's name (minus a leading 'The') appears in the headline.
- Keeps up to 5 newest items from the last 30 days per provider. Tags each by keyword (rule-based).
- Fail safe: a provider whose request fails keeps its previous items (up to 21 days old). If most requests
  fail the file is left untouched and the script exits with an error.
Output: news.js = window.NEWS = {ukprn: [{t,u,d,tag,src}]}; window.NEWS_META = {updated, checked, withNews, failed}
"""
import json, re, sys, time, pathlib, datetime, html, threading, urllib.request, urllib.parse, urllib.error
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime

ROOT = pathlib.Path(__file__).resolve().parent.parent
TOP_N = int(sys.argv[sys.argv.index('--top') + 1]) if '--top' in sys.argv else 400
# Pace requests rather than pausing after each provider: 1.0s between requests keeps the run inside the
# job's time limit while staying gentle on the public Google News feed. The old 3s per-provider pause,
# doubled for providers that needed the broader second query, is what pushed runs towards the 90 minute cap.
PACE = 1.0
# Hard budget for starting lookups. Anything not reached keeps its previous headlines and is reported as
# deferred, so a slow or throttled run still commits instead of being cancelled with nothing written.
BUDGET_MINUTES = 40
MAX_AGE, KEEP_AGE, PER_PROV = 30, 30, 5
UA = 'Mozilla/5.0 (compatible; UniversityInsight news refresh)'

TAGS = [
 ('cuts', r'redundanc|job cuts|cost[- ]sav|restructur|voluntary severance|cuts? to'),
 ('finance', r'deficit|financ|budget|surplus|insolven|credit rating|borrowing|bond'),
 ('intl', r'international student|visa|overseas student|non-eu|recruitment of international|international recruitment'),
 ('tne', r'transnational|overseas campus|branch campus|campus in (india|dubai|malaysia|china|egypt|nigeria)'),
 ('partner', r'partnership|partners with|joint venture|collaborat|memorandum|mou\b'),
 ('research', r'research|study finds|scientists|discover|breakthrough|trial'),
 ('funding', r'£\d.*(fund|grant|investment)|funding|grant|awarded'),
 ('studentsvc', r'student (experience|wellbeing|mental health|support|union)|accommodation|halls'),
 ('ai', r'\bai\b|artificial intelligence|machine learning|chatgpt'),
 ('governance', r'governance|vice-chancellor|chancellor|council|board|appoint|resign|investigation|inquiry'),
 ('cyber', r'cyber|data breach|hack|ransomware'),
 ('rank', r'ranking|league table|top \d+|rated|tef\b|ref\b'),
 ('outcomes', r'graduate (outcome|employ)|employability|dropout|continuation|student success'),
 ('recruit', r'applications|admissions|clearing|ucas|enrolment'),
 ('capital', r'new building|campus development|construction|masterplan|estate|£\d+m? (building|campus|centre)'),
 ('enterprise', r'spin-?out|startup|start-up|entrepreneur|innovation|enterprise'),
 ('engage', r'community|outreach|widening participation|public lecture|festival'),
 ('heritage', r'anniversary|history|heritage|archive|museum|founded'),
 ('strategy', r'strategy|strategic|future of|vision|plan'),
]


def tag_for(title):
    t = title.lower()
    for tag, rx in TAGS:
        if re.search(rx, t):
            return tag
    return None


def load_js(path, var):
    try:
        t = pathlib.Path(path).read_text()
        return json.loads(t[t.index('{'):t.rindex('}') + 1])
    except Exception:
        return {}


def core(name):
    n = re.sub(r'^the\s+', '', name.strip(), flags=re.I)
    return n


EXTRA_ALIASES = {}  # acronyms such as MMU are left out: they match other institutions worldwide


def aliases(name):
    """The name as written in HESA, plus the short forms headlines use ('Manchester Met', 'MMU')."""
    c = core(name)
    out = [c]
    if c.endswith(' University') and not c.startswith('University of'):
        b = c[:-len(' University')]
        if len(b.split()) >= 2:
            out.append(b)
            if 'Metropolitan' in b:
                out.append(b.replace('Metropolitan', 'Met'))
    out += EXTRA_ALIASES.get(c, [])
    return out


def name_in_title(nm, title):
    if len(title) > 200:
        return False  # long social-media posts mention names in passing
    return any(name_in_title1(a, title) for a in (nm if isinstance(nm, list) else [nm]))


def name_in_title1(nm, title):
    """True if nm appears in the title and is not the tail of a longer proper name
    (e.g. 'Open University' inside 'Allama Iqbal Open University')."""
    for m in re.finditer(re.escape(nm), title):
        if title[m.end():m.end() + 1].isalnum():
            continue  # 'London Met' inside 'London Metropolitan'
        if re.match(r'\s+(Police|Area|Line)\b', title[m.end():]):
            continue  # 'London Metropolitan Police' is not the university
        before = re.sub(r'(?i)\bthe\s*$', '', title[:m.start()]).rstrip(' ')
        if not before:
            return True
        if before[-1] in ',:;-–—(\'"‘“|':
            return True
        last = before.split(' ')[-1]
        if last[:1].isupper() and last.lower() not in ('at', 'in', 'to', 'by', 'of'):
            continue  # preceded by a capitalised word: probably a different institution
        return True
    return False


def fetch(name):
    q = '(' + ' OR '.join('"%s"' % a for a in aliases(name)) + ')'
    items = fetch_q(name, f'{q} when:{MAX_AGE}d')
    if not items:
        items = fetch_q(name, f'{q} UK university news when:{MAX_AGE}d')
    return items


_pace_lock = threading.Lock()
_pace_next = 0.0


def pace():
    """Start requests at least PACE seconds apart, whatever the latency of the previous one."""
    global _pace_next
    with _pace_lock:
        wait = _pace_next - time.monotonic()
        if wait > 0:
            time.sleep(wait)
        _pace_next = time.monotonic() + PACE


def fetch_q(name, q):
    url = 'https://news.google.com/rss/search?' + urllib.parse.urlencode({'q': q, 'hl': 'en-GB', 'gl': 'GB', 'ceid': 'GB:en'})
    req = urllib.request.Request(url, headers={'User-Agent': UA})
    raw = None
    for wait in (45, 120, None):  # rate limited or briefly unavailable (429, 5xx): wait, then retry
        try:
            pace()
            raw = urllib.request.urlopen(req, timeout=30).read()
            break
        except urllib.error.HTTPError as e:
            if wait is None or not (e.code == 429 or e.code >= 500):
                raise
            time.sleep(wait)
    root = ET.fromstring(raw)
    items = []
    key = core(name).lower()
    for it in root.iter('item'):
        title = html.unescape(it.findtext('title') or '')
        src_el = it.find('source')
        src = (src_el.text if src_el is not None else '') or ''
        if src and title.endswith(' - ' + src):
            title = title[: -len(src) - 3]
        if not name_in_title(aliases(name), title):
            continue  # relevance filter: provider name must be in the headline, as that university
        try:
            d = parsedate_to_datetime(it.findtext('pubDate')).astimezone(datetime.timezone.utc)
        except Exception:
            continue
        items.append({'t': title.strip(), 'u': it.findtext('link') or '', 'd': d.date().isoformat(), 'tag': tag_for(title), 'src': src})
    seen, out = set(), []
    for x in sorted(items, key=lambda x: x['d'], reverse=True):
        k = re.sub(r'\W+', '', x['t'].lower())[:60]
        if k in seen or not x['u']:
            continue
        seen.add(k)
        out.append(x)
    return out[:PER_PROV]


def main():
    data = load_js(ROOT / 'data.js', 'DATA')
    if not data:
        sys.exit('data.js missing or unreadable')
    ly = max(data['sector']['s'])
    provs = sorted(((p['s'][ly][0] or 0, pid, p['n']) for pid, p in data['prov'].items() if p['s'].get(ly) and p['s'][ly][0]), reverse=True)[:TOP_N]
    old = load_js(ROOT / 'news.js', 'NEWS')
    old_news = old.get('news', {}) if 'news' in old else old
    today = datetime.date.today()
    news, failed, ok, deferred = {}, 0, 0, 0
    started = time.monotonic()
    for i, (_, pid, name) in enumerate(provs):
        if time.monotonic() - started > BUDGET_MINUTES * 60:
            deferred = len(provs) - i
            print(f'Time budget reached: {deferred} providers keep their previous headlines', file=sys.stderr)
            for _, dpid, _ in provs[i:]:
                keep = [x for x in old_news.get(dpid, []) if (today - datetime.date.fromisoformat(x['d'])).days <= KEEP_AGE]
                if keep:
                    news[dpid] = keep
            break
        try:
            items = fetch(name)
            ok += 1
            if items:
                news[pid] = items
        except Exception as e:
            failed += 1
            print(f'{name}: {type(e).__name__} {e}', file=sys.stderr)
            keep = [x for x in old_news.get(pid, []) if (today - datetime.date.fromisoformat(x['d'])).days <= KEEP_AGE]
            if keep:
                news[pid] = keep
            if failed >= 10 and ok == 0:
                break
    # Coverage is refreshed lookups plus providers deliberately left on their previous headlines by the
    # budget. Only a run that mostly failed leaves news.js untouched.
    if ok + deferred < max(5, len(provs) * 0.5):
        sys.exit(f'Only {ok} of {len(provs)} lookups worked, leaving news.js unchanged')
    meta = {'updated': today.isoformat(), 'checked': len(provs), 'attempted': ok + failed, 'deferred': deferred,
            'withNews': sum(1 for k in news if k in {p[1] for p in provs}), 'failed': failed}
    (ROOT / 'news.js').write_text('window.NEWS = ' + json.dumps(news, ensure_ascii=False, separators=(',', ':')) + ';\nwindow.NEWS_META = ' + json.dumps(meta) + ';\n')
    print(meta)


if __name__ == '__main__':
    main()
