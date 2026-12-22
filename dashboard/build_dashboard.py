from pathlib import Path
from collections import defaultdict
from datetime import datetime
from bisect import bisect_right
import csv, json, math
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
def read(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def number(v,default=None):
    try:
        n=float(v)
        return n if math.isfinite(n) else default
    except (ValueError,TypeError):return default
def stamp(s):return datetime.fromisoformat(s.replace('Z','+00:00')).timestamp()
P6=ROOT/'data'
season=read(P6/'processed/season_comparison_event_2025_2026.csv')
validation=read(P6/'validation/abu_dhabi_race_day_validation_2026-12-07.csv')
summary=read(P6/'processed/race_winner_backtest_metrics_2026.csv')[0]
rules=read(P6/'research/regulation_change_log_2026.csv')
audience=read(P6/'research/audience_yoy_comparison_2025_2026.csv')
views=read(P6/'research/driver_rule_views_2026.csv')
DATA={'season':[[r['season'],r['event_name'],r['circuit'],number(r['mean_stop_seconds']),number(r['pit_visits']),number(r['overtakes_api']),number(r['mean_track_c']),number(r['rain_flag_samples']),number(r['stints'])] for r in season],
 'validation':[[r['driver'],number(r['predicted_finish_position']),number(r['actual_finish_position']),number(r['predicted_points']),number(r['actual_points'])] for r in validation],
 'summary':summary,'rules':[[r['rule_area'],r['change_summary'],r['effective_status']] for r in rules],
 'audience':[[r['metric'],r['channel'],r['period'],r['2025_index'],r['2026_index'],r['reported_change'],r['reported_2026_level'],r['limitations'],r['source_id']] for r in audience],
 'views':[[r['driver'],r['event_or_context'],r['statement_summary'],r['topic'],r['interpretation_limit']] for r in views]}

def write_dashboard(data):
    template=(HERE/'index.html').read_text(encoding='utf8')
    css=(HERE/'styles.css').read_text(encoding='utf8')
    def script(s):return '<script>'+s.replace('</script','<\\/script')+'</script>'
    payload=json.dumps(data,ensure_ascii=True,separators=(',',':'),allow_nan=False).replace('<','\\u003c')
    html=template.replace('<link rel="stylesheet" href="styles.css">','<style>'+css+'</style>').replace('<body>','<body class="single">')
    html=html.replace('<script src="data.js"></script>',script('window.STUDIO_VIEW= 5;window.F1_DATA='+payload+';'))
    for name in ['app.js','three.min.js','engineering.js','studio_ui.js']:
        html=html.replace('<script src="'+name+'"></script>',script((HERE/name).read_text(encoding='utf8')))
    out=ROOT/'outputs/interactive_dashboard.html'
    out.parent.mkdir(exist_ok=True)
    out.write_text(html,encoding='utf8')
    print('Created',out)
write_dashboard(DATA)
