from __future__ import annotations

import csv
from collections import defaultdict
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed"
OUT = DATA / "pit_weather_context_2025_2026.csv"


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def epoch(value: str) -> float | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp()
    except ValueError:
        return None


def lap(value: str) -> int | None:
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


output: list[dict[str, str]] = []
summaries = []
for season in (2025, 2026):
    pits = read_csv(DATA / f"race_pit_{season}.csv")
    stints = read_csv(DATA / f"race_stints_{season}.csv")
    weather = read_csv(DATA / f"race_weather_{season}.csv")
    drivers = read_csv(DATA / f"race_drivers_{season}.csv")

    stints_by_driver: dict[tuple[str, str], list[dict[str, str]]] = defaultdict(list)
    for row in stints:
        stints_by_driver[(row["session_key"], row["driver_number"])].append(row)
    for rows in stints_by_driver.values():
        rows.sort(key=lambda r: lap(r["lap_start"]) or 0)

    weather_by_session: dict[str, list[tuple[float, dict[str, str]]]] = defaultdict(list)
    for row in weather:
        t = epoch(row["date"])
        if t is not None:
            weather_by_session[row["session_key"]].append((t, row))

    driver_lookup = {(d["session_key"], d["driver_number"]): d for d in drivers}
    matched_weather = 0
    matched_pre_stint = 0
    ambiguous_pre_stint = 0
    matched_post_stint = 0
    offsets: list[float] = []

    for pit in pits:
        pit_lap = lap(pit["lap_number"])
        pit_ts = epoch(pit["date"])
        candidates = stints_by_driver[(pit["session_key"], pit["driver_number"])]

        pre = []
        pre_basis = "unmatched"
        if pit_lap is not None:
            pre = [s for s in candidates if lap(s["lap_end"]) == pit_lap]
            if pre:
                pre_basis = "stint_lap_end_equals_pit_lap"
            else:
                pre = [s for s in candidates if lap(s["lap_end"]) == pit_lap - 1]
                if pre:
                    pre_basis = "stint_lap_end_equals_previous_lap"
        post = [s for s in candidates if pit_lap is not None and lap(s["lap_start"]) == pit_lap + 1]
        # Duplicate stint boundaries should not silently multiply pit rows.
        pre_row = pre[-1] if len(pre) == 1 else {}
        post_row = post[0] if len(post) == 1 else {}
        if len(pre) == 1:
            matched_pre_stint += 1
        elif len(pre) > 1:
            ambiguous_pre_stint += 1
            pre_basis = "ambiguous"
        else:
            pre_basis = "ambiguous" if pre else "unmatched"
        if len(post) == 1:
            matched_post_stint += 1

        nearest = None
        if pit_ts is not None and weather_by_session[pit["session_key"]]:
            nearest = min(weather_by_session[pit["session_key"]], key=lambda item: abs(item[0] - pit_ts))
        weather_row: dict[str, str] = {}
        offset_abs = ""
        offset_signed = ""
        relative = "unmatched"
        if nearest:
            weather_ts, weather_row = nearest
            signed = weather_ts - pit_ts
            offset_abs = f"{abs(signed):.3f}"
            offset_signed = f"{signed:.3f}"
            relative = "after" if signed > 0 else "before" if signed < 0 else "same time"
            matched_weather += 1
            offsets.append(abs(signed))

        driver = driver_lookup.get((pit["session_key"], pit["driver_number"]), {})
        output.append({
            "season": str(season),
            "session_key": pit["session_key"],
            "event_name": pit["event_name"],
            "country_name": pit["country_name"],
            "circuit_short_name": pit["circuit_short_name"],
            "driver_number": pit["driver_number"],
            "driver_code": driver.get("name_acronym", ""),
            "driver_name": driver.get("full_name", ""),
            "team_name": driver.get("team_name", ""),
            "pit_lap": pit["lap_number"],
            "pit_timestamp_utc": pit["date"],
            "stationary_stop_seconds": pit["stop_duration"],
            "pit_lane_duration_seconds": pit["lane_duration"],
            "pre_stop_compound": pre_row.get("compound", ""),
            "pre_stint_lap_end": pre_row.get("lap_end", ""),
            "pre_stint_join_basis": pre_basis,
            "post_stop_compound": post_row.get("compound", ""),
            "post_stint_lap_start": post_row.get("lap_start", ""),
            "nearest_weather_timestamp_utc": weather_row.get("date", ""),
            "weather_offset_absolute_seconds": offset_abs,
            "weather_sample_offset_signed_seconds": offset_signed,
            "weather_sample_relative_to_pit": relative,
            "air_temperature_c": weather_row.get("air_temperature", ""),
            "track_temperature_c": weather_row.get("track_temperature", ""),
            "rainfall_flag": weather_row.get("rainfall", ""),
            "humidity_percent": weather_row.get("humidity", ""),
            "wind_speed_m_s": weather_row.get("wind_speed", ""),
            "wind_direction_degrees": weather_row.get("wind_direction", ""),
        })

    summaries.append((season, len(pits), matched_pre_stint, ambiguous_pre_stint, matched_post_stint, matched_weather, offsets))

fields = list(output[0]) if output else []
with OUT.open("w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
    writer.writeheader()
    writer.writerows(output)

print(f"Created {OUT} ({len(output)} pit visits)")
for season, pit_count, pre_count, ambiguous_count, post_count, weather_count, offsets in summaries:
    offsets.sort()
    p90 = offsets[int(0.9 * (len(offsets) - 1))] if offsets else None
    med = (offsets[len(offsets)//2] + offsets[(len(offsets)-1)//2]) / 2 if offsets else None
    print(f"{season}: pit={pit_count}; pre_stint_match={pre_count}; pre_stint_ambiguous={ambiguous_count}; pre_stint_unmatched={pit_count-pre_count-ambiguous_count}; post_stint_match={post_count}; nearest_weather={weather_count}; weather_offset_median_s={med:.3f}; p90_s={p90:.3f}; max_s={max(offsets):.3f}")
