#!/usr/bin/env python3
"""Build indicators/data.js from public sources (standard library only).

Visa: Home Office "Monthly entry clearance visa applications" (GOV.UK content API, ODS tables).
UCAS: undergraduate applicant releases (June deadline for the latest full cycle, October deadline for the next cycle).
A source that fails to download keeps its previous block, so a partial outage never blanks the page.
"""
import csv, io, json, re, sys, zipfile, datetime, urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "indicators" / "data.js"
UA = {"User-Agent": "Mozilla/5.0 (compatible; leading-indicators-build)"}
GOV = "https://www.gov.uk"
MONTHS = ["January","February","March","April","May","June","July","August","September","October","November","December"]


def get(url, binary=False, tries=3):
    last = None
    for _ in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                b = r.read()
            return b if binary else b.decode("utf-8", "ignore")
        except Exception as e:  # noqa
            last = e
    raise last


def ods_rows(data):
    ns = {"t": "urn:oasis:names:tc:opendocument:xmlns:table:1.0", "o": "urn:oasis:names:tc:opendocument:xmlns:office:1.0",
          "x": "urn:oasis:names:tc:opendocument:xmlns:text:1.0"}
    z = zipfile.ZipFile(io.BytesIO(data))
    root = ET.fromstring(z.read("content.xml"))
    sheets = {}
    for tb in root.iter("{%s}table" % ns["t"]):
        name = tb.get("{%s}name" % ns["t"])
        rows = []
        for tr in tb.findall("t:table-row", ns):
            row = []
            for c in tr.findall("t:table-cell", ns):
                rep = int(c.get("{%s}number-columns-repeated" % ns["t"], "1"))
                v = c.get("{%s}value" % ns["o"])
                if v is None:
                    v = "".join("".join(p.itertext()) for p in c.findall("x:p", ns))
                else:
                    v = float(v)
                row.extend([v] * min(rep, 30))
            rows.append(row)
        sheets[name] = rows
    return sheets


def build_visa():
    coll = json.loads(get(GOV + "/api/content/government/collections/monthly-statistical-releases-on-migration"))
    docs = [d for d in coll["links"].get("documents", []) if "monthly-entry-clearance-visa-applications" in d.get("base_path", "")]
    if not docs:
        raise RuntimeError("no monthly visa release found")
    last = None
    for d in docs[:3]:  # newest first; fall back if the newest has no tables yet
        page = json.loads(get(GOV + "/api/content" + d["base_path"]))
        files = [a for a in page["details"].get("attachments", []) if str(a.get("url", "")).endswith(".ods")]
        if not files:
            continue
        sheets = ods_rows(get(files[0]["url"], binary=True))
        key = [k for k in sheets if k.startswith("Monthly_Vis")][0]
        rows = sheets[key]
        hdr = next(i for i, r in enumerate(rows) if r and r[0] == "Year")
        h = rows[hdr]
        ci = {n: i for i, n in enumerate(h)}
        out = []
        for r in rows[hdr + 1:]:
            if not r or not isinstance(r[0], float) or r[1] not in MONTHS:
                continue
            out.append({"y": int(r[0]), "m": MONTHS.index(r[1]) + 1,
                        "main": r[ci["Sponsored Study - Main applicants"]], "dep": r[ci["Sponsored Study - Dependants"]]})
        nxt = ""
        for rr in sheets.get("Contents", []):
            if rr and any(isinstance(x, str) and "Next planned update" in x for x in rr):
                pass
        cont = sheets.get("Contents", [])
        for rr in cont:
            for x in rr:
                if isinstance(x, str) and re.match(r"\d{1,2} [A-Z][a-z]+ \d{4}$", x):
                    nxt = x
        return {"rows": out, "published": page.get("first_published_at", "")[:10], "next": nxt,
                "page": GOV + d["base_path"], "title": page.get("title", "")}
    raise RuntimeError("no ODS table found")


def build_outcomes(prev):
    """Study visa outcomes by nationality from the quarterly Immigration system statistics (Vis_D02 dataset).
    Skips the 30 MB download when the dataset file is unchanged. Needs openpyxl (installed in the workflow)."""
    import collections
    page = json.loads(get(GOV + "/api/content/government/statistical-data-sets/immigration-system-statistics-data-tables"))
    body = page.get("details", {}).get("body", "")
    m = re.search(r'href="(https://assets\.publishing\.service\.gov\.uk/media/[^"]+/entry-clearance-visa-outcomes-datasets-[^"]+\.xlsx)"', body)
    if not m:
        raise RuntimeError("no outcomes dataset link")
    url = m.group(1)
    if prev and prev.get("file") == url:
        return prev
    import openpyxl, tempfile, os
    tmp = tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False)
    tmp.write(get(url, binary=True)); tmp.close()
    try:
        ws = openpyxl.load_workbook(tmp.name, read_only=True)["Data_Vis_D02"]
        rows = []
        for i, r in enumerate(ws.iter_rows(values_only=True)):
            if i >= 4 and r[5] == "Sponsored study" and r[7] == "Main Applicant" and r[8] in ("Issued", "Refused"):
                rows.append((r[1], r[2], r[8], int(r[9] or 0)))
    finally:
        os.unlink(tmp.name)
    qs = sorted({r[0] for r in rows}, key=lambda q: (int(q[:4]), q[-1]))
    cur, old = qs[-4:], qs[-8:-4]
    agg = collections.defaultdict(lambda: {"i": 0, "r": 0, "pi": 0, "pr": 0})
    trend = collections.defaultdict(lambda: {"i": 0, "r": 0})
    for q, n, o, v in rows:
        k = "i" if o == "Issued" else "r"
        if q in cur:
            agg[n][k] += v
        elif q in old:
            agg[n]["p" + k] += v
        if q in qs[-8:]:
            trend[q][k] += v
    out_rows = [{"n": n, "iss": a["i"], "ref": a["r"], "piss": a["pi"], "pref": a["pr"]} for n, a in agg.items() if a["i"] + a["r"] >= 200]
    out_rows.sort(key=lambda x: -(x["iss"] + x["ref"]))
    tot = {k: sum(a[k] for a in agg.values()) for k in ("i", "r", "pi", "pr")}
    return {"file": url, "page": GOV + "/government/statistical-data-sets/immigration-system-statistics-data-tables",
            "published": (page.get("first_published_at") or "")[:10], "updated": (page.get("public_updated_at") or "")[:10],
            "qs": cur, "prior_qs": old, "rows": out_rows,
            "total": {"iss": tot["i"], "ref": tot["r"], "piss": tot["pi"], "pref": tot["pr"]},
            "trend": [{"q": q, "iss": trend[q]["i"], "ref": trend[q]["r"]} for q in qs[-8:]]}


def ucas_release(cycle, slug):
    base = "https://www.ucas.com/data-and-analysis/undergraduate-statistics-and-reports/ucas-undergraduate-releases/applicant-releases-for-%s-cycle/%s" % (cycle, slug)
    html = get(base)
    m = re.search(r'href="(/media/\d+/download)"[^>]*>\s*(?:<[^>]+>\s*)*[^<]*CSVs', html)
    if not m:
        raise RuntimeError("no CSV link on " + base)
    z = zipfile.ZipFile(io.BytesIO(get("https://www.ucas.com" + m.group(1), binary=True)))
    return base, z


def read_csv(z, suffix):
    n = [x for x in z.namelist() if x.endswith(suffix + ".csv") and "/" not in x.replace("\\", "/").split(suffix)[0][-1:]]
    n = [x for x in z.namelist() if x.endswith(" - " + suffix + ".csv")]
    return list(csv.DictReader(io.StringIO(z.read(n[0]).decode("utf-8-sig"))))


def build_ucas():
    out = {}
    # latest full cycle at the June deadline (the broadest in-year read of demand)
    base, z = ucas_release(CYC_JUNE, "%s-cycle-applicant-figures-30-june-deadline" % CYC_JUNE)
    dom = read_csv(z, "Domicile")
    pc = read_csv(z, "UCAS provider category")
    series = {}
    for r in dom:
        if r["Age group"] == "All" and r["Gender"] == "All" and r["Domicile named country"] == "All":
            k = {"All|All": "all", "UK|All": "uk", "International|All": "intl", "International|Not EU": "noneu", "International|EU (excluding UK)": "eu"}.get(r["Domicile UK International"] + "|" + r["Domicile"])
            if k:
                series.setdefault(k, {})[int(r["Year"])] = int(r["Applicants"])
    cats = {}
    for r in pc:
        if r["Age group"] == "All" and r["Gender"] == "All" and r["Domicile"] in ("All", "Not EU"):
            cats.setdefault(r["UCAS provider category"], {}).setdefault(r["Domicile"], {})[int(r["Year"])] = int(r["Applicants"])
    out["june"] = {"cycle": int(CYC_JUNE), "series": series, "cats": cats, "page": base}
    # next cycle, 15 October deadline (Oxford, Cambridge, medicine, dentistry, veterinary only)
    try:
        base, z = ucas_release(CYC_OCT, "%s-cycle-applicant-figures-15-october-deadline" % CYC_OCT)
        s = {}
        for r in read_csv(z, "Domicile"):
            if r["Age group"] == "All" and r["Gender"] == "All" and r["Domicile named country"] == "All":
                k = {"All|All": "all", "UK|All": "uk", "International|All": "intl", "International|Not EU": "noneu", "International|EU (excluding UK)": "eu"}.get(r["Domicile UK International"] + "|" + r["Domicile"])
                if k:
                    s.setdefault(k, {})[int(r["Year"])] = int(r["Applicants"])
        out["oct"] = {"cycle": int(CYC_OCT), "series": s, "page": base}
    except Exception as e:
        print("October release not built:", e, file=sys.stderr)
    return out


def latest_cycles():
    """June release exists for cycle N after June of year N; the October release for cycle N+1 after October of year N."""
    t = datetime.date.today()
    n = t.year if t.month >= 7 else t.year - 1
    return str(n), str(n + 1)


CYC_JUNE, CYC_OCT = latest_cycles()


def main():
    prev = {}
    if OUT.exists():
        m = re.search(r"window\.IND=(\{.*\});?\s*$", OUT.read_text(), re.S)
        if m:
            prev = json.loads(m.group(1))
    new = dict(prev)
    for key, fn in (("visa", build_visa), ("ucas", build_ucas), ("outcomes", lambda: build_outcomes(prev.get("outcomes")))):
        try:
            new[key] = fn()
        except Exception as e:
            print("%s not updated: %s" % (key, e), file=sys.stderr)
    if "visa" not in new or "ucas" not in new:
        sys.exit("missing data and no previous copy")
    old_cmp = dict(prev); old_cmp.pop("built", None)
    same = old_cmp == {k: v for k, v in new.items() if k != "built"}
    new["built"] = prev.get("built") if same and prev.get("built") else datetime.date.today().isoformat()
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text("window.IND=" + json.dumps(new, separators=(",", ":")) + ";\n")
    v = new["visa"]["rows"][-1]
    print("visa through", v["y"], v["m"], "rows", len(new["visa"]["rows"]), "next", new["visa"]["next"])
    print("ucas june cycle", new["ucas"]["june"]["cycle"], "oct", new["ucas"].get("oct", {}).get("cycle"))


if __name__ == "__main__":
    main()
