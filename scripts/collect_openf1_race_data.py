"""Download completed 2026 F1 race session detail from OpenF1.

Historical OpenF1 data is public. This script stores raw JSON by session and
endpoint, then emits normalized CSVs. It intentionally excludes future and
cancelled races. Run from any directory with Python 3.10+.
"""
from __future__ import annotations

import csv
import json
import time
import urllib.error
import urllib.parse
import urllib.request
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "processed"
BASE = "https://api.openf1.org/v1"
YEAR = int(sys.argv[1]) if len(sys.argv) > 1 else 2026
RAW = ROOT / "data" / "raw" / f"openf1_{YEAR}"
AS_OF = (datetime(2026, 11, 27, 23, 59, tzinfo=timezone.utc) if YEAR == 2026
         else datetime(YEAR, 12, 31, 23, 59, tzinfo=timezone.utc))
CANCELLED_MEETINGS = {1282, 1283} if YEAR == 2026 else set()
# These two meetings were cancelled before their scheduled race dates.
CANCELLED_MEETINGS = {1282, 1283}
CORE_ENDPOINTS = ("drivers", "laps", "stints", "pit", "weather", "race_control", "overtakes")
ENDPOINTS = (CORE_ENDPOINTS + ("starting_grid", "position", "intervals", "session_result")
             if YEAR == 2026 else CORE_ENDPOINTS)


def fetch(path: str, params: dict[str, str] | None = None) -> list[dict]:
    query = urllib.parse.urlencode(params or {})
    url = f"{BASE}/{path}" + (f"?{query}" if query else "")
    req = urllib.request.Request(url, headers={"User-Agent": "F1-2026-Portfolio-Analysis/1.0"})
    for attempt in range(5):
        try:
            with urllib.request.urlopen(req, timeout=45) as response:
                result = json.loads(response.read().decode("utf-8"))
                time.sleep(0.4)
                return result
        except urllib.error.HTTPError as exc:
            if exc.code == 404:
                # OpenF1 returns 404 for some endpoint/session combinations with no records.
                time.sleep(0.4)
                return []
            if exc.code == 429 and attempt < 4:
                time.sleep(3 * (attempt + 1))
                continue
            raise


def save_json(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")


def cached(endpoint: str, session_key: int) -> list[dict]:
    path = RAW / str(session_key) / f"{endpoint}.json"
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    rows = fetch(endpoint, {"session_key": str(session_key)})
    save_json(path, rows)
    return rows


def csv_out(filename: str, rows: list[dict]) -> None:
    if not rows:
        return
    fields = list(dict.fromkeys(k for row in rows for k in row.keys()))
    path = OUT / filename
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    sessions = fetch("sessions", {"year": str(YEAR), "session_name": "Race"})
    save_json(RAW / f"sessions_{YEAR}_race.json", sessions)
    sessions = [s for s in sessions if s.get("date_end") and s.get("meeting_key") not in CANCELLED_MEETINGS and
                datetime.fromisoformat(s["date_end"].replace("Z", "+00:00")) < AS_OF]
    sessions.sort(key=lambda s: (s.get("date_start", ""), s.get("session_key", 0)))
    all_rows: dict[str, list[dict]] = {name: [] for name in ENDPOINTS}
    manifests = []
    for session in sessions:
        key = int(session["session_key"])
        meeting = fetch("meetings", {"meeting_key": str(session["meeting_key"])})
        event = meeting[0] if meeting else {}
        info = {"session_key": key, "meeting_key": session.get("meeting_key"),
                "session_name": session.get("session_name"), "event_name": event.get("meeting_name"),
                "country_name": event.get("country_name"), "circuit_short_name": event.get("circuit_short_name"),
                "date_start": session.get("date_start"), "date_end": session.get("date_end")}
        # Cache meeting metadata alongside the session so a rerun is reproducible.
        save_json(RAW / str(key) / "session_metadata.json", [info])
        counts = {}
        for endpoint in ENDPOINTS:
            rows = cached(endpoint, key)
            counts[endpoint] = len(rows)
            all_rows[endpoint].extend([{**info, **row} for row in rows])
        manifests.append({**info, **{f"{k}_rows": v for k, v in counts.items()}})
        print(f"{event.get('meeting_name', key)}: " + ", ".join(f"{k}={v}" for k, v in counts.items()))
    for endpoint, rows in all_rows.items():
        csv_out(f"race_{endpoint}_{YEAR}.csv", rows)
    csv_out(f"race_session_manifest_{YEAR}.csv", manifests)
    print(f"Completed {len(sessions)} historical race sessions; season={YEAR}; cutoff={AS_OF.date()} UTC.")
    print(f"Raw JSON: {RAW}\nProcessed CSVs: {OUT}")


if __name__ == "__main__":
    main()
