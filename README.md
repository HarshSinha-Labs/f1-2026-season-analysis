# 2026 Formula 1 Season Analysis

A season-analysis portfolio project combining data collection, cleaning, relational modeling, descriptive analysis, forecast backtesting, and dashboard/report generation. It treats forecasts as time-stamped hypotheses and compares them with later classified results.

## Project workflow

- Collect race, session, weather, pit-stop, and audience evidence from documented sources.
- Preserve source snapshots locally; normalize and validate tables with Python and SQL.
- Record field definitions, quality checks, source hashes, and transformation steps.
- Build Excel, HTML, Power BI/Tableau-ready, and report outputs locally.

## Public repository contents

This is a code-first release. The season data, source caches, forecasts, reports, workbooks, dashboards, and presentation are excluded from the public repository by default while item-level redistribution rights are reviewed. The local project contains the full research record; no data-rich artifact is represented here as cleared for public distribution.

## Reproduce locally

Install the Python dependencies with `python -m pip install -r requirements.txt`. Data collection and report building require network access and source-specific review. Follow the collection and build instructions in the scripts and project documentation; generated `data/` and `outputs/` stay local by default.

## Limitations

Descriptive seasonal comparisons do not establish that a regulation caused a performance or audience change. Forecast ranks are not calibrated probabilities. Treat every source's terms, measurement definitions, and coverage limits separately.

## License and data

MIT applies to original project code and documentation only. Third-party datasets, race statistics, reports, and generated artifacts are excluded; see [license scope](LICENSE_SCOPE.md) and the [publication review](docs/portfolio/GitHub_Publication_Review.md).

## Live interactive dashboard

Open the [interactive dashboard](https://vibe-coder-harsh.github.io/f1-2026-season-analysis/) in a browser. The dashboard includes a visible **Data credits** link with source notes and usage limits.

