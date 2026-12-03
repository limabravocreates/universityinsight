# University Insight

Pick a UK higher education provider, see its share of the UK market over time, benchmark it against the sector and screen it as a prospect. Built on HESA open data (CC BY 4.0, https://www.hesa.ac.uk).

Static site: `index.html`, `app.js`, `style.css`, `data.js` (generated), `news.js` (hand-collected snapshot).

## News
`scripts/fetch_news.py` runs daily (`refresh-news.yml`): Google News RSS search per university (150 largest), kept only if the name is in the headline. Rule-based theme tags. If most lookups fail, `news.js` is left as it was. Google's feed terms say personal, non-commercial use, so keep this internal-tool scale.

## Data refresh (semi-automatic)
HESA publishes three files this site uses: students Table 1 (zip), finances Table 1 (csv), finances Table 6 (zip), at https://www.hesa.ac.uk/data-and-analysis. Student data comes out each December, finance in spring.

HESA sits behind a Cloudflare bot check. GitHub Actions runners get HTTP 403 from it (tested with plain download, headless Chromium and headed Chrome), so the download cannot be scheduled there. To refresh:
1. Download the three files in a normal browser into `raw/` (names: `students-table-1.zip`, `finances-table-1.csv`, `finances-table-6.zip`).
2. Run `python scripts/build_data.py`. It reproduced the original hand-built data exactly. It stops with an error if a column is missing or fewer than 200 providers have data.
3. Commit `data.js`.

The site reads the latest year in the data for students and finance separately, so a new year appears with no code change. `refresh-data.yml` is manual only and is kept in case HESA lifts the block.

## Not automatic
- The "Context from other public sources" box is hand-added.
- Pressure-signal thresholds and suggested offers are rules of thumb, not HESA output.
