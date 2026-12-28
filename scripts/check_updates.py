"""Update detector. Compares what the site holds with what each upstream source has published.

Writes status.js (window.STATUS) for the site footer. Exit code 1 when a source is stale,
overdue or a refresh job is failing, so the GitHub Actions run turns red and the owner is emailed.
States: current, stale (upstream has something newer), overdue (expected release not seen),
unchecked (source cannot be read from here), manual (refreshed by hand).
"""
import email.utils, datetime, json, re, sys, urllib.request
from pathlib import Path
from xml.etree import ElementTree as ET
from zoneinfo import ZoneInfo

from fetch_issue import FEED, WONK_CORNER_FEED, STOP, THEMES, WINDOW_HOURS

ROOT = Path(__file__).resolve().parent.parent
UA = {"User-Agent": "Mozilla/5.0 (compatible; update-detector)"}
GOV = "https://www.gov.uk"
REPO = "limabravocreates/universityinsight"
NOW = datetime.datetime.now(datetime.timezone.utc)
TODAY = NOW.date()


def get(url, tries=3):
    err = None
    for _ in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=45) as r:
                return r.read().decode("utf-8", "replace")
        except Exception as e:
            err = e
    raise err


def js_obj(name):
    t = (ROOT / name).read_text()
    return json.loads(t[t.index("=") + 1:].strip().rstrip(";"))


def row(id, name, state, have, upstream="", note=""):
    return {"id": id, "name": name, "state": state, "have": have, "upstream": upstream, "note": note}


def check_visa_monthly(ind):
    name = "Home Office monthly visa applications"
    try:
        coll = json.loads(get(GOV + "/api/content/government/collections/monthly-statistical-releases-on-migration"))
        docs = [d for d in coll["links"].get("documents", []) if "monthly-entry-clearance-visa-applications" in d.get("base_path", "")]
        newest = docs[0]
        have = ind["visa"]["title"]
        if ind["visa"]["page"].endswith(newest["base_path"]):
            nxt = ind["visa"].get("next", "")
            try:
                due = datetime.datetime.strptime(nxt, "%d %B %Y").date()
            except Exception:
                due = None
            if due and TODAY > due + datetime.timedelta(days=2):
                return row("visa_monthly", name, "overdue", have, "", "expected %s, not seen on GOV.UK" % nxt)
            return row("visa_monthly", name, "current", have, "", "next expected %s" % nxt)
        return row("visa_monthly", name, "stale", have, newest.get("title", newest["base_path"]), "newer release published")
    except Exception as e:
        return row("visa_monthly", name, "unchecked", "", "", "GOV.UK not readable: %s" % str(e)[:80])


def check_outcomes(ind):
    name = "Home Office visa outcomes by nationality (quarterly)"
    try:
        page = json.loads(get(GOV + "/api/content/government/statistical-data-sets/immigration-system-statistics-data-tables"))
        body = json.dumps(page)
        m = re.findall(r"https://assets\.publishing\.service\.gov\.uk/media/[^\"\\ ]+/entry-clearance-visa-outcomes-datasets-[^\"\\ ]+\.xlsx", body)
        have = (ind.get("outcomes") or {}).get("file", "")
        if not m:
            return row("visa_outcomes", name, "unchecked", have.split("/")[-1], "", "no dataset link found in GOV.UK content")
        if have in m:
            return row("visa_outcomes", name, "current", have.split("/")[-1], "", "latest quarterly file in use")
        return row("visa_outcomes", name, "stale", have.split("/")[-1], m[0].split("/")[-1], "newer quarterly file published")
    except Exception as e:
        return row("visa_outcomes", name, "unchecked", "", "", "GOV.UK not readable: %s" % str(e)[:80])


def check_ucas(ind):
    out = []
    n = TODAY.year if TODAY.month >= 7 else TODAY.year - 1
    for key, label, cyc, slug in (("june", "UCAS 30 June deadline", n, "30-june-deadline"), ("oct", "UCAS 15 October deadline", n + 1, "15-october-deadline")):
        have = (ind["ucas"].get(key) or {}).get("cycle")
        id_ = "ucas_" + key
        try:
            if have == cyc:
                out.append(row(id_, label, "current", "%s cycle" % have, "", "latest cycle in use"))
                continue
            url = "https://www.ucas.com/data-and-analysis/undergraduate-statistics-and-reports/ucas-undergraduate-releases/applicant-releases-for-%s-cycle/%s-cycle-applicant-figures-%s" % (cyc, cyc, slug)
            get(url, tries=1)
            out.append(row(id_, label, "stale", "%s cycle" % have, "%s cycle" % cyc, "new cycle release is published"))
        except Exception as e:
            code = str(e)
            state = "current" if "404" in code else "unchecked"
            out.append(row(id_, label, state, "%s cycle" % have, "", "%s cycle release not yet published" % cyc if state == "current" else "UCAS not readable: %s" % code[:60]))
    return out


def age_hours(iso):
    d = datetime.datetime.strptime(iso, "%Y-%m-%dT%H:%MZ").replace(tzinfo=datetime.timezone.utc)
    return (NOW - d).total_seconds() / 3600


UK = ZoneInfo("Europe/London")


def check_wonkhe_lead(issue):
    name = "Wonkhe lead story"
    have = issue["lead"]["d"]
    # The selector stores UTC dates. Recover the UK publication date from the feed
    # when the lead is still listed, so a BST midnight does not look like a day lag.
    lead_day = datetime.date.fromisoformat(have)
    eligible = []
    problems = []
    for url in (FEED, WONK_CORNER_FEED):
        try:
            entries = list(ET.fromstring(get(url)).iter("item"))
            if not entries:
                raise ValueError("no RSS items")
        except Exception as e:
            problems.append(str(e)[:80])
            continue
        for it in entries:
            title = (it.findtext("title") or "").strip()
            link = (it.findtext("link") or "").strip()
            try:
                day = email.utils.parsedate_to_datetime(it.findtext("pubDate")).astimezone(UK).date()
            except (TypeError, ValueError, OverflowError):
                continue
            if link and link.rstrip("/") == issue["lead"]["u"].rstrip("/"):
                lead_day = day
            if not title or not link.startswith("https://wonkhe.com/") or STOP.search(title):
                continue
            # Only stories inside the selector's own window can win, so anything older is not a miss.
            if (NOW - email.utils.parsedate_to_datetime(it.findtext("pubDate"))).total_seconds() > WINDOW_HOURS * 3600:
                continue
            desc = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", it.findtext("description") or "")).strip()
            if any(re.search(rx, title + " " + desc, re.I) for _, _, rx in THEMES):
                eligible.append(day)
    newest = max(eligible, default=None)
    if newest is not None and (gap := (newest - lead_day).days) >= 2:
        return row("wonkhe_lead", name, "stale", have, newest.isoformat(),
                   "lead trails the newest relevant publication day by %d days" % gap)
    if problems:
        return row("wonkhe_lead", name, "unchecked", have, "", "could not read both Wonkhe feeds")
    return None


def check_news():
    out = []
    try:
        issue = js_obj("issue.js")
        h = age_hours(issue["updated"])
        out.append(row("wonkhe", "Wonkhe issue of the day", "current" if h < 12 else "stale", issue["updated"], "", "checked every 3 hours" if h < 12 else "not refreshed for %.0f hours" % h))
        # A quiet publishing period is not a failed refresh. The independent check
        # above still alerts if the selector has not refreshed in 12 hours.
        try:
            lead_status = check_wonkhe_lead(issue)
            if lead_status:
                out.append(lead_status)
        except Exception as e:
            out.append(row("wonkhe_lead", "Wonkhe lead story", "unchecked", "", "", str(e)[:80]))
    except Exception as e:
        out.append(row("wonkhe", "Wonkhe issue of the day", "unchecked", "", "", str(e)[:80]))
    try:
        t = (ROOT / "news.js").read_text()
        m = re.search(r'"updated"\s*:\s*"([^"]+)"', t)
        if m:
            u = m.group(1)
            h = age_hours(u if "T" in u else u + "T23:59Z")
            out.append(row("news", "Sector headlines", "current" if h < 36 else "stale", u, "", "refreshed daily or better" if h < 36 else "not refreshed for %.0f hours" % h))
    except Exception as e:
        out.append(row("news", "Sector headlines", "unchecked", "", "", str(e)[:80]))
    return out


def check_hesa():
    name = "HESA student and finance data"
    try:
        sector = js_obj("data.js")["sector"]
        have = "Students %s; finance %s" % (max(sector["s"]), max(sector["f"]))
        return row("hesa", name, "manual", have, "", "refreshed by hand: HESA blocks automated downloads")
    except Exception as e:
        return row("hesa", name, "unchecked", "", "", str(e)[:80])


def check_actions():
    out = []
    for wf, label, limit in (("refresh-news.yml", "Refresh news job", 9), ("refresh-indicators.yml", "Refresh indicators job", 30)):
        try:
            j = json.loads(get("https://api.github.com/repos/%s/actions/workflows/%s/runs?per_page=10" % (REPO, wf)))
            runs = [r for r in j["workflow_runs"] if r["status"] == "completed" and r["event"] in ("schedule", "workflow_dispatch")]
            if not runs:
                out.append(row("job_" + wf, label, "overdue", "", "", "no completed run yet"))
                continue
            if wf == "refresh-indicators.yml":
                # This job runs the check itself. Judging it by its own previous run would keep it failing forever.
                out.append(row("job_" + wf, label, "current", NOW.strftime("%Y-%m-%dT%H:%M:%SZ"), "", "running now, every 3 hours"))
                continue
            last = runs[0]
            ok = [r for r in runs if r["conclusion"] == "success"]
            age = (NOW - datetime.datetime.strptime(ok[0]["updated_at"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=datetime.timezone.utc)).total_seconds() / 3600 if ok else 999
            # A cancelled run on its own is not a failed refresh: the job may have been cut off while the
            # previous cycle's data is still current. Staleness of the data is judged below, by the age of
            # the last success. A failed or timed-out run is a real problem and is reported as one.
            if last["conclusion"] in ("failure", "timed_out"):
                out.append(row("job_" + wf, label, "stale", "", "", "latest run %s" % last["conclusion"]))
            elif age > limit:
                out.append(row("job_" + wf, label, "overdue", "", "", "last success %.0f hours ago" % age))
            elif last["conclusion"] != "success":
                out.append(row("job_" + wf, label, "current", ok[0]["updated_at"], "",
                               "latest run %s, last success %.0f hours ago" % (last["conclusion"], age)))
            else:
                out.append(row("job_" + wf, label, "current", ok[0]["updated_at"], "", "last success %.0f hours ago" % age))
        except Exception as e:
            out.append(row("job_" + wf, label, "unchecked", "", "", str(e)[:80]))
    return out


def main():
    ind = js_obj("indicators/data.js")
    res = [check_visa_monthly(ind), check_outcomes(ind)] + check_ucas(ind) + check_news() + [check_hesa()] + check_actions()
    status = {"checked": NOW.strftime("%Y-%m-%dT%H:%MZ"), "sources": res}
    (ROOT / "status.js").write_text("window.STATUS=" + json.dumps(status, separators=(",", ":")) + ";\n")
    bad = [r for r in res if r["state"] in ("stale", "overdue")]
    for r in res:
        print("%-9s %-52s %s %s" % (r["state"], r["name"], r["have"], r["note"]))
    if bad:
        sys.exit("ATTENTION: %d source(s) not up to date: %s" % (len(bad), ", ".join(r["name"] for r in bad)))


if __name__ == "__main__":
    main()
