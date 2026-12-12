#!/usr/bin/env python3
"""Rebuild the 2026 Jolpica tables from retained paginated JSON snapshots."""
from __future__ import annotations

import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"


def pages(endpoint: str) -> list[dict]:
    files = list(RAW.glob(f"2026_{endpoint}*.json"))
    def offset(path: Path) -> int:
        match = re.search(r"_offset(\d+)\.json$", path.name)
        return int(match.group(1)) if match else 0
    files.sort(key=offset)
    if not files:
        raise FileNotFoundError(f"No raw 2026 {endpoint} JSON found in {RAW}")
    return [json.loads(path.read_text(encoding="utf-8")) for path in files]


def race_rows(source_pages: list[dict], container: str, *, qualifying: bool = False, sprint: bool = False) -> list[dict]:
    out = []
    for page in source_pages:
        for race in page["MRData"]["RaceTable"]["Races"]:
            for row in race.get(container, []):
                circuit = race["Circuit"]
                driver = row["Driver"]
                team = row["Constructor"]
                if qualifying:
                    out.append({
                        "season": "2026", "round": race["round"], "race_name": race["raceName"], "race_date": race["date"],
                        "circuit": circuit["circuitName"], "driver_id": driver["driverId"], "driver_code": driver.get("code", ""),
                        "driver_name": f"{driver['givenName']} {driver['familyName']}", "constructor_id": team["constructorId"],
                        "constructor": team["name"], "grid_position": row.get("position", ""), "q1": row.get("Q1", ""),
                        "q2": row.get("Q2", ""), "q3": row.get("Q3", ""),
                    })
                    continue
                if sprint:
                    time_obj = row.get("Time", {})
                    out.append({
                        "season": "2026", "round": race["round"], "race_name": race["raceName"], "race_date": race["date"],
                        "circuit": circuit["circuitName"], "driver_id": driver["driverId"], "driver_code": driver.get("code", ""),
                        "driver_name": f"{driver['givenName']} {driver['familyName']}", "constructor_id": team["constructorId"],
                        "constructor": team["name"], "grid": row.get("grid", ""), "position": row.get("position", ""),
                        "points": row.get("points", ""), "laps": row.get("laps", ""), "status": row.get("status", ""),
                        "sprint_time": time_obj.get("time", ""),
                    })
                    continue
                time_obj = row.get("Time", {})
                fastest = row.get("FastestLap", {})
                fastest_time = fastest.get("Time", {})
                out.append({
                    "season": "2026", "round": race["round"], "race_name": race["raceName"], "race_date": race["date"],
                    "circuit_id": circuit["circuitId"], "circuit": circuit["circuitName"], "driver_id": driver["driverId"],
                    "driver_code": driver.get("code", ""), "driver_name": f"{driver['givenName']} {driver['familyName']}",
                    "constructor_id": team["constructorId"], "constructor": team["name"], "grid": row.get("grid", ""),
                    "position": row.get("position", ""), "position_text": row.get("positionText", ""), "points": row.get("points", ""),
                    "completed_laps": row.get("laps", ""), "status": row.get("status", ""), "race_time": time_obj.get("time", ""),
                    "race_millis": time_obj.get("millis", ""), "fastest_lap_rank": fastest.get("rank", ""),
                    "fastest_lap_number": fastest.get("lap", ""), "fastest_lap_time": fastest_time.get("time", ""),
                    "fastest_lap_speed": fastest.get("AverageSpeed", {}).get("speed", ""),
                })
    return out


def standings(source_path: Path, key: str, kind: str) -> list[dict]:
    data = json.loads(source_path.read_text(encoding="utf-8"))
    out = []
    for snapshot in data["MRData"]["StandingsTable"]["StandingsLists"]:
        for item in snapshot.get(key, []):
            driver = item.get("Driver", {})
            team = item.get("Constructor", {})
            row = {"season": snapshot.get("season", "2026"), "round": snapshot.get("round", ""),
                   "position": item.get("position", ""), "points": item.get("points", ""), "wins": item.get("wins", "")}
            if kind == "driver":
                row.update({"driver_id": driver.get("driverId", ""), "driver_code": driver.get("code", ""),
                            "driver_name": f"{driver.get('givenName', '')} {driver.get('familyName', '')}".strip(),
                            "constructor": team.get("name", "")})
            else:
                row.update({"constructor_id": team.get("constructorId", ""), "constructor": team.get("name", "")})
            out.append(row)
    return out


def write(filename: str, rows: list[dict]) -> None:
    if not rows:
        raise ValueError(f"Refusing to write empty output: {filename}")
    with (OUT / filename).open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def source_total(source_pages: list[dict]) -> int:
    return int(source_pages[0]["MRData"]["total"])


def ensure_unique(rows: list[dict], keys: tuple[str, ...], filename: str) -> None:
    seen = set()
    for row in rows:
        key = tuple(row[k] for k in keys)
        if key in seen:
            raise ValueError(f"Duplicate source key in {filename}: {key}")
        seen.add(key)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    result_pages = pages("results")
    qualifying_pages = pages("qualifying")
    sprint_pages = pages("sprint")
    result = race_rows(result_pages, "Results")
    qualifying = race_rows(qualifying_pages, "QualifyingResults", qualifying=True)
    sprint = race_rows(sprint_pages, "SprintResults", sprint=True)
    driver_path = RAW / "2026_driverStandings.json"
    constructor_path = RAW / "2026_constructorStandings.json"
    drivers = standings(driver_path, "DriverStandings", "driver")
    constructors = standings(constructor_path, "ConstructorStandings", "constructor")
    driver_snapshot = json.loads(driver_path.read_text(encoding="utf-8"))
    constructor_snapshot = json.loads(constructor_path.read_text(encoding="utf-8"))
    def place(value: str) -> int:
        return int(value) if str(value).isdigit() else 999
    result.sort(key=lambda r: (int(r["round"]), place(r["position"]), r["driver_id"]))
    qualifying.sort(key=lambda r: (int(r["round"]), place(r["grid_position"]), r["driver_id"]))
    sprint.sort(key=lambda r: (int(r["round"]), place(r["position"]), r["driver_id"]))
    drivers.sort(key=lambda r: place(r["position"]))
    constructors.sort(key=lambda r: place(r["position"]))
    outputs = [
        ("race_results_2026.csv", result, source_total(result_pages), ("round", "driver_id")),
        ("qualifying_results_2026.csv", qualifying, source_total(qualifying_pages), ("round", "driver_id")),
        ("sprint_results_2026.csv", sprint, source_total(sprint_pages), ("round", "driver_id")),
        ("driver_standings_snapshot_2026.csv", drivers, int(driver_snapshot["MRData"]["total"]), ("driver_id",)),
        ("constructor_standings_snapshot_2026.csv", constructors, int(constructor_snapshot["MRData"]["total"]), ("constructor_id",)),
    ]
    for filename, rows, expected, keys in outputs:
        if len(rows) != expected:
            raise ValueError(f"{filename}: source API total is {expected}; normalized {len(rows)} rows")
        ensure_unique(rows, keys, filename)
        write(filename, rows)
        print(f"{filename}: {len(rows)} rows")


if __name__ == "__main__":
    main()
