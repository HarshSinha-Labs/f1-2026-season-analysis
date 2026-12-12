"""Create an explicitly non-diagnostic review list for slow stationary stops."""
from __future__ import annotations

import csv
import re
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed"
OUT = DATA / "pit_stop_review_candidates_2026.csv"
LANE_OUT = DATA / "pit_lane_duration_exceptions_2026.csv"


def read(name):
    with (DATA / name).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def dt(value):
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def seconds(value):
    try:
        return float(value)
    except (ValueError, TypeError):
        return None


def main():
    pits = read("race_pit_2026.csv")
    drivers = {(r["session_key"], r["driver_number"]): r for r in read("race_drivers_2026.csv")}
    results = {(r["session_key"], r["driver_number"]): r for r in read("race_session_result_2026.csv")}
    weather_by_session = {}
    for r in read("race_weather_2026.csv"):
        if (t := dt(r["date"])):
            weather_by_session.setdefault(r["session_key"], []).append((t, r))
    control_by_session = {}
    for r in read("race_race_control_2026.csv"):
        if (t := dt(r["date"])):
            control_by_session.setdefault(r["session_key"], []).append((t, r))
    for values in (*weather_by_session.values(), *control_by_session.values()):
        values.sort(key=lambda x: x[0])

    out = []
    for p in pits:
        stop = seconds(p["stop_duration"])
        if stop is None or stop < 5:
            continue
        key = (p["session_key"], p["driver_number"])
        d, result = drivers.get(key, {}), results.get(key, {})
        pit_time = dt(p["date"])
        weather = weather_by_session.get(p["session_key"], [])
        nearest_weather = min(weather, key=lambda x: abs((x[0] - pit_time).total_seconds())) if weather and pit_time else None
        nearby_controls = [(abs((t-pit_time).total_seconds()), t, r) for t,r in control_by_session.get(p["session_key"], []) if pit_time and abs((t-pit_time).total_seconds()) <= 120]
        nearby_controls.sort(key=lambda x: x[0])
        nearest_control = nearby_controls[0] if nearby_controls else None
        wr = nearest_weather[1] if nearest_weather else {}
        cr = nearest_control[2] if nearest_control else {}
        out.append({
            "session_key": p["session_key"], "event_name": p["event_name"], "country_name": p["country_name"],
            "circuit_short_name": p["circuit_short_name"], "pit_timestamp_utc": p["date"], "lap_number": p["lap_number"],
            "driver_number": p["driver_number"], "driver_code": d.get("name_acronym", ""), "driver_name": d.get("full_name", ""),
            "team_name": d.get("team_name", ""), "final_position_api": result.get("position", ""),
            "stationary_stop_seconds": p["stop_duration"], "pit_lane_duration_seconds": p["lane_duration"],
            "nearest_weather_timestamp_utc": wr.get("date", ""),
            "nearest_weather_offset_seconds": round((nearest_weather[0]-pit_time).total_seconds(),1) if nearest_weather else "",
            "air_temperature_c": wr.get("air_temperature", ""), "track_temperature_c": wr.get("track_temperature", ""),
            "rainfall_flag": wr.get("rainfall", ""), "wind_speed_m_s": wr.get("wind_speed", ""),
            "nearby_race_control_offset_seconds": round((nearest_control[1]-pit_time).total_seconds(),1) if nearest_control else "",
            "nearby_race_control_category": cr.get("category", ""), "nearby_race_control_message": cr.get("message", ""),
            "review_flag": "Stationary duration >=5 seconds; review context only",
            "cause_status": "Unknown: API timing does not identify crew or mechanical cause",
        })
    out.sort(key=lambda r: float(r["stationary_stop_seconds"]), reverse=True)
    fields = list(out[0]) if out else []
    with OUT.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader(); writer.writerows(out)
    print(f"Created {OUT}: {len(out)} review candidates; no cause assigned")

    lane_out = []
    for p in pits:
        lane = seconds(p["lane_duration"])
        if lane is None or lane <= 120:
            continue
        key = (p["session_key"], p["driver_number"])
        d, result = drivers.get(key, {}), results.get(key, {})
        pit_time = dt(p["date"])
        controls = control_by_session.get(p["session_key"], [])
        red_flag = any(re.search(r"\bRED FLAG\b", r["message"].upper()) or "RACE SUSPENDED" in r["message"].upper() for _,r in controls)
        nearby = [(abs((t-pit_time).total_seconds()), t, r) for t,r in controls if pit_time and abs((t-pit_time).total_seconds()) <= 120]
        nearby.sort(key=lambda x:x[0]); nearest = nearby[0] if nearby else None
        lane_out.append({
            "session_key":p["session_key"],"event_name":p["event_name"],"lap_number":p["lap_number"],
            "pit_timestamp_utc":p["date"],"driver_number":p["driver_number"],"driver_code":d.get("name_acronym",""),
            "driver_name":d.get("full_name",""),"team_name":d.get("team_name",""),"final_position_api":result.get("position",""),
            "stationary_stop_seconds":p["stop_duration"],"lane_duration_seconds":p["lane_duration"],
            "red_flag_message_in_session":str(red_flag).lower(),
            "nearest_race_control_offset_seconds":round((nearest[1]-pit_time).total_seconds(),1) if nearest else "",
            "nearest_race_control_message":nearest[2].get("message","") if nearest else "",
            "quality_note":"Session has a red-flag/suspension message; verify whether elapsed lane duration spans the stoppage before interpreting." if red_flag else "Extreme lane-duration outlier without a session red-flag message; verify the source record before interpreting.",
        })
    lane_out.sort(key=lambda r:float(r["lane_duration_seconds"]),reverse=True)
    lane_fields=list(lane_out[0]) if lane_out else []
    with LANE_OUT.open("w",encoding="utf-8",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=lane_fields);writer.writeheader();writer.writerows(lane_out)
    red_count=sum(r["red_flag_message_in_session"]=="true" for r in lane_out)
    print(f"Created {LANE_OUT}: {len(lane_out)} lane-duration exceptions; {red_count} in sessions with red-flag messages")


if __name__ == "__main__":
    main()
