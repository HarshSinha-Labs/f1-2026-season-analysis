# Data dictionary (baseline 2026)

## Frozen forecast edition tables

The pre-qualifying forecast is frozen at `2026-11-27T19:51:24Z`. The historical race, qualifying and standings tables remain frozen after Las Vegas; the official Qatar FP2 result is a separately dated research table. The forecasts are analyst rankings and points scenarios, not win probabilities or calibrated predictions.

### `data/research/qatar_fp2_results_2026.csv`

One row per classified Qatar FP2 driver (22 rows). Fields include the snapshot time, official position, driver code/name, team, reported time/gap, laps, source title and official F1 result URL. This is practice data; it is not qualifying or race pace.

### `data/powerbi_ready/f1_2026_forecast_event_driver.csv`

One row per current Las Vegas race entrant and forecast event (44 rows). Key: `snapshot_utc + event_name + driver_code`. `forecast_rank` and `model_score` describe the within-event heuristic ranking; `recent_five_gp_points`, `venue_2025_points`, and `qatar_fp2_position` preserve visible model inputs; `projected_event_points` is a score-normalized allocation of the 101 Grand Prix points; low/high fields are sensitivity cases. Do not treat scores as probabilities or the point ranges as statistical intervals.

Qatar uses 50% recent-five-GP mean points, 25% 2025 Qatar points and 25% normalized FP2 order. Abu Dhabi uses 65% recent-five-GP mean and 35% 2025 Abu Dhabi points because no 2026 Abu Dhabi sessions or weather existed at the cutoff.

### `data/powerbi_ready/f1_2026_projected_final_standings.csv`

One row per current driver/constructor in the official standings snapshot (25 + 11 rows). Key: `snapshot_utc + entity_type + entity_code`. Current points plus Qatar and Abu Dhabi projected points produce `projected_final_points`; `projected_position` ranks the point projections. Low/high final points are sensitivity cases only. Some standings entries were not in the Las Vegas race roster and therefore receive no projected points for the remaining events.

## Processed tables

| File | Grain | Expected coverage | Key fields | Important interpretation |
|---|---|---:|---|---|
| `data/processed/race_results_2026.csv` | One driver entry per Grand Prix | 462 rows: 21 rounds x 22 entrants | `round`, `driver_id`; finishing `position`, `position_text`, `points`, `status`, `completed_laps`, grid, race/fastest-lap fields | Retired/not classified entries have position text/status that must not be treated as a numeric finishing position. Missing time fields are meaningful and should remain null. |
| `data/processed/qualifying_results_2026.csv` | One classified qualifying entry per driver/event | 457 rows in current source snapshot | `round`, `driver_id`; `grid_position`, `q1`, `q2`, `q3` | Blank Q2/Q3 can mean the driver did not progress; do not treat as a failed data pull without checking the event classification. |
| `data/processed/sprint_results_2026.csv` | One driver entry per Sprint | 132 rows across six Sprint rounds | `round`, `driver_id`; grid, position, points, laps, status | Sprint results are separate from Grand Prix results and are included in points reconciliation. |
| `data/processed/driver_standings_snapshot_2026.csv` | One driver at latest standings snapshot | 25 drivers at round 21 | `position`, `points`, `wins`, driver, constructor | Snapshot taken before Qatar; later standings may change. |
| `data/processed/constructor_standings_snapshot_2026.csv` | One constructor at latest standings snapshot | 11 teams at round 21 | `position`, `points`, `wins`, constructor | Snapshot taken before Qatar; later standings may change. |
| `race_session_manifest_2026.csv` | One completed race session | 21 sessions through Las Vegas | Session/meeting keys, event and endpoint row counts | Exact event/session inventory and endpoint availability. |
| `race_drivers_2026.csv` | One driver entry per race session | 462 rows | `session_key`, `driver_number`, `name_acronym`, `team_name` | Use `(session_key, driver_number)` to join session records to driver/team labels. |
| `race_laps_2026.csv` | One driver lap record per race session | 24,615 rows | `lap_number`, lap/sector durations, pit-out flag, speed traps | Pit-out laps are not comparable to ordinary racing laps without filtering. |
| `race_stints_2026.csv` | One tyre stint per driver/session | 1,324 rows | `compound`, `lap_start`, `lap_end`, `tyre_age_at_start` | Compound and stint lengths are observed; this API does not establish degradation cause. |
| `race_pit_2026.csv` | One pit-lane visit per driver/session | 863 rows | `lap_number`, `lane_duration`, `stop_duration` | `stop_duration` is stationary time; `lane_duration` is pit-lane elapsed time. Seventy-eight 2026 lane values exceed 120 seconds and are isolated for review; neither field identifies a missed wheel nut or other cause. |
| `race_weather_2026.csv` | One sampled weather observation per session | 3,531 rows | UTC date, air/track temp, humidity, wind, rainfall flag | `rainfall` is a binary API field, not rainfall volume; samples are not a complete track-wide sensor record. |
| `race_race_control_2026.csv` | One race-control message per session | 3,878 rows | Date, lap, category, flag, scope, message | Message records are useful event markers; they are not a full steward decision archive. |
| `race_position_2026.csv` | One timestamped driver position observation | 10,792 rows | UTC date, driver, position | Position samples show observed changes; sampling times vary and do not alone establish a pass cause. |
| `race_intervals_2026.csv` | One timestamped gap/interval observation | 538,445 rows; SQL-first | UTC date, driver, gap to car ahead/leader | High volume; use SQLite for this table. Gaps reflect sampled timing and may be null. |
| `race_overtakes_2026.csv` | One detected overtake per session | 5,440 rows | Overtaking/overtaken driver, resulting position | API-defined overtakes; distinguish from official classification changes and lapped-car effects. |
| `race_session_result_2026.csv` | One driver final classification per race session | 462 rows | Position, points, laps, DNF/DNS/DSQ flags | 378 numeric final positions matched Jolpica; API leaves 84 non-classified positions blank. Use primary result records for official classification. |
| `race_results_2025.csv` | One driver entry per 2025 Grand Prix | 479 rows across 24 rounds | Same key result fields as 2026 | Historical comparator; 2025 scoring rules and calendar differ. |
| `qualifying_results_2025.csv` | One qualifying entry per driver/event | 479 rows | Grid and Q1/Q2/Q3 | Qualifying classification and starting-grid penalty fields are not interchangeable. |
| `sprint_results_2025.csv` | One Sprint entry per driver/event | 120 rows across six Sprints | Grid, finish, points, laps, status | Keep Sprint points separate before reconciling final totals. |
| `race_session_manifest_2025.csv` | One completed 2025 Race session | 24 sessions | Event/circuit/session keys and endpoint coverage | Historical session inventory. |
| `race_laps_2025.csv`, `race_stints_2025.csv`, `race_pit_2025.csv`, `race_weather_2025.csv`, `race_race_control_2025.csv`, `race_overtakes_2025.csv` | One source event/row per race session | See row counts in files | Same concepts as 2026 session layer | OpenF1 unofficial API; compare matched circuits and disclose differences in rules and event conditions. |
| `season_comparison_event_2025_2026.csv` | One row per event across both seasons | 45 events | Pit/stint/weather/control/overtake summaries | Derived event summaries; values per race are descriptive, not causal. |
| `season_comparison_summary_2025_2026.csv` | One season per comparison scope | Four rows | Whole-calendar and matched-circuit averages | Matched by circuit display label; not every track configuration or event context is identical. |
| `regulation_phase_summary_2026.csv` | One 2026 rule phase | Two phases | Rounds 1-3 and Miami onward | Short initial phase and later phase differ in venues, weather, and sample size; no causal estimate. |
| `race_winner_backtest_2026.csv` | Top five post-qualifying ranks per test race | 100 rows / 20 races | Score, actual winner rank, hit flags | Uses current-race grid plus prior-five-race points, 60:40 fixed score; each race is ranked using only past race points and its starting grid. |
| `race_winner_backtest_metrics_2026.csv` | One model/baseline summary | Three rows | Exact-hit and top-three rates | 20-race sample; pole-sitter baseline outperforms model for exact hits. Do not treat percentages as stable future probabilities. |
| `upcoming_race_form_candidates_2026.csv` | One candidate per remaining race | Eight ranked candidates per event | Recent-five-race points and share | Point share is not win probability; no track, qualifying, forecast weather, tyre choice, or strategy inputs. |
| `data/research/race_weekend_weather_forecast_2026.csv` | One pre-event forecast snapshot | Qatar race, retrieved 2026-11-27 | Air temperature, rain chance, wind | Unofficial forecast, not observed weather; no Abu Dhabi forecast at snapshot. |
| `pit_stop_review_candidates_2026.csv` | One 2026 stationary pit stop of at least 5 seconds, enriched with nearest available weather and race-control context | 125 review candidates at this snapshot | Session, driver/team, stop/lane durations, nearest weather timestamp and nearest control message within 120 seconds | A review queue only; nearby observations are contextual and never diagnose a pit-crew or mechanical cause. |
| `pit_lane_duration_exceptions_2026.csv` | One 2026 pit-lane row with `lane_duration` above 120 seconds | 78 rows; 77 belong to sessions whose race-control feed includes a red-flag/suspension message | Driver/team, stop/lane durations, session red-flag marker and nearest control message | Possible suspension-spanning timing; verify each timestamp before interpreting. The one remaining session has no red-flag message and remains unexplained. |
| `data/research/qatar_fp1_indicators_2026.csv` | One selected qualitative or numeric indicator from Qatar FP1, including later steward-document updates | 11 rows, updated 2026-11-27 | Session, indicator, value/context, interpretation limit, FIA/F1 source URLs | Selected indicators only, not a full classification export or telemetry dataset; weather measurements were not verified and the OpenF1 query returned HTTP 401. |
| `pit_weather_context_2025_2026.csv` | One pit visit in either season, joined to the driver, a nearest same-session weather observation, and lap-boundary tyre stint context | 1,684 visits: 821 in 2025 and 863 in 2026 | Timestamped pit record, pre/post compound and join basis, nearest weather timestamp and signed/absolute offset, air/track temperature, rainfall flag, humidity, wind | Weather is the closest sample, not necessarily the exact pit condition. Pre-stint matches prefer `lap_end = pit_lap`, falling back to `pit_lap - 1`; ambiguous and unmatched records remain blank and flagged. This is descriptive context, not evidence that weather or compound caused stop duration. |
| `data/research/qatar_weather_forecast_snapshots_2026.csv` | One forecasted Qatar session per F1Weather page snapshot | 5 sessions (FP1, FP2, FP3, Qualifying, Race), retrieved 2026-11-27 17:38 UTC | Forecast snapshot timestamp, session start, air temperature, rain probability, humidity, wind speed/gust/direction, provider | Forecast only, not observed air or track-surface data. Wind is retained in source km/h; do not compare against older m/s snapshots without conversion. |
| `data/research/qatar_session_availability_2026.csv` | One official result-page availability check per session/time | Four FP2 checks on 2026-11-27 (17:51:29, 18:00:07, 18:02:10 and 18:30:35 UTC) | Check time, event/session, scheduled interval, page URL, availability status, note | No classification was posted at any check. The final checks were after scheduled end; none proves why no result was available. This is not a classification table. |
| `data/research/qatar_event_steward_decisions_2026.csv` | One row per reviewed FIA Qatar event decision | FIA Documents 17, 18 and 19, retrieved 2026-11-27 | Document number, phase, subject, fact, regulation basis, finding, outcome, interpretation limit, direct source | Incident-specific official decisions. Doc 17 counts listed lap-time deletion entries (including PIT/NEXT LAP markers); Doc 19 is a media-commitment matter, not a race-performance finding. |

## Power BI / Tableau-ready exports

Run `python scripts/build_powerbi_ready_exports.py` to create `data/powerbi_ready/`. The event facts append 2025 and 2026 rows and add `EventKey = season|round`; `bi_export_manifest.csv` records each export's grain, key, source files and current row count. The Sprint export preserves original fields and also normalizes `completed_laps` and `race_time` where the two season source schemas differ. These are presentation-layer exports; the processed source CSVs remain authoritative.

## Raw API snapshots

`data/raw/2026_results*.json`, `2026_qualifying*.json`, and `2026_sprint*.json` are paginated Jolpica Ergast-compatible API responses. `data/raw/jolpica_2025/` holds the 2025 pages. `data/raw/openf1_<year>/` holds raw endpoint snapshots by session and endpoint. The APIs allow page/endpoint variation; preserve the complete local snapshots and check the source totals. The 2026 standings files are pre-Qatar; 2025 standings are final-season snapshots.

## Research data and limitations

Regulation changes, driver statements, and audience/commercial context are kept in `data/research/`. OpenF1 is an unofficial community API. For pit-stop analysis, compare `stop_duration` (stationary time) separately from `lane_duration`; a slow visit is only a flag for video/document review, not proof of a pit crew mistake. For tyre/weather analysis, join stints to weather by session and time window only when the grain supports it; event-average weather should not be represented as the exact condition at a pit decision.

## Data provenance and transformations

`data/documentation/source_file_manifest.csv` inventories 614 retained raw, processed, research, Power BI export, code, and project documentation files with byte sizes and SHA-256 checksums. For CSVs it records table row counts. For JSON arrays it records the top-level item count; nested Jolpica JSON is left as an original payload and is not given a misleading flattened count. `data/documentation/transformation_log.csv` documents 17 collection, cleaning, sorting, joining, calculation, validation, forecast and output steps and their rerun instructions. Both files appear as tables in the Excel workbook.

Original API snapshots are preserved under `data/raw/` as JSON. Workbook tables contain row-level source extracts or derived analyses. The raw payloads stay separate from the cleaned and derived CSVs so reviewers can trace transformations without overwriting collection evidence.

Rebuild the 2026 results tables from the retained Jolpica responses with `python scripts/normalize_jolpica_2026.py`. It flattens the nested JSON, preserves unavailable fields as blanks and non-classified status as text, and sorts rows by round and classification. Then run `python scripts/build_derived_tables.py`; its round-21 point reconciliation checks the transformed data against the standings snapshot.


## Abu Dhabi race-day forecast freeze

`data/validation/abu_dhabi_race_day_forecast_2026-12-06.csv` contains one row per driver in forecast `AD2026-RACEDAY-20261206`, captured before lights-out at 2026-12-06 12:48:45 UTC. The key is `forecast_id + driver_number`. `grid_position` is the published FIA/F1 grid; `predicted_finish_position` equals that grid under the baseline method. `forecast_event_points` maps predicted finishing places to Grand Prix points. `actual_result_status` stays `PENDING` in the immutable forecast; actual results and accuracy belong in a separate post-race validation ledger. The prediction is a grid baseline, not a calibrated probability.
