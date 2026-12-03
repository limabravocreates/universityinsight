# University Insight

Pick a UK higher education provider, see its share of the UK market over time, benchmark it against the sector and screen it as a prospect. Built on HESA open data (CC BY 4.0, https://www.hesa.ac.uk).

Static site: `index.html`, `app.js`, `style.css`, `data.js` (generated), `news.js` (hand-collected snapshot).

## News
`scripts/fetch_news.py` runs daily (`refresh-news.yml`): Google News RSS search per university (150 largest), kept only if the name is in the headline. Rule-based theme tags. If most lookups fail, `news.js` is left as it was. Google's feed terms say personal, non-commercial use, so keep this internal-tool scale.

## Data refresh
`scripts/fetch_hesa.py` downloads three HESA files (students Table 1, finances Table 1, finances Table 6). `scripts/build_data.py` turns them into `data.js`. The GitHub Action `refresh-data.yml` runs this daily and commits only when the data changed.

HESA sits behind a bot challenge. The Action tries a plain download, then a headless browser. If both are blocked the run fails and the site keeps its previous data. Fallback: download the three files by hand into `raw/` and run `python scripts/build_data.py`, or upload them and run the workflow.

The site reads the latest year in the data for students and finance separately, so a new student year appears without any code change. Finance for a year usually publishes months after students.

## Not automatic
- The "Context from other public sources" box is hand-added.
- Pressure-signal thresholds and suggested offers are rules of thumb, not HESA output.
