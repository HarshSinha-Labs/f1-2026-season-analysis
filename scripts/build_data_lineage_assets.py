#!/usr/bin/env python3
"""Build a checksum inventory and stepwise transformation register."""
from __future__ import annotations

import csv
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "data" / "documentation"
AS_OF = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def csv_rows(path: Path) -> int:
    with path.open("r", encoding="utf-8-sig", newline="") as stream:
        return max(sum(1 for _ in csv.reader(stream)) - 1, 0)


def json_top_level_rows(path: Path) -> tuple[str, str]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (UnicodeError, json.JSONDecodeError):
        return "JSON object or invalid JSON", "Not counted; original payload retained"
    if isinstance(data, list):
        return "JSON array", str(len(data))
    if isinstance(data, dict):
        return "JSON object", "Not counted; nested API structure retained"
    return type(data).__name__, "Not counted"


def write_csv(path: Path, headers: list[str], rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=headers, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def build_manifest() -> list[dict]:
    roots = ["data/raw", "data/processed", "data/research", "data/powerbi_ready", "data/validation", "data/documentation", "scripts"]
    paths: list[Path] = []
    for folder in roots:
        base = ROOT / folder
        if base.exists():
            paths.extend(
                p for p in base.rglob("*")
                if p.is_file() and "__pycache__" not in p.parts and p.suffix.lower() != ".pyc"
            )
    paths.extend(ROOT / name for name in ("source-register.csv", "analysis_queries.sql", "data_dictionary.md", "powerbi_model_guide.md", "README.md", "validation_report.md", "requirements.txt") if (ROOT / name).is_file())
    rows = []
    for path in sorted(set(paths)):
        rel = path.relative_to(ROOT).as_posix()
        if rel == "data/documentation/source_file_manifest.csv":
            continue
        digest = hashlib.sha256()
        with path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
        suffix = path.suffix.lower()
        structure, record_count = "File", "Not applicable"
        if suffix == ".csv":
            structure, record_count = "CSV table", str(csv_rows(path))
        elif suffix == ".json":
            structure, record_count = json_top_level_rows(path)
        rows.append({
            "inventory_as_of_utc": AS_OF,
            "relative_path": rel,
            "data_layer": rel.split("/")[1] if rel.startswith("data/") else ("project code" if rel.startswith("scripts/") else "project documentation"),
            "file_type": suffix.lstrip(".").upper() or "UNKNOWN",
            "structure": structure,
            "record_count_or_note": record_count,
            "file_size_bytes": path.stat().st_size,
            "sha256": digest.hexdigest(),
            "preservation_note": "Original snapshot: do not edit in place" if rel.startswith("data/raw/") else "Generated or maintained project file",
        })
    return rows


def build_transform_log() -> list[dict]:
    steps = [
        ("T01", "Raw archive", "Jolpica 2026 paginated result, qualifying, Sprint and standings JSON", "Retained source response snapshots", "Keep downloaded API responses unchanged under data/raw; preserve endpoint and page offset in filenames. No cleaning or field mapping occurs in the archive step.", "data/raw/2026_*.json", "Response inventory and SHA-256 checksums appear in the source manifest", "Use the normalized tables from these exact snapshots with python scripts/normalize_jolpica_2026.py"),
        ("T02", "Collection", "Jolpica 2025 results, qualifying, Sprint and standings endpoints", "scripts/collect_jolpica_2025_baseline.py", "Read cached pages or fetch by offset; flatten nested Race, Circuit, Driver and Constructor fields into one row per driver-event; retain source identifiers and status fields.", "data/raw/jolpica_2025/*.json -> data/processed/*_2025.csv", "2025 race, qualifying and Sprint row counts; original pages preserved", "python scripts/collect_jolpica_2025_baseline.py"),
        ("T03", "Collection", "OpenF1 race-session endpoints for 2025 and 2026", "scripts/collect_openf1_race_data.py", "Filter to completed, non-cancelled races at the documented UTC cutoff; sort sessions chronologically; add event/session keys and metadata; union endpoint fields into normalized CSV columns; preserve absent endpoint combinations as empty raw arrays where returned.", "data/raw/openf1_<year>/<session_key>/*.json -> data/processed/race_*_<year>.csv", "Per-session endpoint counts in session manifest; raw response JSON retained; OpenF1 is unofficial", "python scripts/collect_openf1_race_data.py [2025|2026]"),
        ("T04", "2026 normalization and sorting", "Retained 2026 Jolpica JSON pages and standings snapshots", "scripts/normalize_jolpica_2026.py", "Flatten nested event, circuit, driver, constructor, timing and standings fields into analysis columns; retain source IDs and status text; keep missing API fields blank; sort race, qualifying and Sprint rows by round then classification/grid, and standings by position.", "data/processed/race_results_2026.csv; qualifying_results_2026.csv; sprint_results_2026.csv; driver and constructor standings snapshots", "Each output row count is checked against MRData.total; duplicate event-driver keys fail; point totals reconcile to the matching standings round", "python scripts/normalize_jolpica_2026.py; then python scripts/build_derived_tables.py"),
        ("T05", "Derived metric", "Race grid and finish positions", "scripts/build_derived_tables.py", "Convert only digit-only grid/finish values to numbers; leave non-numeric or unavailable positions blank; calculate grid minus finish so positive values indicate places gained.", "data/processed/grid_to_finish_delta_2026.csv", "Position markers retained in source table; blank numeric deltas stay missing", "python scripts/build_derived_tables.py"),
        ("T06", "Derived metric", "Grand Prix and Sprint points by driver/team and round", "scripts/build_derived_tables.py", "Aggregate completed rounds chronologically; add Sprint and Grand Prix points; calculate cumulative driver and constructor totals.", "data/processed/driver_points_progression_2026.csv; constructor_points_progression_2026.csv", "Latest cumulative points reconcile exactly to standings snapshots from the same round; stale or mixed-round snapshots fail explicitly", "python scripts/build_derived_tables.py"),
        ("T07", "Event comparison", "2025 and 2026 race result and session aggregates", "scripts/build_season_comparison.py", "Match shared circuit labels; maintain event-level comparison grain; summarize counts and sample means per event; preserve unmatched events and sample limitations.", "data/processed/season_comparison_event_2025_2026.csv; season_comparison_summary_2025_2026.csv", "Matched event count and season-level summary are reported; comparison is descriptive, not causal", "python scripts/build_season_comparison.py"),
        ("T08", "Pit review", "Stationary pit durations and pit-lane durations", "scripts/build_pit_stop_review.py", "Keep stationary stop seconds separate from pit-lane time; flag long durations and extreme lane-time candidates for manual review; do not infer a mechanical cause from duration alone.", "data/processed/pit_stop_review_candidates_2026.csv; pit_lane_duration_exceptions_2026.csv", "Candidate queue size documented; long duration is only a review flag", "python scripts/build_pit_stop_review.py"),
        ("T09", "Context join", "Pit visits, same-session weather observations, and driver tyre stints", "scripts/build_pit_weather_context.py", "Join nearest timestamped weather record within session and same-driver tyre stints by lap boundary; preserve signed/absolute time offset and join basis; leave ambiguous/unmatched compounds blank.", "data/processed/pit_weather_context_2025_2026.csv", "Join coverage, ambiguous/unmatched counts, and maximum time offsets are reported; no causal claims", "python scripts/build_pit_weather_context.py"),
        ("T10", "Forecast evaluation", "Completed 2026 race grids, prior results and actual winners", "scripts/backtest_race_winner_forecast.py", "Walk chronologically; for each race use current grid and only prior five races' points; compare against pole-sitter and prior-points baselines; output ranked predictions and event-level hit flags.", "data/processed/race_winner_backtest_2026.csv; race_winner_backtest_metrics_2026.csv", "20 test races, leakage boundary documented, baselines retained; no future race rows used as predictors", "python scripts/backtest_race_winner_forecast.py"),
        ("T11", "Power BI model", "Event-grain processed 2025/2026 result and comparison tables", "scripts/build_powerbi_ready_exports.py", "Append compatible seasons; add stable season-round EventKey; create event, driver and constructor dimensions; preserve separate race, qualifying and Sprint fact grain; harmonize Sprint laps and race-time fields while retaining source fields.", "data/powerbi_ready/*.csv", "Manifest row counts and unique dimension keys are checked", "python scripts/build_powerbi_ready_exports.py"),
        ("T12", "Excel and dashboard", "Processed CSVs and research evidence tables", "scripts/build_portfolio_workbook.mjs; scripts/build_dashboard.py", "Load named tables into documented worksheets; use typed numbers/labels, filters, tables and chart views; dashboard embeds a dated local snapshot and table-backed selectors.", "outputs/f1_2026_portfolio/F1_2026_Season_Analysis.xlsx; F1_2026_Dashboard.html", "Workbook contains source/method tabs and six embedded charts; dashboard is offline after generation", "node scripts/build_portfolio_workbook.mjs; python scripts/build_dashboard.py"),
        ("T13", "Database and SQL", "Processed CSV and research tables", "scripts/build_sqlite_database.py; analysis_queries.sql", "Create SQLite tables from documented CSVs; preserve source-register and event context; use explicit SQL casts for imported numeric text; keep high-volume interval data SQL-first.", "outputs/f1_2026_portfolio/f1_2026_analysis.sqlite", "31 documented queries execute successfully at latest build; query checks in validation_report.md", "python scripts/build_sqlite_database.py"),
        ("T14", "Research synthesis", "Source register, validated measures, research CSVs and generated charts", "scripts/build_research_outputs.py; scripts/build_qatar_fp1_update.py", "Separate observations, sourced statements and analyst interpretation; show comparison scope, denominator, date and limitations; cite sources and preserve the dated pre-Qatar analysis boundary.", "outputs/f1_2026_portfolio/F1_2026_Research_Paper.pdf; F1_2026_Question_Answers.pdf; Qatar addenda", "Page render and source/claim review recorded in validation_report.md; final season versions remain pending", "Rebuild research outputs after data refresh"),
        ("T15", "Forecast edition", "Frozen Las Vegas points snapshot, preceding five Grand Prix results, 2025 venue results, Qatar FP2 official classification", "scripts/build_forecast_edition.py", "Freeze source timestamp; rank Qatar using 50% recent form, 25% 2025 venue points, 25% normalized FP2 rank; rank Abu Dhabi using 65% recent form and 35% 2025 venue points; allocate event points by scaling scores to 101; construct sensitivity bands from recent-point volatility.", "data/research/qatar_fp2_results_2026.csv; data/powerbi_ready/f1_2026_forecast_event_driver.csv; f1_2026_projected_final_standings.csv; forecast_edition_methodology.md", "44 entrant-event rows; 36 projected driver/constructor standings rows; scores are not win probabilities; point bands are scenarios, not confidence intervals; new forecast rule is not backtested", "python scripts/build_forecast_edition.py"),
        ("T16", "Print reports", "Integrated research paper, frozen forecast tables, official FP2 references and project measures", "scripts/build_forecast_documents.py", "Produce matching DOCX and PDF research paper, executive report and interview Q&A; retain cutoff, source links, observed/forecast distinctions, assumptions and interpretation limits.", "outputs/f1_2026_portfolio/F1_2026_*_Forecast_Edition.docx/.pdf; F1_2026_Forecast_QA_Brief.docx/.pdf", "Inspect rendered pages before delivery; update only in a versioned later race or season-end validation report", "Bundled Python: scripts/build_forecast_documents.py"),
        ("T17", "Forecast dashboard and BI", "Forecast event drivers, projected standings, historical comparison and research tables", "scripts/build_dashboard.py; scripts/build_powerbi_ready_exports.py; Power BI Desktop", "Embed ranked race forecasts and points bands in the offline dashboard; include forecast CSVs in the Power BI/Tableau manifest with snapshot keys; Power BI report uses visible event and snapshot filters.", "F1_2026_Dashboard.html; data/powerbi_ready/f1_2026_forecast_event_driver.csv; f1_2026_projected_final_standings.csv; final PBIX when Desktop is available", "HTML dashboard and import data are generated; do not imply PBIX is complete until created, reopened and interaction-checked in Power BI Desktop", "python scripts/build_dashboard.py; python scripts/build_powerbi_ready_exports.py"),
        ("T18", "Audience comparison", "Official F1 midseason audience release and matched-window 2025/2026 figures", "Manual source extraction; scripts/build_live_scenario_explorer.py; scripts/build_forecast_presentation.mjs", "Record on-track attendance for the first 11 matched events and preserve F1's reported +6% because rounded values do not reproduce it; index social followers, impressions, video views and market/event TV measures to 2025=100; retain channel, period, source, and limitations.", "data/research/audience_yoy_comparison_2025_2026.csv; data/powerbi_ready/audience_yoy_comparison.csv; workbook Audience YoY sheet; audience explorer and presentation slide", "2026 figures are midseason, not full-season; attendance is weekend visits rather than unique persons; online/social metrics are distinct and not additive; rounded attendance is not used to recompute the official rate", "Recheck official F1 audience reporting after season end; rebuild workbook, explorer, and presentation"),
        ("T19", "Interactive presentation companion", "Frozen forecast event-driver data, rule-change log, attributed driver views, audience comparison, Qatar weather reference", "scripts/build_live_scenario_explorer.py; scripts/build_forecast_presentation.mjs", "Embed snapshot data in an offline HTML companion; expose event/driver controls and explicit relative weather, tyre and pit-time assumptions; recalculate ranking and points allocation on interaction; add deck links to scenario, audience, rules views and local PBIX.", "outputs/f1_2026_portfolio/F1_2026_Live_Scenario_Explorer.html; F1_2026_Interactive_Forecast_Presentation.pptx", "Scenario inputs are illustrative assumptions, not calibrated causal effects or validated probabilities; local companion opens separately from slide show; native live Power BI embedding requires a signed-in Power BI Service report and PowerPoint add-in", "python scripts/build_live_scenario_explorer.py; node scripts/build_forecast_presentation.mjs"),
        ("T20", "Qatar validation and Abu Dhabi candidate update", "Frozen Qatar race-day prediction; FIA final classification; rounds 18-21 recent points; 2025 Abu Dhabi results", "scripts/build_post_qatar_update.py", "Join prediction and actual by driver code; retain DNF positions as blank; compute accuracy/error metrics and extend the benchmark chronologically; add Qatar official points to rounds 18-21 for the dated 65/35 pre-weekend candidate shortlist.", "data/validation/qatar_race_day_validation_2026-12-01.csv; forecast_accuracy_update_2026-12-01.csv; abu_dhabi_candidate_shortlist_2026-12-01.csv; error review DOCX/PDF", "22/22 driver joins; frozen source forecast retained; Qatar one-event live score is not a stable accuracy estimate; candidate scores are not probabilities.", "python scripts/build_post_qatar_update.py; then rebuild reports/workbook and export the error-review DOCX to PDF"),
        ("T21", "Abu Dhabi candidate model gate", "2025 and 2026 processed GP classifications; 2026 rounds 6-21; 65/35 candidate formula", "scripts/backtest_abu_dhabi_candidate_shortlist.py; scripts/build_powerbi_ready_exports.py; scripts/build_dashboard.py; scripts/build_portfolio_workbook.mjs", "For each target event, use only its five prior GP point totals and the prior-year matching venue points; compare the shortlist ranking with the recorded penalty-adjusted starting grid; score exact winner, winner-in-top-three, podium-slot coverage and exact podium set. Copy the event, summary and Qatar live-score tables into the BI export package; render the same diagnostic in the offline dashboard and workbook.", "data/validation/abu_dhabi_candidate_weight_backtest_events_2026-12-01.csv; abu_dhabi_candidate_weight_backtest_summary_2026-12-01.csv; abu_dhabi_candidate_weight_model_gate_2026-12-01.md; data/powerbi_ready/abu_dhabi_candidate_weight_backtest_events_2026-12-01.csv; data/powerbi_ready/abu_dhabi_candidate_weight_backtest_summary_2026-12-01.csv; data/powerbi_ready/qatar_race_day_validation_2026-12-01.csv; outputs/f1_2026_portfolio/F1_2026_Abu_Dhabi_Candidate_Weight_Model_Gate_2026-12-01.pdf; F1_2026_Dashboard.html; F1_2026_Season_Analysis.xlsx", "16 events; 65/35 shortlist 3/16 exact winners and 20/48 podium slots vs grid 11/16 and 29/48. Weights were specified after the season outcomes were visible, so this is retrospective diagnostic evidence, not independent validation or a future-accuracy estimate.", "python scripts/backtest_abu_dhabi_candidate_shortlist.py; python scripts/build_powerbi_ready_exports.py; python scripts/build_dashboard.py; rebuild the Excel workbook"),
        ("T22", "Abu Dhabi race-day forecast freeze", "FIA Doc 44 provisional grid; Formula 1 starting grid; race-day weather snapshot; Pirelli compound and tyre-strategy notes", "Manual source capture at 2026-12-06T12:48:45Z; scripts/build_abu_dhabi_race_day_forecast_pdf.py", "Freeze a 22-driver grid-baseline finishing order and standard Grand Prix event-points mapping before lights-out; record weather granularity, tyre context, source timestamps, method, and scoring plan. Keep forecast rows immutable and publish classification/accuracy only in a separate post-race validation file.", "data/validation/abu_dhabi_race_day_forecast_2026-12-06.csv; data/validation/abu_dhabi_race_day_forecast_2026-12-06.md; data/validation/abu_dhabi_race_day_forecast_2026-12-06.pdf; data/powerbi_ready/abu_dhabi_race_day_forecast_2026-12-06.csv", "22 unique drivers; projected event points total 101; forecast frozen before scheduled start; weather source levels are labeled and dry tyre rule recorded; no calibrated probabilities or individual tyre/pit predictions asserted", "After official classification, join by driver number/code in a separate validation ledger and score winner, podium, top ten, exact places, and driver-points error; never overwrite this forecast"),
        ("T23", "Abu Dhabi post-race forecast validation", "Immutable Abu Dhabi race-day forecast; FIA Doc 63 final classification", "scripts/score_abu_dhabi_race_day_forecast.py", "Join by driver number; preserve DNF finishing positions as blank; calculate winner, podium coverage, exact podium slots, top-ten coverage, classified-position MAE and all-starter points MAE; publish actual result and error review separately from frozen forecast.", "data/research/abu_dhabi_final_classification_2026.csv; data/validation/abu_dhabi_race_day_validation_2026-12-07.csv; data/validation/abu_dhabi_race_day_accuracy_2026-12-07.csv; data/validation/abu_dhabi_race_day_error_review_2026-12-07.md", "22 driver-number joins; 19 classified; winner 0/1, podium coverage 1/3, top-ten 8/10, position MAE 2.158 for classified, points MAE 2.727 for all starters. One event is not season-level accuracy; classification subject to appeal caveat.", "python scripts/score_abu_dhabi_race_day_forecast.py; rebuild BI exports/dashboard/workbook and post-race print companion"),
        ("T24", "Power BI Service refresh attempt", "Signed-in My workspace report and semantic model; updated local BI CSV package", "Power BI Service UI refresh attempt at 2026-12-07 13:01:51 UTC", "Attempted refresh of F1_2026_Interactive_Analysis_Report semantic model. Service reported scheduled refresh disabled because at least one data source is missing credentials. No data-source credentials were entered and no service data changes were made.", "Local updated Power BI/Tableau CSV package remains in data/powerbi_ready; online report refresh not completed", "Visible service error: enter credentials for all sources in dataset Settings, then reactivate scheduled refresh. Refreshing current sources alone does not automatically load the new Abu Dhabi validation CSVs.", "User must enter source credentials in My workspace > semantic model > More options > Settings > Data source credentials; then import/replace the model with the current validation tables and verify report pages"),
        ("T25", "Portfolio reproduction and Tableau package audit", "Local source caches and documented build commands for standalone projects 01–05; packaged Tableau workbook", "README reproduction rerun and Tableau Desktop workbook inspection on 2026-12-08", "Re-executed the five standalone project builders from local source caches. Projects 01–02 spreadsheet builds used the already-declared openpyxl package from a temporary location outside project folders. Inspected the packaged Tableau workbook; it contains one blank worksheet, no connected data source, and no dashboard.", "Projects 01–05 rebuilt outputs; Tableau workbook package status recorded in shared portfolio QA", "All local build commands completed. The empty Tableau starter is not an interactive deliverable and must be built or removed before portfolio closeout.", "User still needs to publish updated Power BI model after resolving credentials and manually smoke-test project 04 browser interactions"),
        ("T26", "Offline dashboard usability and visual refresh", "Normalized race, weather, pit, tyre, forecast and validation tables", "scripts/build_dashboard.py; local build on 2026-12-08", "Applied a high-contrast dark motorsport visual theme, sticky section navigation and clearer focus/active states; moved the Qatar and Abu Dhabi scored forecast tables into a dedicated Forecast validation tab.", "outputs/f1_2026_portfolio/F1_2026_Dashboard.html", "Existing event, measure and forecast selectors remain available; validation tables are directly navigable. Data limitations and one-event accuracy caveats remain visible.", "Open the local dashboard and review section navigation and charts at desktop and mobile widths; add separate lap telemetry only from a verified and appropriately licensed source"),
    ]
    return [{
        "step_id": step[0], "phase": step[1], "input_data": step[2], "script_or_method": step[3],
        "cleaning_transformation_sorting": step[4], "output_data": step[5],
        "quality_check_and_limit": step[6], "rerun_instruction": step[7],
        "analysis_cutoff": "2026-12-06T12:48:45Z pre-race forecast freeze" if step[0] == "T22" else "Frozen forecast: 2026-11-27T19:51:24Z before Qatar FP3 and qualifying; historical race baseline after Las Vegas",
        "log_status": "Logged; refresh blocked by missing source credentials" if step[0] == "T24" else "Logged; local builds reproduced, Tableau starter identified as incomplete" if step[0] == "T25" else "Dashboard rebuilt; interactive browser QA remains open" if step[0] == "T26" else "Implemented in current project snapshot",
    } for step in steps]


def main() -> None:
    transformations = build_transform_log()
    write_csv(DOCS / "transformation_log.csv", list(transformations[0]), transformations)
    inventory = build_manifest()
    write_csv(DOCS / "source_file_manifest.csv", list(inventory[0]), inventory)
    print(f"Source file manifest: {len(inventory)} files")
    print(f"Transformation log: {len(transformations)} documented steps")


if __name__ == "__main__":
    main()
