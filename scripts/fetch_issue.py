"""Pick the lead sector issue of the day from Wonkhe's public RSS feed.

Output: issue.js = window.ISSUE = {updated, source, lead:{t,u,d,desc,theme}, also:[{t,u,d}]}
Selection is rule-based: keyword themes weighted by how much they matter to a university
business-development conversation, plus a recency bonus. It is not an editorial judgement.
If the feed cannot be read, issue.js is left as it was.
"""
import json, re, sys, urllib.request, xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FEED = 'https://wonkhe.com/feed'
WONK_CORNER_FEED = 'https://wonkhe.com/wonk-corner/feed'
THEMES = [
    ('finance', 6, r'provider exit|market exit|insolven|bankrupt|financial (?:sustainab|health|risk|position|stress)|deficit|redundanc|cuts?\b|job losses|at risk|going bust|restructur|cash'),
    ('intl', 6, r'international (?:student|recruit|fee|market|income)|overseas|visa|immigration|graduate route|levy|dependants|cas allocation'),
    ('demand', 6, r'ucas|applicants?\b|acceptances?|end of cycle|clearing|recruitment (?:round|cycle)|entrants'),
    ('fees', 5, r'tuition fee|fee cap|fee rise|fee increase|maintenance (?:loan|grant)|student loan|spending review|funding (?:settlement|cut|gap|model)|per[- ]student'),
    ('research', 3, r'research funding|ukri|\bref\b|research england|quality-related|\bqr\b'),
    ('workforce', 3, r'\bucu\b|strike|industrial action|pay (?:offer|deal|award)|pensions?|\busS\b|staff costs'),
    # Match outcome measures, work-based degree pathways, and employment research rather than general skills commentary.
    ('employment', 3, r'\bgraduate outcomes\b|\b(?:sandwich (?:course|placement)s?|degree apprenticeships?)\b|'
     r'\A(?=.*\b(?:skills england|employer skills survey|labour market statistics|new (?:research|survey|data|figures)|research (?:finds|shows))\b)'
     r'.*\bgraduate (?:jobs?|employment|unemployment|hiring|recruitment|employability|earnings)\b'),
    ('student_support', 2, r'\b(?:childcare grants?|student parents?|students with (?:children|parental responsibilities))\b|'
     r'\b(?:having|have) (?:more |a |any )?(?:children|child|baby)\b.{0,75}\bstudents?\b|'
     r'\bstudents?\b.{0,55}\b(?:childcare (?:funding|support|grants?)|(?:maternity|parental) (?:leave|pay))\b'),
    ('regulation', 2, r'\bofs\b|office for students|regulat|nao\b|national audit|dfe|department for education|white paper|post-16|\bstatutory duty of care\b|\b(?:higher education|university|universities|students?)\b.{0,55}\bduty of care\b|\bduty of care\b.{0,55}\b(?:higher education|university|universities|students?)\b'),
]
STOP = re.compile(r'\b(podcast|jobs? of the week|events?|webinar|newsletter|sponsored)\b', re.I)

# How far back a story stays eligible. Wide enough that the newest relevant story still wins
# during a quiet period such as the winter break, while app.js falls back to the NAO card past 7 days.
WINDOW_HOURS = 168

POSTCARD = re.compile(r'^higher education postcard\b', re.I)
NEW_CONSULTATION = re.compile(
    r'\b(?:ofs|office for students|dfe|department for education|ukri)\b.{0,45}'
    r'\b(?:launch(?:es|ed)?|open(?:s|ed)?|publish(?:es|ed)?)\s+(?:(?:a|an|new|its|the|public)\s+){0,3}consultation\b',
    re.I,
)

def get(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'UniversityInsight/1.0 (news-refresh; public feed)'})
    return urllib.request.urlopen(req, timeout=30).read()

def main():
    try:
        root = ET.fromstring(get(FEED))
    except Exception as e:
        print('Feed not readable, leaving issue.js as it was:', e); return 0
    # Wonk Corner has its own RSS; the main feed does not carry these policy dispatches.
    # Keep the main-feed refresh working if the secondary feed has a temporary outage.
    entries = list(root.iter('item'))
    try:
        entries.extend(ET.fromstring(get(WONK_CORNER_FEED)).iter('item'))
    except Exception as e:
        print('Wonk Corner feed not readable, using the main feed only:', e)
    now = datetime.now(timezone.utc)
    items, seen = [], set()
    for it in entries:
        t = (it.findtext('title') or '').strip(); u = (it.findtext('link') or '').strip()
        desc = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', it.findtext('description') or '')).strip()
        try: d = parsedate_to_datetime(it.findtext('pubDate')).astimezone(timezone.utc)
        except Exception: continue
        if not t or not u.startswith('https://wonkhe.com/') or STOP.search(t): continue
        key = u.rstrip('/')
        if key in seen: continue
        seen.add(key)
        text = t + ' ' + desc
        best, theme = 0, None
        for name, w, rx in THEMES:
            n = len(re.findall(rx, text, re.I))
            if n and w * min(n, 2) > best: best, theme = w * min(n, 2), name
        # Give formal consultation launches extra weight without overriding high-scoring stories.
        if NEW_CONSULTATION.search(text): best += 5
        age = (now - d).total_seconds() / 3600
        items.append({'t': t, 'u': u, 'd': d.strftime('%Y-%m-%d'), 'desc': desc, 'theme': theme, 'score': best + (3 if age <= 36 else 1 if age <= 72 else 0), 'age': age, 'pub': it.findtext('pubDate'), 'postcard': bool(POSTCARD.search(t))})
    if len(items) < 5:
        print('Too few items, leaving issue.js as it was'); return 0
    try:
        from zoneinfo import ZoneInfo
        uk = ZoneInfo('Europe/London')
    except Exception:
        uk = timezone.utc
    wide = [i for i in items if i['age'] <= WINDOW_HOURS] or items[:5]
    themed = [i for i in wide if i['theme']]
    if themed:
        # Freshness first: the newest UK publication day with a relevant story wins, so yesterday's
        # high-scoring story cannot hold the lead over today's. Theme score decides within the day.
        for i in themed:
            i['day'] = parsedate_to_datetime(i['pub']).astimezone(uk).date().isoformat()
        newest_day = max(i['day'] for i in themed)
        pool = [i for i in themed if i['day'] == newest_day]
    else:
        # Nothing relevant inside the window. Fall back to the newest relevant story anywhere on the
        # feed, not to the newest item of any kind, so an off-brief piece (another country's domestic
        # student politics, say) cannot lead a UK higher education card. app.js shows the NAO card while
        # that older lead is past its own window.
        older = [i for i in items if i['theme']]
        if older:
            for i in older:
                i['day'] = parsedate_to_datetime(i['pub']).astimezone(uk).date().isoformat()
            newest_day = max(i['day'] for i in older)
            pool = [i for i in older if i['day'] == newest_day]
        else:
            pool = wide
    # Within the publication day, substantive articles outrank recurring postcards.
    pool.sort(key=lambda i: (i['postcard'], -i['score'], i['age']))
    lead = pool[0]
    wide.sort(key=lambda i: (-i['score'], i['age']))
    also = [i for i in wide if i is not lead and i['theme']][:2]
    out = {'updated': now.strftime('%Y-%m-%dT%H:%MZ'), 'source': 'https://wonkhe.com/',
           'lead': {k: lead[k] for k in ('t', 'u', 'd', 'desc', 'theme')},
           'also': [{k: i[k] for k in ('t', 'u', 'd')} for i in also]}
    (ROOT / 'issue.js').write_text('window.ISSUE = ' + json.dumps(out, ensure_ascii=False, separators=(',', ':')) + ';\n')
    print('Lead:', lead['t'], '|', lead['theme'], lead['score'])
    return 0

if __name__ == '__main__':
    sys.exit(main())
