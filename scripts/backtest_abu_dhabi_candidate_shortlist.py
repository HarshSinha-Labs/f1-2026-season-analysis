"""Retrospectively compare the 65/35 Abu Dhabi shortlist score with grid order.

Inputs stay within this project. Features for target round r use only rounds
before r and the same event's 2025 result. This is a descriptive diagnostic,
not an independent validation: the 65/35 rule was written after the 2026
season's outcomes were observed.
"""
from __future__ import annotations

import csv
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROC = ROOT / "data" / "processed"
OUT = ROOT / "data" / "validation"
WEIGHT_FORM = 0.65
WEIGHT_VENUE = 0.35
FIRST_TARGET_ROUND = 6  # ensures five full preceding Grands Prix


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, rows: list[dict]) -> None:
    if not rows:
        raise ValueError(f"No rows to write: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def rank_event(event_rows: list[dict[str, str]], prior_rows: list[dict[str, str]], venue_rows: list[dict[str, str]]) -> list[dict]:
    prior_by_driver: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in prior_rows:
        prior_by_driver[row["driver_code"]].append(row)
    venue_by_driver = {row["driver_code"]: row for row in venue_rows}

    form_totals: dict[str, float] = {}
    for driver, rows in prior_by_driver.items():
        recent = sorted(rows, key=lambda row: int(row["round"]))[-5:]
        form_totals[driver] = sum(float(row["points"]) for row in recent)
    max_form = max(form_totals.values(), default=0.0) or 1.0
    max_venue = max((float(row["points"]) for row in venue_rows), default=0.0) or 1.0

    scored = []
    for row in event_rows:
        code = row["driver_code"]
        recent_total = form_totals.get(code, 0.0)
        venue_points = float(venue_by_driver.get(code, {}).get("points", 0) or 0)
        form_score = recent_total / max_form
        venue_score = venue_points / max_venue
        score = WEIGHT_FORM * form_score + WEIGHT_VENUE * venue_score
        scored.append({**row, "recent_five_total": recent_total, "venue_points": venue_points, "score": score})
    scored.sort(key=lambda row: (-row["score"], row["driver_code"]))
    for position, row in enumerate(scored, 1):
        row["shortlist_rank"] = position
    return scored


def main() -> None:
    races_2026 = read_csv(PROC / "race_results_2026.csv")
    races_2025 = read_csv(PROC / "race_results_2025.csv")
    by_round: dict[int, list[dict[str, str]]] = defaultdict(list)
    by_round_2025: dict[int, list[dict[str, str]]] = defaultdict(list)
    for row in races_2026:
        by_round[int(row["round"])].append(row)
    for row in races_2025:
        by_round_2025[int(row["round"])].append(row)
    round_by_name = {rows[0]["race_name"]: rnd for rnd, rows in by_round_2025.items() if rows}

    event_rows = []
    for target_round in sorted(by_round):
        if target_round < FIRST_TARGET_ROUND:
            continue
        current = by_round[target_round]
        prior = [row for rnd in range(max(1, target_round - 5), target_round) for row in by_round.get(rnd, [])]
        venue_round = round_by_name.get(current[0]["race_name"])
        venue = by_round_2025.get(venue_round, []) if venue_round else []
        ranked = rank_event(current, prior, venue)
        actual_winner = next((r["driver_code"] for r in current if int(r["position"]) == 1), "")
        actual_podium = {r["driver_code"] for r in current if r["position"] in {"1", "2", "3"}}
        candidate_top3 = {r["driver_code"] for r in ranked[:3]}
        pole = min(current, key=lambda r: (int(r["grid"]) if int(r["grid"]) > 0 else 999, r["driver_code"]))
        winner_rank = next((r["shortlist_rank"] for r in ranked if r["driver_code"] == actual_winner), None)
        event_rows.append({
            "season": 2026,
            "round": target_round,
            "event": current[0]["race_name"],
            "race_date": current[0]["race_date"],
            "feature_cutoff": f"before 2026 round {target_round}",
            "recent_window_rounds": f"{max(1, target_round - 5)}-{target_round - 1}",
            "venue_reference_year": 2025 if venue_round else "missing",
            "shortlist_pick": ranked[0]["driver_code"],
            "shortlist_pick_name": ranked[0]["driver_name"],
            "actual_winner": actual_winner,
            "shortlist_exact_winner": int(ranked[0]["driver_code"] == actual_winner),
            "shortlist_winner_rank": winner_rank,
            "shortlist_winner_top3": int(winner_rank is not None and winner_rank <= 3),
            "shortlist_podium_slots_captured": len(candidate_top3 & actual_podium),
            "shortlist_exact_podium_set": int(candidate_top3 == actual_podium),
            "grid_pick": pole["driver_code"],
            "grid_pick_name": pole["driver_name"],
            "grid_exact_winner": int(pole["driver_code"] == actual_winner),
            "grid_winner_top3": int(actual_winner in {r["driver_code"] for r in sorted(current, key=lambda r: (int(r["grid"]) if int(r["grid"]) > 0 else 999, r["driver_code"]))[:3]}),
            "grid_podium_slots_captured": len({r["driver_code"] for r in sorted(current, key=lambda r: (int(r["grid"]) if int(r["grid"]) > 0 else 999, r["driver_code"]))[:3]} & actual_podium),
            "grid_exact_podium_set": int({r["driver_code"] for r in sorted(current, key=lambda r: (int(r["grid"]) if int(r["grid"]) > 0 else 999, r["driver_code"]))[:3]} == actual_podium),
            "interpretation": "Retrospective 2026 diagnostic; 65/35 rule was specified after observing the season and is not independent validation.",
        })

    if not event_rows:
        raise ValueError("No target races available for validation")
    n = len(event_rows)
    summary = []
    for method in ("shortlist", "grid"):
        exact = sum(int(row[f"{method}_exact_winner"]) for row in event_rows)
        top3 = sum(int(row[f"{method}_winner_top3"]) for row in event_rows)
        slots = sum(int(row[f"{method}_podium_slots_captured"]) for row in event_rows)
        exact_sets = sum(int(row[f"{method}_exact_podium_set"]) for row in event_rows)
        summary.append({
            "period": "2026 rounds 6-21, pre-Qatar archive",
            "method": method,
            "events": n,
            "exact_winner_hits": exact,
            "exact_winner_rate": round(exact / n, 4),
            "winner_top3_hits": top3,
            "winner_top3_rate": round(top3 / n, 4),
            "podium_slots_captured": slots,
            "podium_slot_precision": round(slots / (3 * n), 4),
            "exact_podium_sets": exact_sets,
            "exact_podium_set_rate": round(exact_sets / n, 4),
            "weights_or_rule": "65% prior-five-GP points normalized within the field + 35% prior-year venue points normalized within the venue pool" if method == "shortlist" else "lowest penalty-adjusted starting-grid position",
            "validation_status": "descriptive only; candidate weights were specified after this season's results were observed",
        })

    OUT.mkdir(parents=True, exist_ok=True)
    write_csv(OUT / "abu_dhabi_candidate_weight_backtest_events_2026-12-01.csv", event_rows)
    write_csv(OUT / "abu_dhabi_candidate_weight_backtest_summary_2026-12-01.csv", summary)
    print(f"Events={n}")
    for row in summary:
        print(row)


if __name__ == "__main__":
    main()
