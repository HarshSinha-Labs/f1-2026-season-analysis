-- SQLite examples for the 2026 baseline database.
-- Open outputs/f1_2026_portfolio/f1_2026_analysis.sqlite. All queries use processed tables.

-- Q1. Who has won the most Grands Prix in the 2026 snapshot?
SELECT driver_code, driver_name, COUNT(*) AS race_wins
FROM race_results_2026
WHERE position = 1
GROUP BY driver_code, driver_name
ORDER BY race_wins DESC, driver_name;

-- Q2. How did the leading drivers' championship points progress by round?
SELECT round, driver_code, driver_name, cumulative_points
FROM driver_points_progression_2026
WHERE driver_code IN ('ANT','VER','HAM','RUS','NOR','LEC')
ORDER BY round, cumulative_points DESC;

-- Q3. What is each driver's average grid-to-finish position change?
-- Positive values mean gained places. Retirements/non-numeric finishes are excluded.
SELECT driver_code, driver_name,
       COUNT(position_change_grid_minus_finish) AS classified_races,
       ROUND(AVG(position_change_grid_minus_finish), 2) AS avg_places_gained
FROM grid_to_finish_delta_2026
WHERE position_change_grid_minus_finish IS NOT NULL
GROUP BY driver_code, driver_name
ORDER BY avg_places_gained DESC;

-- Q4. How often did each team reach the podium?
SELECT constructor_id, constructor, COUNT(*) AS podium_finishes
FROM race_results_2026
WHERE CAST(position AS INTEGER) BETWEEN 1 AND 3
GROUP BY constructor_id, constructor
ORDER BY podium_finishes DESC;

-- Q5. Reconcile race plus Sprint points by driver against the latest snapshot.
WITH scored AS (
    SELECT driver_code, SUM(CAST(points AS REAL)) AS calculated_points FROM race_results_2026 GROUP BY driver_code
    UNION ALL
    SELECT driver_code, SUM(CAST(points AS REAL)) AS calculated_points FROM sprint_results_2026 GROUP BY driver_code
), totals AS (
    SELECT driver_code, SUM(calculated_points) AS calculated_points FROM scored GROUP BY driver_code
)
SELECT s.driver_code, s.points AS standings_points, t.calculated_points,
       (CAST(s.points AS REAL) - COALESCE(t.calculated_points,0)) AS difference
FROM driver_standings_snapshot_2026 s
LEFT JOIN totals t USING (driver_code)
ORDER BY ABS(difference) DESC, s.driver_code;

-- Q6. What is the gap between the top two constructors after each round?
WITH ranked AS (
    SELECT round, constructor, cumulative_points,
           DENSE_RANK() OVER (PARTITION BY round ORDER BY cumulative_points DESC) AS standing_rank
    FROM constructor_points_progression_2026
)
SELECT round,
       MAX(CASE WHEN standing_rank=1 THEN constructor END) AS leader,
       MAX(CASE WHEN standing_rank=1 THEN cumulative_points END) AS leader_points,
       MAX(CASE WHEN standing_rank=2 THEN constructor END) AS second_place,
       MAX(CASE WHEN standing_rank=2 THEN cumulative_points END) AS second_points,
       MAX(CASE WHEN standing_rank=1 THEN cumulative_points END)
       - MAX(CASE WHEN standing_rank=2 THEN cumulative_points END) AS gap
FROM ranked
WHERE standing_rank<=2
GROUP BY round
ORDER BY round;

-- Q7. How many API-detected overtakes were recorded by event?
-- Counts are descriptive; API detection and lapped-car/start passes require review.
SELECT event_name, COUNT(*) AS api_detected_overtakes
FROM race_overtakes_2026
GROUP BY event_name
ORDER BY api_detected_overtakes DESC;

-- Q8. What race-control events occurred most often in completed races?
-- Run after OpenF1 extraction creates race_control_2026.
SELECT category, flag, COUNT(*) AS messages
FROM race_control_2026
GROUP BY category, flag
ORDER BY messages DESC;

-- Q9. Compare pit-stop stationary time by team and driver.
-- Slow stops are flags for review, not proof of a crew error or missing component.
SELECT d.team_name, d.full_name AS driver_name, COUNT(*) AS stops,
       ROUND(AVG(stop_duration), 2) AS avg_stationary_seconds,
       ROUND(MAX(stop_duration), 2) AS longest_stationary_seconds
FROM pit_stops_2026 p
JOIN race_drivers_2026 d USING (session_key, driver_number)
WHERE p.stop_duration IS NOT NULL
GROUP BY d.team_name, d.full_name
HAVING COUNT(*) >= 3
ORDER BY avg_stationary_seconds DESC;

-- Q10. Which tyre compounds were used most often in race stints?
SELECT compound, COUNT(*) AS stints,
       ROUND(AVG(lap_end - lap_start + 1), 1) AS avg_stint_laps,
       MAX(lap_end - lap_start + 1) AS longest_stint_laps
FROM race_stints_2026
GROUP BY compound
ORDER BY stints DESC;

-- Q11. What are the race-weather ranges by event?
SELECT event_name, ROUND(MIN(track_temperature),1) AS min_track_c,
       ROUND(MAX(track_temperature),1) AS max_track_c,
       ROUND(AVG(rainfall),2) AS mean_rainfall_flag
FROM race_weather_2026
GROUP BY event_name ORDER BY event_name;

-- Q12. What share of monitored laps were wet-flagged by the API?
-- Missing weather observations must not be interpreted as dry conditions.
SELECT event_name, COUNT(*) AS observations,
       SUM(CASE WHEN rainfall=1 THEN 1 ELSE 0 END) AS rain_observations,
       ROUND(100.0*SUM(CASE WHEN rainfall=1 THEN 1 ELSE 0 END)/COUNT(*),1) AS rain_pct
FROM race_weather_2026
WHERE rainfall IS NOT NULL
GROUP BY event_name ORDER BY event_name;

-- Q13. Which pit visits should be reviewed against video or primary reports?
-- This flags stationary times above 5s for review; it does not label them errors.
SELECT p.event_name, d.full_name, d.team_name, p.lap_number, p.stop_duration,
       p.lane_duration, p.date
FROM pit_stops_2026 p
JOIN race_drivers_2026 d USING (session_key, driver_number)
WHERE p.stop_duration >= 5
ORDER BY p.stop_duration DESC;

-- Q14. How often did race control issue safety-car or virtual-safety-car messages?
SELECT event_name, category, message, COUNT(*) AS messages
FROM race_control_2026
WHERE category IN ('SafetyCar','SessionStatus')
  AND (message LIKE '%SAFETY CAR%' OR message LIKE '%VIRTUAL SAFETY CAR%')
GROUP BY event_name, category, message
ORDER BY event_name, messages DESC;

-- Q15. How did tyre stint lengths vary by compound?
-- Compound comparisons are descriptive and confounded by circuit, strategy, traffic and weather.
SELECT compound, COUNT(*) AS stints,
       ROUND(AVG(lap_end - lap_start + 1), 1) AS mean_stint_laps,
       MIN(lap_end - lap_start + 1) AS shortest_stint,
       MAX(lap_end - lap_start + 1) AS longest_stint
FROM race_stints_2026
GROUP BY compound
ORDER BY stints DESC;

-- Q16. What sampled weather conditions were observed during each event?
SELECT event_name, COUNT(*) AS samples,
       ROUND(AVG(air_temperature),1) AS avg_air_c,
       ROUND(AVG(track_temperature),1) AS avg_track_c,
       ROUND(AVG(wind_speed),1) AS avg_wind_m_s,
       SUM(CASE WHEN rainfall=1 THEN 1 ELSE 0 END) AS rain_flag_samples
FROM race_weather_2026
GROUP BY event_name ORDER BY event_name;

-- Q17. Compare matched-circuit 2025/2026 descriptive averages.
SELECT season, race_events, matched_circuit_count,
       overtakes_api_per_event_mean, pit_visits_per_event_mean,
       mean_track_c_per_event_mean, mean_stop_seconds_per_event_mean
FROM season_comparison_summary_2025_2026
WHERE comparison_scope='matched_circuits'
ORDER BY season;

-- Q18. Compare initial 2026 races with Miami onward after FIA refinements.
-- This is descriptive; venue and weather mix differ between phases.
SELECT * FROM regulation_phase_summary_2026;

-- Q19. How did the winner baseline compare with simple benchmarks?
SELECT model, events, exact_winner_hits, exact_winner_hit_rate,
       winner_top3_hits, winner_top3_rate
FROM race_winner_backtest_metrics_2026
ORDER BY exact_winner_hit_rate DESC;

-- Q20. What are the remaining pre-qualifying form candidates?
-- The points-share field is not a probability.
SELECT event_name, candidate_rank, driver_name, recent_five_race_points,
       recent_five_points_share_not_probability, forecast_status
FROM upcoming_race_form_candidates_2026
WHERE candidate_rank<=5
ORDER BY race_date, candidate_rank;

-- Q21. Which sources support the portfolio's topic areas and what are their limits?
SELECT source_id, topic, title_or_endpoint, coverage_or_use, limitations
FROM source_register
ORDER BY source_id;

-- Q22. Which long stationary stops need review, and what nearby context was sampled?
-- This is an investigation queue only; it does not diagnose a team or mechanical error.
SELECT event_name, lap_number, driver_name, team_name, stationary_stop_seconds,
       pit_lane_duration_seconds, track_temperature_c, rainfall_flag,
       nearby_race_control_offset_seconds, nearby_race_control_message, cause_status
FROM pit_stop_review_candidates_2026
ORDER BY CAST(stationary_stop_seconds AS REAL) DESC
LIMIT 25;

-- Q23. Which pit-lane elapsed-time records exceed two minutes and need data-quality review?
-- These records may span red-flag stoppages; they are not ordinary pit-lane transit times.
SELECT event_name, lap_number, driver_name, team_name, stationary_stop_seconds,
       lane_duration_seconds, red_flag_message_in_session,
       nearest_race_control_message, quality_note
FROM pit_lane_duration_exceptions_2026
ORDER BY CAST(lane_duration_seconds AS REAL) DESC;

-- Q24. What selected Qatar FP1 indicators are available and what are their limits?
-- The table is a dated addendum, not full telemetry or an input to the pre-event backtest.
SELECT indicator, value, unit, context, interpretation_limit,
       primary_source, secondary_source
FROM qatar_fp1_indicators_2026
ORDER BY indicator_id;

-- Q25. What does the later FIA decision establish about the Qatar FP1 pit-exit incident?
-- A specific official finding; do not generalize it to unrelated stops.
SELECT indicator, value, context, interpretation_limit, primary_source
FROM qatar_fp1_indicators_2026
WHERE indicator='FIA_decision_Hadjar_pit_exit';

-- Q26. How many FP1 entries appear in the FIA deleted-lap-time document?
-- The listed-record count includes PIT/NEXT LAP markers; do not call all records flying laps.
SELECT indicator, value, unit, context, interpretation_limit, primary_source
FROM qatar_fp1_indicators_2026
WHERE indicator='track_limit_lap_time_entries_deleted';

-- Q27. How complete and time-aligned are pit / tyre / weather joins by season?
-- Exact timestamps and ambiguous stint matches remain visible in the CSV table.
SELECT season,
       COUNT(*) AS pit_visits,
       SUM(CASE WHEN nearest_weather_timestamp_utc<>'' THEN 1 ELSE 0 END) AS weather_matches,
       SUM(CASE WHEN pre_stop_compound<>'' THEN 1 ELSE 0 END) AS unique_pre_stint_matches,
       SUM(CASE WHEN pre_stint_join_basis='ambiguous' THEN 1 ELSE 0 END) AS ambiguous_pre_stint_matches,
       SUM(CASE WHEN pre_stint_join_basis='unmatched' THEN 1 ELSE 0 END) AS unmatched_pre_stint,
       ROUND(AVG(CAST(weather_offset_absolute_seconds AS REAL)),2) AS mean_abs_weather_offset_seconds,
       MAX(CAST(weather_offset_absolute_seconds AS REAL)) AS max_abs_weather_offset_seconds
FROM pit_weather_context_2025_2026
GROUP BY season
ORDER BY season;

-- Q28. Which longer pit stops coincide with a rain-flag sample or compound change?
-- Context only. The nearest sample is not necessarily the condition at the decision instant.
SELECT season, event_name, driver_name, pit_lap, stationary_stop_seconds,
       pre_stop_compound, post_stop_compound, rainfall_flag,
       air_temperature_c, track_temperature_c,
       weather_offset_absolute_seconds, weather_sample_relative_to_pit,
       pre_stint_join_basis
FROM pit_weather_context_2025_2026
WHERE CAST(stationary_stop_seconds AS REAL)>=5
  AND (CAST(rainfall_flag AS INTEGER)=1 OR
       (pre_stop_compound<>'' AND post_stop_compound<>'' AND pre_stop_compound<>post_stop_compound))
ORDER BY CAST(stationary_stop_seconds AS REAL) DESC;

-- Q29. What session forecasts were captured in the Qatar 17:38 UTC forecast snapshot?
-- Forecast values are not observed weather; join to measured session weather after the weekend.
SELECT retrieved_at_utc, session, session_start_utc,
       forecast_air_temperature_c, rain_chance_percent, humidity_percent,
       wind_speed_kmh, wind_gust_kmh, wind_direction, wind_direction_degrees,
       weather_provider, interpretation_limit
FROM qatar_weather_forecast_snapshots_2026
ORDER BY session_start_utc;

-- Q30. What official Qatar weekend session classifications were available at each checkpoint?
-- An in-progress page with no result is an availability status, not a zero-result classification.
SELECT checked_at_utc, event_name, session, scheduled_start_utc, scheduled_end_utc,
       availability_status, official_result_page, notes
FROM qatar_session_availability_2026
ORDER BY checked_at_utc;

-- Q31. What did the official FIA Qatar event decisions establish, and what did they not establish?
-- Keep each conclusion tied to the specific stewarded event and avoid causal generalization.
SELECT document_number, document_title, session_or_event_phase, subject,
       reported_time_local, fact_reported, regulation_basis, steward_finding,
       outcome, interpretation_limit, source_url, retrieved_at_utc
FROM qatar_event_steward_decisions_2026
ORDER BY CAST(document_number AS INTEGER);

-- Q32. What are the frozen pre-qualifying Qatar and Abu Dhabi winner rankings?
-- Heuristic rank is not a win probability; retain the snapshot_utc cutoff.
SELECT snapshot_utc, event_name, race_date, forecast_rank, driver_name,
       constructor, recent_five_gp_points, venue_2025_points,
       qatar_fp2_position, projected_event_points,
       low_sensitivity_points, high_sensitivity_points, evidence_note
FROM f1_2026_forecast_event_driver
WHERE forecast_rank <= 5
ORDER BY event_name, CAST(forecast_rank AS INTEGER);

-- Q33. What are the projected final driver standings and sensitivity scenarios?
-- Low/high values are analyst sensitivity scenarios, not confidence intervals.
SELECT projected_position, entity AS driver, current_points,
       qatar_projected_points, abu_dhabi_projected_points,
       projected_final_points, low_scenario_final_points,
       high_scenario_final_points, snapshot_utc
FROM f1_2026_projected_final_standings
WHERE entity_type='Driver'
ORDER BY CAST(projected_position AS INTEGER);

-- Q34. What are the projected constructor totals at the same frozen cutoff?
SELECT projected_position, entity AS constructor, current_points,
       qatar_projected_points, abu_dhabi_projected_points,
       projected_final_points, low_scenario_final_points,
       high_scenario_final_points, snapshot_utc
FROM f1_2026_projected_final_standings
WHERE entity_type='Constructor'
ORDER BY CAST(projected_position AS INTEGER);
