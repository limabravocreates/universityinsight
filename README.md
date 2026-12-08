# University Insight

Pick a UK higher education provider, see its share of the UK market over time, benchmark it against the sector and screen it as a prospect. Built on HESA open data (CC BY 4.0, https://www.hesa.ac.uk).

Static site: `index.html`, `app.js`, `style.css`, `data.js` (generated), `news.js` (generated).

## News
`scripts/fetch_news.py` runs daily (`refresh-news.yml`): Google News RSS search per university (150 largest), kept only if the name is in the headline. Rule-based theme tags. If most lookups fail, `news.js` is left as it was. Google's feed terms say personal, non-commercial use, so keep this internal-tool scale.

## Data refresh (semi-automatic)
HESA publishes three files this site uses: students Table 1 (zip), finances Table 1 (csv), finances Table 6 (zip), at https://www.hesa.ac.uk/data-and-analysis. Student data comes out each December, finance in spring.

HESA sits behind a Cloudflare bot check. GitHub Actions runners get HTTP 403 from it (tested with plain download, headless Chromium and headed Chrome), so the download cannot be scheduled there. To refresh:
1. Download the three files in a normal browser into `raw/` (names: `students-table-1.zip`, `finances-table-1.csv`, `finances-table-6.zip`).
2. Run `python scripts/build_data.py`. It reproduced the original hand-built data exactly. It stops with an error if a column is missing or fewer than 200 providers have data.
3. Commit `data.js`.

The site reads the latest year in the data for students and finance separately, so a new year appears with no code change. `refresh-data.yml` is manual only and is kept in case HESA lifts the block.

## HESA release dates to act on
Source: https://www.hesa.ac.uk/data-and-analysis/upcoming (checked 8 Dec 2026). HESA confirms exact dates at least 4 weeks ahead and may move them, so re-check that page before each one. Official statistics publish at 09:30 UK time.

Used by this site:
- **15 Dec 2026**: Student data 2025/26 (Table 1). Refresh `students-table-1.zip`. This release changes CSV format: two CSVs per table (with and without metadata), alphabetical ordering of categories, longer table titles. `build_data.py` is untested on it, so check the provider count and that the latest year shows 2025/26.
- **8 Dec 2026**: Finance part 1, English providers only, financial years ending Aug 2025 to Mar 2026. Not a full UK picture, so it is not loaded. Do not mix it with the UK-wide 2024/25 figures.
- **April/May 2027 (provisional)**: Finance part 2, UK providers, years ending Jan to Jul 2026. This is the release that moves the site's finance year (`finances-table-1.csv`, `finances-table-6.zip`). Last one was 14 May 2026.

Not used by this site today (for reference): Staff data Jan 2027 (provisional); Business and Community Interaction Apr 2027; Graduate Outcomes May/June 2027; Estates Management Jul 2027; Discover Uni Sep/Oct 2027. Last year's student release was 27 Jan 2026 and the finance releases 2 Dec 2025 and 14 May 2026.

After each refresh, update the footer date and check the news job still runs.

## Not automatic
- The "Context from other public sources" box is hand-added.
- Pressure-signal thresholds and suggested offers are rules of thumb, not HESA output.
