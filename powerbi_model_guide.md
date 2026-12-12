# Power BI model and report guide

This guide turns the cleaned CSVs into a filterable Power BI report using Power Query and a small set of DAX measures. It is designed for a junior data analyst portfolio: joins and metric definitions stay visible, and session telemetry remains separate from driver-entry results.

## 1. Load and prepare

First run `python scripts/build_powerbi_ready_exports.py`. In Power BI Desktop, use **Get Data → Text/CSV** for the files listed in `data/powerbi_ready/bi_export_manifest.csv`. These exports append the 2025/2026 event facts and create a stable `EventKey` from season and round. The forecast builder also creates `f1_2026_forecast_event_driver.csv` and `f1_2026_projected_final_standings.csv`; preserve `snapshot_utc` in visuals and filters. Set dates to Date/DateTime, measurements to Decimal Number, counts/rounds/laps to Whole Number, and codes/names/statuses to Text. The Sprint fact preserves source-specific fields and also provides harmonized `completed_laps` and `race_time` fields. Keep Sprint points distinct from Grand Prix points in visuals and measures.

For custom imports outside the generated event exports, create `EventKey = Text.From([season]) & "|" & Text.From([round])`. For session tables, retain `session_key` as text: it is an identifier, not a quantity. Append same-schema 2025 and 2026 session files only after adding a `season` column in Power Query.

For result `position` fields that contain non-numeric markers, use **Change Type → Using Locale** or a Power Query custom column: `try Number.FromText(Text.From([position])) otherwise null`. Name it `PositionNumber`. Preserve the original `position`/`position_text` and `status`; do not count a retirement as a numbered finishing position.

## 2. Recommended model

Use single-direction, one-to-many relationships from dimensions to facts. Avoid joining facts directly to other facts.

| Dimension | Key | Fact tables to connect | Notes |
|---|---|---|---|
| `DimEvent` | `EventKey` | `FactRaceResult`, `FactQualifying`, `FactSprint`, `FactSeasonComparison` | Build distinct rows from appended result tables; include season, round, event name, date and circuit. Check one row per season-round before relating. Create the same `EventKey` from `season` and `round` in the comparison fact. |
| `DimDriver` | `driver_id` | `FactRaceResult`, `FactQualifying`, `FactSprint` | Build distinct driver IDs with driver code and name; verify IDs are unique. |
| `DimConstructor` | `constructor_id` | `FactRaceResult`, `FactQualifying`, `FactSprint` | Build distinct constructor IDs and display names. |
| `DimSession` | `session_key` | `FactLaps`, `FactStints`, `FactPit`, `FactWeather`, `FactRaceControl`, `FactPosition`, `FactIntervals`, `FactOvertakes`, `FactSessionResult` | Use session manifests plus keys from source tables to build a distinct key list. Some endpoint tables have no row for every driver/session. |
| `DimSessionDriver` (optional) | `SessionDriverKey` | Driver-grain session facts such as laps, stints, positions and intervals | Create `Text.From([session_key]) & "|" & Text.From([driver_number])` in each such fact and the race-driver lookup. Never join on driver number alone across sessions. |
| `DimDate` (optional) | Date | `FactRaceResult`, `FactSeasonComparison` | Relate on date-only columns. Session timestamps are UTC; do not join them to a local-date calendar without an intentional conversion. |

For a compact first report, load the event dimensions and facts plus `season_comparison_summary_2025_2026.csv`, `pit_weather_context_2025_2026.csv`, `race_winner_backtest_metrics_2026.csv`, `regulation_change_log_2026.csv`, `driver_rule_views_2026.csv`, and the Qatar addenda. Use pit-weather context as its own stop-level fact: its weather values are nearest timestamped samples already joined to pit and stint context. Do not also relate raw pit, raw stints, and raw weather as if their rows were one-to-one.

For the detailed weather and overtake pages, optionally import `race_weather_2025.csv` plus `race_weather_2026.csv` as `FactWeather`, and `race_overtakes_2025.csv` plus `race_overtakes_2026.csv` as `FactOvertakes`. Add the season column from each source filename before appending. Keep `session_key` as the relationship to `DimSession`; use the prejoined pit-weather table for stop details.

## 3. Starter measures

Create these measures after Power Query type and relationship checks. Rename tables to the names shown or substitute actual names.

```DAX
Grand Prix Points = SUM(FactRaceResult[points])

Sprint Points = SUM(FactSprint[points])

Race Wins =
CALCULATE(COUNTROWS(FactRaceResult), FactRaceResult[PositionNumber] = 1)

Podium Finishes =
CALCULATE(
    COUNTROWS(FactRaceResult),
    FactRaceResult[PositionNumber] <= 3,
    NOT ISBLANK(FactRaceResult[PositionNumber])
)

Classified Entries = COUNT(FactRaceResult[PositionNumber])

Mean Grid Position = AVERAGE(FactRaceResult[grid])

Mean Finish Position = AVERAGE(FactRaceResult[PositionNumber])

Pit Visits = COUNTROWS(PitWeatherContext)

Stops 5 Seconds or Longer =
CALCULATE(COUNTROWS(PitWeatherContext), PitWeatherContext[stationary_stop_seconds] >= 5)

Mean Stationary Stop (s) = AVERAGE(PitWeatherContext[stationary_stop_seconds])

Mean Sampled Track Temperature (C) = AVERAGE(FactWeather[track_temperature])

API-Detected Overtakes = COUNTROWS(FactOvertakes)

Forecast Base Event Points = SUM(ForecastEventDriver[projected_event_points])

Forecast Rank Score = SUM(ForecastEventDriver[model_score])

Forecast Winner Name =
CALCULATE(
    SELECTEDVALUE(ForecastEventDriver[driver_name]),
    ForecastEventDriver[forecast_rank] = 1
)

Projected Final Points = SUM(ProjectedStandings[projected_final_points])

Projected Final Points Low = SUM(ProjectedStandings[low_scenario_final_points])

Projected Final Points High = SUM(ProjectedStandings[high_scenario_final_points])
```

For the forecast page, use `event_name` and `snapshot_utc` filters from `ForecastEventDriver`. Filter `forecast_rank = 1` for the primary pick. Use a separate entity-type filter for driver versus constructor projections. `Forecast Rank Score` is only a heuristic ranking score; it is not a probability. The low/high projected-points measures aggregate sensitivity scenarios, not confidence intervals.

Pit-stop measures are descriptive. A stop of five seconds or longer is a review flag, not proof of a crew error. Weather measures summarize samples; they are not necessarily conditions at pit decisions. The overtake measure counts API-detected events, not a causal estimate of DRS or Active Aero effectiveness.

For `FactSeasonComparison`, chart 2025 and 2026 by `matched_circuit_2025_2026` or use the supplied comparison summary. Do not average event averages without weighting if the intended metric is a season-wide per-event average; use the precomputed summary for the stated comparison scope.

## 4. Report page plan

1. **Season overview:** KPI cards for completed events, points, wins and podiums; driver/constructor points and event winners. Label the standings snapshot date.
2. **Race and qualifying:** grid-versus-finish scatter, qualifying gap summaries and a race selector. Show non-classified status separately from numeric positions.
3. **Tyre and pit execution:** stop-duration distribution, pit visits per event, compound/stint length and a detail table from `pit_weather_context_2025_2026.csv`. Include nearest-weather offset and stint-join basis in drill-through.
4. **Weather and race control:** sampled air/track temperatures, rainfall flags, wind, safety-car/race-control markers and event selector. Label forecasts separately from observed samples.
5. **Rules and viewing context:** show the regulation timeline, attributed driver comments and audience/commercial baseline on distinct visuals. For year-on-year view, load `audience_yoy_comparison.csv`; keep the matched first-11-race attendance window separate from 2025-indexed social measures and market/event TV examples. These data cannot establish a causal effect of rules on viewing or revenue.
6. **Forecast review:** compare chronological hit rates with pole-sitter and prior-points baselines. State the 20-race test size, 40% blended exact-hit rate, 70% pole baseline, and that neither rate is a guaranteed future hit rate.
7. **Frozen race forecast:** use the forecast event-driver table for event slicer, predicted winner, candidate rank and base/low/high points; use the projected standings table for current and final projected points by driver or constructor. Keep the pre-qualifying snapshot date visible and distinguish heuristic score from probability.
8. **Qatar event update:** keep FP1 and FP2 indicators, forecast snapshots and session-availability checkpoints in a dated evidence panel. Earlier FP2 no-classification checks are historical availability observations; a later official FP2 classification is now preserved separately.
9. **Candidate model gate:** load `abu_dhabi_candidate_weight_backtest_summary_2026-12-01.csv` and `abu_dhabi_candidate_weight_backtest_events_2026-12-01.csv` from the BI export manifest. Compare exact-winner, winner-in-top-three, podium-slot and exact-podium-set results by method. Label it as a retrospective 2026 diagnostic because the 65/35 weights were specified after the season outcomes were visible. Keep the 65/35 result reference-only; use final penalty-adjusted grid order as the primary Abu Dhabi winner benchmark. Load `qatar_race_day_validation_2026-12-01.csv` separately to display the one-race live scorecard and keep it distinct from the historical backtest.

Use slicers for season, event, driver, constructor, compound and rain flag only on pages whose data grain supports those filters. Do not add bidirectional relationships just to make a slicer propagate across unrelated fact tables; use a shared dimension or keep the slicer local to the page.

## 5. QA before publishing

- Check `DimEvent[EventKey]`, `DimDriver[driver_id]`, `DimConstructor[constructor_id]` and `DimSession[session_key]` contain no duplicates or blanks.
- Reconcile race and Sprint points against the standings snapshot for the same cutoff; do not mix pre-Qatar standings with post-Qatar facts.
- Compare `Race Wins` against the result table's winner rows and verify no non-numeric position enters `Classified Entries`.
- Confirm a selected event returns the correct number of pit visits in the pit-weather fact; unmatched/ambiguous pre-stop stint rows remain blank.
- Show snapshot dates, API source status, forecast retrieval time and units in the report footer or tooltip.
- Export a page to PDF and verify labels, filters, legends and footnotes at normal viewing size before adding it to a portfolio.

## 6. Current coverage and next refresh

The Power BI/Tableau exports in `data/powerbi_ready/` contain 941 race entries, 936 qualifying entries, 252 Sprint entries, 45 event-comparison rows, three dimensions, and two forecast tables. Rebuild the event facts with `python scripts/build_powerbi_ready_exports.py`; rebuild the frozen forecast tables with `python scripts/build_forecast_edition.py`. Detailed session CSVs cover 21 completed 2026 Grands Prix through Las Vegas and 24 races in 2025. Qatar and Abu Dhabi race outcomes are intentionally absent from historical facts at this pre-race cutoff. The season-end refresh must append authoritative classifications and preserve historical forecast cutoffs for validation.


### Audience year-on-year comparison

Import `data/powerbi_ready/audience_yoy_comparison.csv` as a standalone evidence table. `metric`, `channel`, and `period` are categories; `2025_index` and `2026_index` are numeric values on a 2025=100 basis where available. `reported_change`, `reported_2026_level`, and `limitations` are source/context labels. The attendance row is indexed 100/106 using the officially reported +6% rate; its rounded count text (3.4m and 3.7m) is retained in the level field and must not be used to recompute the rate. Use a clustered bar chart with metric/channel categories and season as legend only for numeric index rows; annotate the rounded attendance counts and caveat. Do not sum across channels or call followers/impressions/video views unique viewers.

The standalone HTML companion and presentation-linked report are local/offline. The presentation links open the companion in a separate browser window; live Power BI visuals embedded in PowerPoint require a Power BI Service report plus the Microsoft Power BI add-in while signed in.


### Abu Dhabi race-day forecast freeze (6 Dec 2026)

The export builder now includes `abu_dhabi_race_day_forecast_2026-12-06.csv` (22 drivers; forecast ID `AD2026-RACEDAY-20261206`). It is a frozen grid-baseline projection captured at 12:48:45 UTC before lights-out, not a calibrated probability model. Use `forecast_id` and `driver_number` as a unique key, retain `actual_result_status=PENDING` until a separate post-race ledger is built, and never overwrite the original forecast. The weather snapshot, tyre context, source links, cutoff, and scoring plan are in `data/validation/abu_dhabi_race_day_forecast_2026-12-06.md`.
