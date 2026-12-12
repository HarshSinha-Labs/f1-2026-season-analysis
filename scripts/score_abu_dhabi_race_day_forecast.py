#!/usr/bin/env python3
"""Score the frozen Abu Dhabi 2026 forecast against FIA Doc 63."""
from pathlib import Path
import csv

ROOT = Path(__file__).resolve().parents[1]
VAL = ROOT / "data" / "validation"
RESEARCH = ROOT / "data" / "research"
OUT = ROOT / "outputs" / "f1_2026_portfolio"
SRC = "https://www.fia.com/system/files/decision-document/2026_abu_dhabi_grand_prix_-_final_race_classification.pdf"
ACTUAL = [
    (3,"Max Verstappen","VER",1,25,"CLASSIFIED"),(81,"Oscar Piastri","PIA",2,18,"CLASSIFIED"),(12,"Kimi Antonelli","ANT",3,15,"CLASSIFIED"),(63,"George Russell","RUS",4,12,"CLASSIFIED"),(1,"Lando Norris","NOR",5,10,"CLASSIFIED"),(44,"Lewis Hamilton","HAM",6,8,"CLASSIFIED"),(16,"Charles Leclerc","LEC",7,6,"CLASSIFIED"),(6,"Isack Hadjar","HAD",8,4,"CLASSIFIED"),(10,"Pierre Gasly","GAS",9,2,"CLASSIFIED"),(87,"Oliver Bearman","BEA",10,1,"CLASSIFIED"),(43,"Franco Colapinto","COL",11,0,"CLASSIFIED"),(27,"Nico Hulkenberg","HUL",12,0,"CLASSIFIED"),(30,"Liam Lawson","LAW",13,0,"CLASSIFIED"),(55,"Carlos Sainz","SAI",14,0,"CLASSIFIED"),(51,"Rafael Camara","CAM",15,0,"CLASSIFIED"),(14,"Fernando Alonso","ALO",16,0,"CLASSIFIED"),(23,"Alexander Albon","ALB",17,0,"CLASSIFIED"),(18,"Lance Stroll","STR",18,0,"CLASSIFIED"),(11,"Sergio Perez","PER",19,0,"CLASSIFIED"),(5,"Gabriel Bortoleto","BOR",None,0,"DNF"),(77,"Valtteri Bottas","BOT",None,0,"DNF"),(41,"Arvid Lindblad","LIN",None,0,"DNF")]

def main():
    VAL.mkdir(parents=True, exist_ok=True); RESEARCH.mkdir(exist_ok=True); OUT.mkdir(parents=True, exist_ok=True)
    with (VAL / "abu_dhabi_race_day_forecast_2026-12-06.csv").open(encoding="utf-8-sig", newline="") as f:
        forecast = list(csv.DictReader(f))
    with (RESEARCH / "abu_dhabi_final_classification_2026.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w=csv.writer(f); w.writerow(["driver_number","driver","driver_code","official_finish_position","official_points","status","source_document","source_url","retrieved_date"])
        w.writerows([(*r,"FIA Doc 63, Final Race Classification",SRC,"2026-12-07") for r in ACTUAL])
    actual={str(r[0]):r for r in ACTUAL}; ledger=[]
    for p in forecast:
        a=actual[p["driver_number"]]; pos=a[3]; pts=a[4]
        ledger.append({"forecast_id":p["forecast_id"],"snapshot_utc":p["snapshot_utc"],"driver_number":p["driver_number"],"driver":p["driver"],"predicted_finish_position":p["predicted_finish_position"],"actual_finish_position":"" if pos is None else pos,"actual_status":a[5],"predicted_points":p["forecast_event_points"],"actual_points":pts,"absolute_position_error":"" if pos is None else abs(int(p["predicted_finish_position"])-pos),"absolute_points_error":abs(int(p["forecast_event_points"])-pts),"source_document":"FIA Doc 63 Final Race Classification"})
    with (VAL / "abu_dhabi_race_day_validation_2026-12-07.csv").open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(ledger[0])); w.writeheader(); w.writerows(ledger)
    classified=[r for r in ledger if r["actual_status"]=="CLASSIFIED"]
    a_top={r["driver_number"] for r in classified if int(r["actual_finish_position"])<=10}; p_top={r["driver_number"] for r in ledger if int(r["predicted_finish_position"])<=10}
    a_pod={r["driver_number"] for r in classified if int(r["actual_finish_position"])<=3}; p_pod={r["driver_number"] for r in ledger if int(r["predicted_finish_position"])<=3}
    pe=[int(r["absolute_position_error"]) for r in classified]; pts=[int(r["absolute_points_error"]) for r in ledger]
    exact=sum(int(r["predicted_finish_position"])==int(r["actual_finish_position"]) for r in classified)
    exact_pod=sum(int(r["predicted_finish_position"])==int(r["actual_finish_position"]) for r in classified if int(r["predicted_finish_position"])<=3)
    metrics=[("Exact winner","0/1","0%","Hadjar predicted; Verstappen actual"),("Podium driver coverage",f"{len(p_pod&a_pod)}/3",f"{100*len(p_pod&a_pod)/3:.1f}%","Set overlap, regardless of order"),("Exact podium positions",f"{exact_pod}/3",f"{100*exact_pod/3:.1f}%","Correct driver in correct P1/P2/P3 slot"),("Top-ten driver coverage",f"{len(p_top&a_top)}/10",f"{100*len(p_top&a_top)/10:.1f}%","Intersection of forecast and actual top ten"),("Exact classified finishing places",f"{exact}/{len(classified)}",f"{100*exact/len(classified):.1f}%","DNFs excluded; exact classified place only"),("Classified-position MAE",f"{sum(pe)/len(pe):.3f} places",f"n={len(pe)}","Mean absolute place error; DNFs excluded"),("Points MAE",f"{sum(pts)/len(pts):.3f} points",f"n={len(pts)}","Mean absolute points error; all 22 starters"),("Total absolute points error",str(sum(pts)),"points","Sum across starters"),("Forecast points total",str(sum(int(r["predicted_points"]) for r in ledger)),"points","Standard top-ten points mapping"),("Actual points total",str(sum(int(r["actual_points"]) for r in ledger)),"points","Official classification points")]
    with (VAL / "abu_dhabi_race_day_accuracy_2026-12-07.csv").open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.writer(f); w.writerow(["metric","score","rate_or_denominator","definition"]); w.writerows(metrics)
    table="\n".join(f"| {m} | {s} | {rate} | {definition} |" for m,s,rate,definition in metrics)
    pos_mae=sum(pe)/len(pe); pts_mae=sum(pts)/len(pts)
    md=f"""# Abu Dhabi 2026 race-day forecast validation

**Forecast frozen:** 2026-12-06 12:48:45 UTC, before race start. **Scored:** 2026-12-07.

## Outcome

The frozen grid-order baseline picked Isack Hadjar to win. Max Verstappen won: **0/1 exact winner**. The forecast captured **1/3** podium drivers (Antonelli), **0/3** exact podium positions, and **8/10** actual top-ten drivers. Among 19 classified drivers, exact places were **3/19** and position MAE was **{pos_mae:.3f} places**. Points MAE was **{pts_mae:.3f} per starter** across all 22 drivers.

| Metric | Score | Rate / denominator | Definition |
|---|---:|---:|---|
{table}

The 101-point forecast total equals the 101 official points awarded to the top ten because both use the same fixed scoring schedule. This equality is an accounting invariant, not evidence of predictive accuracy.

## What the score says

The published-grid baseline preserved much of the top-ten group but did not identify the winner or reproduce podium order. It is a transparent comparator, not a probabilistic forecast. One race cannot validate the earlier 40% historical winner rate, support a 70% accuracy claim, or estimate season-wide reliability. Use the multi-event backtest for historical rates and this live event as a separate one-race observation.

The FIA race report describes context absent from a grid-only ranking: a lap-3 Virtual Safety Car after the Gasly–Lindblad collision; pit sequencing around laps 15–16, including a delayed Antonelli release; and Verstappen's later pass for the lead. These documented events are not quantified causal contributions to the forecast error. FIA Doc 63 includes post-race five-second penalties for Norris and Lawson and notes an appeal-intent caveat.

## Improvement actions

1. Keep the original forecast immutable and retain this joined scorecard.
2. Add timestamped pre-race grid, recent race pace, tyre allocation/stints, weather, pit strategy, safety-car likelihood, reliability, penalties, and track overtaking context as separate features.
3. Store every feature with an as-of timestamp so no post-start information enters the forecast.
4. Backtest chronologically against grid-only and simple form baselines. Report winner hit rate, podium/top-ten coverage, rank MAE and points MAE with denominators.
5. Do not publish confidence percentages until out-of-sample calibration supports them.

## Sources and files

Primary result: [FIA Doc 63, Final Race Classification]({SRC}). Race context: [FIA race report](https://api.fia.com/news/f1-verstappen-takes-dramatic-abu-dhabi-victory-after-late-pass-piastri).

Reproducible script: `scripts/score_abu_dhabi_race_day_forecast.py`. Source rows: `data/research/abu_dhabi_final_classification_2026.csv`. Joined scorecard: `data/validation/abu_dhabi_race_day_validation_2026-12-07.csv`. Metrics: `data/validation/abu_dhabi_race_day_accuracy_2026-12-07.csv`.
"""
    (VAL/"abu_dhabi_race_day_error_review_2026-12-07.md").write_text(md,encoding="utf-8")
    print(f"Drivers: {len(ledger)}; classified: {len(classified)}; winner 0/1; podium {len(p_pod&a_pod)}/3; top ten {len(p_top&a_top)}/10; position MAE {pos_mae:.3f}; points MAE {pts_mae:.3f}")

if __name__=="__main__": main()
