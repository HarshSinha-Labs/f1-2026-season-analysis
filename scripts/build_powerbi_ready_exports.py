"""Build compact star-schema CSV exports for Power BI and Tableau.

This layer keeps event-result facts separate and adds stable composite event keys.
Detailed session-level files remain in data/processed and SQLite.
"""
from __future__ import annotations

import csv
from collections import OrderedDict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
OUT = ROOT / "data" / "powerbi_ready"


def read_csv(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        return list(reader.fieldnames or []), list(reader)


def write_csv(name: str, headers: list[str], rows: list[dict[str, str]]) -> None:
    with (OUT / name).open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=headers, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def event_key(row: dict[str, str]) -> str:
    return f"{row['season']}|{row['round']}"


def append_event_fact(files: tuple[str, str], out_name: str) -> tuple[list[str], list[dict[str, str]]]:
    headers_by_year = []
    rows: list[dict[str, str]] = []
    for filename in files:
        headers, part = read_csv(PROCESSED / filename)
        headers_by_year.append(headers)
        rows.extend(part)
    # Sprint extract schemas differ by source year: preserve all source columns
    # while also creating the two stable reporting fields used across seasons.
    source_headers = list(dict.fromkeys(h for headers in headers_by_year for h in headers))
    if out_name == "fact_sprint_entries.csv":
        for field in ("completed_laps", "race_time"):
            if field not in source_headers:
                source_headers.append(field)
    for row in rows:
        row["EventKey"] = event_key(row)
        if out_name == "fact_sprint_entries.csv":
            row.setdefault("completed_laps", row.get("laps", ""))
            row.setdefault("race_time", row.get("sprint_time", ""))
    fact_headers = ["EventKey", *source_headers]
    if out_name in {"fact_race_entries.csv", "fact_qualifying_entries.csv", "fact_sprint_entries.csv"}:
        driver_field = "driver_id"
        keys = [(r["EventKey"], r[driver_field]) for r in rows]
        if len(keys) != len(set(keys)):
            raise ValueError(f"Duplicate event/driver key in {out_name}")
    rows.sort(key=lambda r: (int(r["season"]), int(r["round"]), r.get("driver_id", "")))
    write_csv(out_name, fact_headers, rows)
    return fact_headers, rows


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    sources = {
        "fact_race_entries.csv": ("race_results_2025.csv", "race_results_2026.csv"),
        "fact_qualifying_entries.csv": ("qualifying_results_2025.csv", "qualifying_results_2026.csv"),
        "fact_sprint_entries.csv": ("sprint_results_2025.csv", "sprint_results_2026.csv"),
        "fact_season_comparison_events.csv": ("season_comparison_event_2025_2026.csv",),
    }
    manifest: list[dict[str, str]] = []
    facts: dict[str, list[dict[str, str]]] = {}
    for out_name, filenames in sources.items():
        if len(filenames) == 2:
            headers, rows = append_event_fact(filenames, out_name)
            key = "EventKey + driver_id"
        else:
            headers, rows = read_csv(PROCESSED / filenames[0])
            for row in rows:
                row["EventKey"] = event_key(row)
            if len(rows) != len({row["EventKey"] for row in rows}):
                raise ValueError("Duplicate EventKey in fact_season_comparison_events.csv")
            headers = ["EventKey", *headers]
            rows.sort(key=lambda r: (int(r["season"]), int(r["round"])))
            write_csv(out_name, headers, rows)
            key = "EventKey"
        facts[out_name] = rows
        manifest.append({"table_name": out_name.removesuffix(".csv"), "file": out_name,
                         "row_count": str(len(rows)), "grain": "one row per event and driver" if "driver_id" in headers else "one row per event",
                         "key": key, "source_files": "; ".join(filenames)})

    event_rows: OrderedDict[str, dict[str, str]] = OrderedDict()
    driver_rows: OrderedDict[str, dict[str, str]] = OrderedDict()
    constructor_rows: OrderedDict[str, dict[str, str]] = OrderedDict()
    for row in facts["fact_race_entries.csv"]:
        ek = row["EventKey"]
        event = {"EventKey": ek, "season": row["season"], "round": row["round"],
                 "race_name": row["race_name"], "race_date": row["race_date"],
                 "circuit_id": row["circuit_id"], "circuit": row["circuit"]}
        if ek in event_rows and event_rows[ek] != event:
            raise ValueError(f"Conflicting event dimension values for {ek}")
        event_rows.setdefault(ek, event)
        driver_rows.setdefault(row["driver_id"], {"driver_id": row["driver_id"],
                                                    "driver_code": row["driver_code"],
                                                    "driver_name": row["driver_name"]})
        constructor_rows.setdefault(row["constructor_id"], {"constructor_id": row["constructor_id"],
                                                              "constructor": row["constructor"]})
    if len(event_rows) != len({event_key(r) for r in facts["fact_race_entries.csv"]}):
        raise ValueError("DimEvent EventKey is not unique")
    write_csv("dim_event.csv", ["EventKey", "season", "round", "race_name", "race_date", "circuit_id", "circuit"], list(event_rows.values()))
    write_csv("dim_driver.csv", ["driver_id", "driver_code", "driver_name"], list(driver_rows.values()))
    write_csv("dim_constructor.csv", ["constructor_id", "constructor"], list(constructor_rows.values()))
    manifest.extend([
        {"table_name": "dim_event", "file": "dim_event.csv", "row_count": str(len(event_rows)), "grain": "one row per season-round", "key": "EventKey", "source_files": "fact_race_entries.csv"},
        {"table_name": "dim_driver", "file": "dim_driver.csv", "row_count": str(len(driver_rows)), "grain": "one row per driver ID", "key": "driver_id", "source_files": "fact_race_entries.csv"},
        {"table_name": "dim_constructor", "file": "dim_constructor.csv", "row_count": str(len(constructor_rows)), "grain": "one row per constructor ID", "key": "constructor_id", "source_files": "fact_race_entries.csv"},
    ])
    for filename, grain, key, source in [
        ("f1_2026_forecast_event_driver.csv", "one row per snapshot, event and driver", "snapshot_utc + event_name + driver_code", "scripts/build_forecast_edition.py"),
        ("f1_2026_projected_final_standings.csv", "one row per snapshot and driver/constructor", "snapshot_utc + entity_type + entity_code", "scripts/build_forecast_edition.py"),
    ]:
        headers, rows = read_csv(OUT / filename)
        write_csv(filename, headers, rows)
        manifest.append({"table_name": filename.removesuffix(".csv"), "file": filename, "row_count": str(len(rows)), "grain": grain, "key": key, "source_files": source})
    for filename, grain, key in [
        ("abu_dhabi_candidate_weight_backtest_events_2026-12-01.csv", "one row per 2026 race and method comparison", "season + round + method"),
        ("abu_dhabi_candidate_weight_backtest_summary_2026-12-01.csv", "one row per ranking method", "period + method"),
        ("qatar_race_day_validation_2026-12-01.csv", "one row per Qatar starter", "driver_code"),
    ]:
        source_path = ROOT / "data" / "validation" / filename
        headers, rows = read_csv(source_path)
        write_csv(filename, headers, rows)
        manifest.append({"table_name": filename.removesuffix(".csv"), "file": filename,
                         "row_count": str(len(rows)), "grain": grain, "key": key,
                         "source_files": f"data/validation/{filename}"})
    forecast_file = "abu_dhabi_race_day_forecast_2026-12-06.csv"
    forecast_headers, forecast_rows = read_csv(ROOT / "data" / "validation" / forecast_file)
    write_csv(forecast_file, forecast_headers, forecast_rows)
    manifest.append({"table_name": forecast_file.removesuffix(".csv"),
                     "file": forecast_file, "row_count": str(len(forecast_rows)),
                     "grain": "one row per driver in the frozen Abu Dhabi race-day forecast",
                     "key": "forecast_id + driver_number",
                     "source_files": f"data/validation/{forecast_file}"})
    for filename, grain, key in [
        ("abu_dhabi_race_day_validation_2026-12-07.csv", "one row per frozen-forecast starter joined to FIA final classification", "forecast_id + driver_number"),
        ("abu_dhabi_race_day_accuracy_2026-12-07.csv", "one row per event-level validation metric", "metric"),
    ]:
        headers, rows = read_csv(ROOT / "data" / "validation" / filename)
        write_csv(filename, headers, rows)
        manifest.append({"table_name": filename.removesuffix(".csv"), "file": filename,
                         "row_count": str(len(rows)), "grain": grain, "key": key,
                         "source_files": f"data/validation/{filename}"})
    write_csv("bi_export_manifest.csv", ["table_name", "file", "row_count", "grain", "key", "source_files"], manifest)
    print(f"Power BI/Tableau exports written to {OUT}")
    for row in manifest:
        print(f"{row['table_name']}: {row['row_count']} rows; grain={row['grain']}; key={row['key']}")


if __name__ == "__main__":
    main()
