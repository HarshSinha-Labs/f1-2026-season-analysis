import fs from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { SpreadsheetFile, Workbook } from '@oai/artifact-tool';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const OUT = path.join(ROOT, 'outputs', 'f1_2026_portfolio');
const BLUE = '#15324B', RED = '#E10600', PALE = '#F2F5F8', INK = '#17212B';

function parseCsv(text) {
  const rows = []; let row = [], field = '', quoted = false;
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    if (quoted) {
      if (c === '"' && text[i + 1] === '"') { field += '"'; i++; }
      else if (c === '"') quoted = false;
      else field += c;
    } else if (c === '"') quoted = true;
    else if (c === ',') { row.push(field); field = ''; }
    else if (c === '\n') { row.push(field.replace(/\r$/, '')); rows.push(row); row = []; field = ''; }
    else field += c;
  }
  if (field.length || row.length) { row.push(field.replace(/\r$/, '')); rows.push(row); }
  const headers = (rows.shift() || []).map((h,i)=>i===0?h.replace(/^\uFEFF/,''):h);
  const values = rows.filter(r => r.length > 1 || r[0] !== '').map(r => headers.map((_, i) => {
    const v = r[i] ?? '';
    if (v === '') return null;
    if (v === 'true') return true;
    if (v === 'false') return false;
    if (/^-?(?:\d+\.?\d*|\.\d+)$/.test(v)) return Number(v);
    return v;
  }));
  return { headers, values };
}

async function readCsv(rel) { return parseCsv(await fs.readFile(path.join(ROOT, rel), 'utf8')); }
function colName(n) { let s = ''; while (n) { const r = (n - 1) % 26; s = String.fromCharCode(65 + r) + s; n = Math.floor((n - 1) / 26); } return s; }
function addTable(wb, name, data, tableName) {
  const sheet = wb.worksheets.add(name);
  const matrix = [data.headers, ...data.values];
  const endCol = colName(data.headers.length), endRow = matrix.length;
  sheet.getRange(`A1:${endCol}${endRow}`).values = matrix;
  sheet.freezePanes.freezeRows(1);
  sheet.showGridLines = false;
  sheet.getRange(`A1:${endCol}1`).format = { fill: BLUE, font: { name: 'Aptos', size: 10, bold: true, color: '#FFFFFF' }, wrapText: true };
  sheet.getRange(`A2:${endCol}${endRow}`).format.font = { name: 'Aptos', size: 9, color: INK };
  if (endRow > 1) {
    const table = sheet.tables.add(`A1:${endCol}${endRow}`, true, tableName);
    table.style = 'TableStyleMedium2';
  }
  sheet.getRange(`A1:${endCol}${endRow}`).format.autofitColumns();
  for (let c = 0; c < data.headers.length; c++) {
    const head = data.headers[c];
    const width = /message|source|title|interpret|url|comment|quote/i.test(head) ? 38 : (/name|event|constructor|team|country|circuit|status/i.test(head) ? 24 : 16);
    sheet.getRange(`${colName(c+1)}:${colName(c+1)}`).format.columnWidth = width;
  }
  return sheet;
}

function topBy(rows, keyFn, valueFn, n = 10) {
  const m = new Map();
  for (const r of rows) { const k = keyFn(r); m.set(k, (m.get(k) || 0) + valueFn(r)); }
  return [...m.entries()].sort((a,b)=>b[1]-a[1]).slice(0,n);
}

await fs.mkdir(OUT, { recursive: true });
const wb = Workbook.create();
const overview = wb.worksheets.add('Overview');
overview.showGridLines = false;
overview.tabColor = RED;

const [drivers, teams, results, gridDelta, progression, teamProgression, sessions, stints, pits, weather, overtakes, qualifying, sprints, rules, views, audience, audienceYoy, sourceRegister, race25, qualifying25, sprint25, drivers25, teams25, comparisonEvents, comparisonSummary, regulationPhases, backtestRanks, backtestMetrics, upcomingCandidates, qatarWeather, pitReview, laneExceptions, qatarFp1, pitWeatherContext, qatarWeatherHistory, qatarAvailability, qatarDecisions, sourceManifest, transformationLog, qatarFp2, forecastEdition, projectedFinal, qatarValidation, accuracyUpdate, abuDhabiCandidates, candidateBacktestEvents, candidateBacktestSummary, abuDhabiRaceDayForecast, abuDhabiValidation, abuDhabiAccuracy] = await Promise.all([
  readCsv('data/processed/driver_standings_snapshot_2026.csv'),
  readCsv('data/processed/constructor_standings_snapshot_2026.csv'),
  readCsv('data/processed/race_results_2026.csv'),
  readCsv('data/processed/grid_to_finish_delta_2026.csv'),
  readCsv('data/processed/driver_points_progression_2026.csv'),
  readCsv('data/processed/constructor_points_progression_2026.csv'),
  readCsv('data/processed/race_session_manifest_2026.csv'),
  readCsv('data/processed/race_stints_2026.csv'),
  readCsv('data/processed/race_pit_2026.csv'),
  readCsv('data/processed/race_weather_2026.csv'),
  readCsv('data/processed/race_overtakes_2026.csv'),
  readCsv('data/processed/qualifying_results_2026.csv'),
  readCsv('data/processed/sprint_results_2026.csv'),
  readCsv('data/research/regulation_change_log_2026.csv'),
  readCsv('data/research/driver_rule_views_2026.csv'),
  readCsv('data/research/audience_commercial_baseline.csv'),
  readCsv('data/powerbi_ready/audience_yoy_comparison.csv'),
  readCsv('source-register.csv'),
  readCsv('data/processed/race_results_2025.csv'),
  readCsv('data/processed/qualifying_results_2025.csv'),
  readCsv('data/processed/sprint_results_2025.csv'),
  readCsv('data/processed/driver_standings_snapshot_2025.csv'),
  readCsv('data/processed/constructor_standings_snapshot_2025.csv'),
  readCsv('data/processed/season_comparison_event_2025_2026.csv'),
  readCsv('data/processed/season_comparison_summary_2025_2026.csv'),
  readCsv('data/processed/regulation_phase_summary_2026.csv'),
  readCsv('data/processed/race_winner_backtest_2026.csv'),
  readCsv('data/processed/race_winner_backtest_metrics_2026.csv'),
  readCsv('data/processed/upcoming_race_form_candidates_2026.csv'),
  readCsv('data/research/race_weekend_weather_forecast_2026.csv'),
  readCsv('data/processed/pit_stop_review_candidates_2026.csv'),
  readCsv('data/processed/pit_lane_duration_exceptions_2026.csv'),
  readCsv('data/research/qatar_fp1_indicators_2026.csv'),
  readCsv('data/processed/pit_weather_context_2025_2026.csv'),
  readCsv('data/research/qatar_weather_forecast_snapshots_2026.csv'),
  readCsv('data/research/qatar_session_availability_2026.csv'),
  readCsv('data/research/qatar_event_steward_decisions_2026.csv'),
  readCsv('data/documentation/source_file_manifest.csv'),
  readCsv('data/documentation/transformation_log.csv'),
  readCsv('data/research/qatar_fp2_results_2026.csv'),
  readCsv('data/powerbi_ready/f1_2026_forecast_event_driver.csv'),
  readCsv('data/powerbi_ready/f1_2026_projected_final_standings.csv'),
  readCsv('data/validation/qatar_race_day_validation_2026-12-01.csv'),
  readCsv('data/validation/forecast_accuracy_update_2026-12-01.csv'),
  readCsv('data/validation/abu_dhabi_candidate_shortlist_2026-12-01.csv'),
  readCsv('data/validation/abu_dhabi_candidate_weight_backtest_events_2026-12-01.csv'),
  readCsv('data/validation/abu_dhabi_candidate_weight_backtest_summary_2026-12-01.csv'),
  readCsv('data/validation/abu_dhabi_race_day_forecast_2026-12-06.csv'),
  readCsv('data/validation/abu_dhabi_race_day_validation_2026-12-07.csv'),
  readCsv('data/validation/abu_dhabi_race_day_accuracy_2026-12-07.csv'),
]);

const rowObj = (data) => data.values.map(v => Object.fromEntries(data.headers.map((h,i)=>[h,v[i]])));
const dRows = rowObj(drivers), tRows = rowObj(teams), rRows = rowObj(results), gdRows = rowObj(gridDelta);
const sRows = rowObj(sessions), pitRows = rowObj(pits), stintRows = rowObj(stints), wRows = rowObj(weather), ovRows = rowObj(overtakes);
const wins = topBy(rRows.filter(r=>Number(r.position)===1), r=>r.driver_name, ()=>1, 10);
const passByEvent = topBy(ovRows, r=>r.event_name, ()=>1, 21);
const stopByEvent = [...new Set(pitRows.map(r=>r.event_name))].map(ev=>{
  const xs=pitRows.filter(r=>r.event_name===ev).map(r=>Number(r.stop_duration)).filter(Number.isFinite);
  return [ev, xs.length ? xs.reduce((a,b)=>a+b,0)/xs.length : null, xs.length];
}).sort((a,b)=>b[1]-a[1]);
const wetByEvent = [...new Set(wRows.map(r=>r.event_name))].map(ev=>{
  const xs=wRows.filter(r=>r.event_name===ev), rainy=xs.filter(r=>Number(r.rainfall)===1).length;
  const temps=xs.map(r=>Number(r.track_temperature)).filter(Number.isFinite);
  return [ev, temps.length ? temps.reduce((a,b)=>a+b,0)/temps.length : null, xs.length ? rainy/xs.length : null];
});

overview.getRange('A1:Q1').merge();
overview.getRange('A1').values = [['2026 FORMULA 1 | SEASON ANALYSIS']];
overview.getRange('A1:Q1').format = { fill: BLUE, font: { name: 'Aptos Display', size: 18, bold: true, color: '#FFFFFF' }, rowHeight: 36, verticalAlignment: 'center' };
overview.getRange('A2:Q2').merge();
overview.getRange('A2').values = [['Workbook refreshed 1 Dec 2026 | Base analysis through Las Vegas; Qatar scored in a separate validation edition']];
overview.getRange('A2:Q2').format = { fill: PALE, font: { name: 'Aptos', size: 10, color: INK }, rowHeight: 24, verticalAlignment: 'center' };
const leaders = dRows.slice().sort((a,b)=>Number(a.position)-Number(b.position));
const constructors = tRows.slice().sort((a,b)=>Number(a.position)-Number(b.position));
const driverGap = Number(leaders[0]?.points) - Number(leaders[1]?.points);
const constructorGap = Number(constructors[0]?.points) - Number(constructors[1]?.points);
const metricRows = [
  ['Measure','Snapshot','Interpretation'],
  ['Base result snapshot',21,'Processed historical tables stay frozen through Las Vegas; Qatar official outcome is recorded on the separate scorecard tab.'],
  ['Driver title status',`${leaders[0]?.driver_name} | ${leaders[0]?.points} points`,`${driverGap}-point lead; maximum remaining from two ordinary races is 50. Title mathematically decided at snapshot.`],
  ['Teams title status',`${constructors[0]?.constructor} | ${constructors[0]?.points} points`,`${constructorGap}-point lead; maximum remaining across two races is 100. Title mathematically decided at snapshot.`],
  ['Race-detail records',`${sRows.reduce((n,r)=>n+Number(r.laps_rows||0),0).toLocaleString()} laps`,`${stintRows.length.toLocaleString()} stints; ${pitRows.length.toLocaleString()} pit visits; ${wRows.length.toLocaleString()} weather samples; ${pitReview.values.length} slow-stop flags and ${laneExceptions.values.length} lane-time exceptions.`],
  ['Overtakes (API detected)',ovRows.length.toLocaleString(),'Descriptive only; API event definition and lapped-car passes matter.'],
  ['Audience & money', '2025 audience baseline; 2026 Q3 revenue context','No 2026 season-complete audience series in this snapshot; revenue is not a viewership proxy.'],
];
overview.getRange('A4:C10').values = metricRows;
overview.getRange('A4:C4').format = { fill: RED, font: { name: 'Aptos', size: 10, bold: true, color: '#FFFFFF' } };
overview.getRange('A5:C10').format = { font: { name: 'Aptos', size: 10, color: INK }, wrapText: true, verticalAlignment: 'center' };
overview.getRange('A5:A10').format.font = { name: 'Aptos', size: 10, bold: true, color: BLUE };
overview.getRange('A5:C10').format.rowHeight = 40;
overview.getRange('A:A').format.columnWidth = 25;
overview.getRange('B:B').format.columnWidth = 28;
overview.getRange('C:C').format.columnWidth = 70;

const constructorsChart = [['Constructor','Points'], ...constructors.map(r=>[r.constructor,Number(r.points)])];
const winsChart = [['Driver','Race wins'], ...wins];
const overtakeChart = [['Event','Detected overtakes'], ...passByEvent];
const pitChart = [['Event','Mean stationary seconds'], ...stopByEvent.map(r=>[r[0],r[1]])];
const weatherChart = [['Event','Mean track temperature C'], ...wetByEvent.map(r=>[r[0],r[1]])];
function chartSource(range, data) { overview.getRange(range).values = data; }
chartSource('A48:B59', constructorsChart);
chartSource(`D48:E${47+winsChart.length}`, winsChart);
chartSource('G48:H69', overtakeChart);
chartSource('J48:K69', pitChart);
chartSource('M48:N69', weatherChart);
for (const x of ['A48:B48','D48:E48','G48:H48','J48:K48','M48:N48']) overview.getRange(x).format = { fill: BLUE, font: { bold: true, color: '#FFFFFF', size: 9 } };
const c1=overview.charts.add('bar',{title:'Constructor points',categories:constructors.map(r=>String(r.constructor)),series:[{name:'Points',values:constructors.map(r=>Number(r.points))}],hasLegend:false,barOptions:{direction:'bar',grouping:'clustered'}}); c1.setPosition('A12','H27');
const c2=overview.charts.add('bar',{title:'Grand Prix wins by driver',categories:wins.map(r=>r[0]),series:[{name:'Wins',values:wins.map(r=>r[1])}],hasLegend:false,barOptions:{direction:'bar',grouping:'clustered'}}); c2.setPosition('J12','Q27');
const topOvertakes=passByEvent.slice(0,10);
const c3=overview.charts.add('bar',{title:'10 events with most API-detected overtakes',categories:topOvertakes.map(r=>r[0]),series:[{name:'Overtakes',values:topOvertakes.map(r=>r[1])}],hasLegend:false,barOptions:{direction:'bar',grouping:'clustered'}}); c3.setPosition('A29','Q45');
overview.getRange('A48:N69').format.font = { name:'Aptos', size:8, color:INK };
overview.getRange('A47:N47').merge(); overview.getRange('A47').values=[['Chart source data | exact categories and values used in the summary charts']];
overview.getRange('A47:N47').format={fill:PALE,font:{bold:true,color:BLUE,size:9}};
overview.getRange('A71:Q71').merge(); overview.getRange('A71').values=[['How to read this snapshot']];
overview.getRange('A71:Q71').format={fill:BLUE,font:{bold:true,color:'#FFFFFF',size:11}};
overview.getRange('A72:Q75').merge(); overview.getRange('A72').values=[['The 2026 title outcomes are settled by the points mathematics at this cutoff. The forward-looking analysis therefore focuses on Qatar and Abu Dhabi race-result scenarios and final margins. The charted overtake counts come from an unofficial API and are descriptive; they do not isolate Active Aero, energy-management changes, or DRS replacement effects. Pit-stop time does not establish a specific crew error. Weather is sampled, and a rainfall flag is not rainfall volume.']];
overview.getRange('A72:Q75').format={fill:PALE,font:{name:'Aptos',size:10,color:INK},wrapText:true,verticalAlignment:'center'};

const compRows=rowObj(comparisonSummary);
const comp25=compRows.find(r=>String(r.comparison_scope).trim()==='matched_circuits'&&Number(r.season)===2025);
const comp26=compRows.find(r=>String(r.comparison_scope).trim()==='matched_circuits'&&Number(r.season)===2026);
const compForecast=wb.worksheets.add('Comparison & Forecast');compForecast.showGridLines=false;compForecast.tabColor='#1E6A8D';
compForecast.getRange('A1:Q1').merge();compForecast.getRange('A1').values=[['MATCHED CIRCUITS AND WINNER FORECAST REVIEW']];
compForecast.getRange('A1:Q1').format={fill:BLUE,font:{name:'Aptos Display',size:16,bold:true,color:'#FFFFFF'},rowHeight:34};
compForecast.getRange('A2:Q2').merge();compForecast.getRange('A2').values=[['19 shared circuit labels | 2025 vs 2026 descriptions | chronological 20-race winner backtest']];
compForecast.getRange('A2:Q2').format={fill:PALE,font:{size:10,color:INK}};
const compTable=[['Matched-circuit measure','2025','2026'],
 ['API-detected overtakes per event',Number(comp25.overtakes_api_per_event_mean),Number(comp26.overtakes_api_per_event_mean)],
 ['Pit visits per event',Number(comp25.pit_visits_per_event_mean),Number(comp26.pit_visits_per_event_mean)],
 ['Mean sampled track temperature (C)',Number(comp25.mean_track_c_per_event_mean),Number(comp26.mean_track_c_per_event_mean)]];
compForecast.getRange('A4:C7').values=compTable;compForecast.getRange('A4:C4').format={fill:RED,font:{bold:true,color:'#FFFFFF'}};
compForecast.getRange('A4:C7').format.wrapText=true;compForecast.getRange('A:A').format.columnWidth=34;compForecast.getRange('B:C').format.columnWidth=16;
const backtestObj=rowObj(backtestMetrics);const modelTable=[['Forecast baseline','Exact winner hit rate'],...backtestObj.map(r=>[r.model,Number(r.exact_winner_hit_rate)])];
const candidateRows=rowObj(upcomingCandidates).filter(r=>r.event_name==='Qatar Grand Prix'&&Number(r.candidate_rank)<=5).map(r=>[Number(r.candidate_rank),r.driver_name,Number(r.recent_five_race_points)]);
compForecast.getRange('D4:E7').values=modelTable.slice(0,4);compForecast.getRange('D4:E4').format={fill:RED,font:{bold:true,color:'#FFFFFF'}};
compForecast.getRange('D:D').format.columnWidth=44;compForecast.getRange('E:E').format.columnWidth=18;
compForecast.getRange('G4:I9').values=[['Pre-qualifying Qatar form rank','Driver','Recent 5-race points'],...candidateRows];
compForecast.getRange('G4:I4').format={fill:RED,font:{bold:true,color:'#FFFFFF'},wrapText:true};
compForecast.getRange('G:G').format.columnWidth=30;compForecast.getRange('H:H').format.columnWidth=28;compForecast.getRange('I:I').format.columnWidth=23;
compForecast.getRange('G11:Q12').merge();compForecast.getRange('G11').values=[['Recent points are a form ranking, not win probabilities. Original 20-race exact hits: 60:40 blend 40%, pole 70%. Through Qatar: 38.1% and 66.7%; separate Qatar race-day winner pick: 0/1. See Qatar Scorecard and Accuracy Update. Season comparisons remain descriptive, not causal.']];
compForecast.getRange('G11:Q12').format={fill:PALE,font:{size:10,color:INK},wrapText:true,verticalAlignment:'center'};
compForecast.getRange('A15:B17').values=[['Year','Overtakes per event'],['2025',Number(comp25.overtakes_api_per_event_mean)],['2026',Number(comp26.overtakes_api_per_event_mean)]];
compForecast.getRange('D15:E17').values=[['Year','Pit visits per event'],['2025',Number(comp25.pit_visits_per_event_mean)],['2026',Number(comp26.pit_visits_per_event_mean)]];
compForecast.getRange('G15:H18').values=[['Baseline','Exact hits'],...backtestObj.map(r=>[r.model,Number(r.exact_winner_hit_rate)])];
for(const r of ['A15:B15','D15:E15','G15:H15'])compForecast.getRange(r).format={fill:BLUE,font:{bold:true,color:'#FFFFFF'}};
const cc1=compForecast.charts.add('bar',compForecast.getRange('A15:B17'));cc1.title.text='Matched circuits: overtakes per race';cc1.hasLegend=false;cc1.setPosition('A20','H34');
const cc2=compForecast.charts.add('bar',compForecast.getRange('D15:E17'));cc2.title.text='Matched circuits: pit visits per race';cc2.hasLegend=false;cc2.setPosition('J20','Q34');
const cc3=compForecast.charts.add('bar',compForecast.getRange('G15:H18'));cc3.title.text='Exact winner hits: model vs baselines';cc3.hasLegend=false;cc3.setPosition('A36','Q50');

const forecastSheet=wb.worksheets.add('Forecast Edition');forecastSheet.showGridLines=false;forecastSheet.tabColor=RED;
forecastSheet.getRange('A1:L1').merge();forecastSheet.getRange('A1').values=[['2026 FORECAST EDITION | FROZEN PRE-QUALIFYING SNAPSHOT']];
forecastSheet.getRange('A1:L1').format={fill:BLUE,font:{name:'Aptos Display',size:16,bold:true,color:'#FFFFFF'},rowHeight:34};
forecastSheet.getRange('A2:L2').merge();forecastSheet.getRange('A2').values=[[`Cutoff: ${rowObj(forecastEdition)[0]?.snapshot_utc || 'see source table'} UTC | Forecasts cover race winners and final points; championship titles were already mathematically decided.`]];
forecastSheet.getRange('A2:L2').format={fill:PALE,font:{size:10,color:INK},wrapText:true};
const fRows=rowObj(forecastEdition), finalRows=rowObj(projectedFinal);
const eventNames=['Qatar Grand Prix','Abu Dhabi Grand Prix'];
forecastSheet.getRange('A4:D6').values=[['Grand Prix','Primary pick','Model rank score','Forecast basis'],...eventNames.map(ev=>{const r=fRows.find(x=>x.event_name===ev&&Number(x.forecast_rank)===1);return [ev,r?.driver_name,Number(r?.model_score),ev.startsWith('Qatar')?'Recent form + 2025 venue + 2026 FP2':'Recent form + 2025 venue; 2026 sessions unavailable']})];
forecastSheet.getRange('A4:D4').format={fill:RED,font:{bold:true,color:'#FFFFFF'},wrapText:true};forecastSheet.getRange('A4:D6').format.wrapText=true;
forecastSheet.getRange('A:A').format.columnWidth=25;forecastSheet.getRange('B:B').format.columnWidth=26;forecastSheet.getRange('C:C').format.columnWidth=18;forecastSheet.getRange('D:D').format.columnWidth=58;
forecastSheet.getRange('A8:L8').merge();forecastSheet.getRange('A8').values=[['Full driver forecast: event rank, recent form, 2025 venue points, Qatar FP2 evidence, base and sensitivity point outputs.']];forecastSheet.getRange('A8:L8').format={fill:BLUE,font:{bold:true,color:'#FFFFFF'}};
const fdHeaders=['Event','Rank','Driver','Constructor','Recent 5 GP points','2025 venue points','Qatar FP2 pos','Base event points','Low sensitivity','High sensitivity'];
const fdData=fRows.map(r=>[r.event_name,Number(r.forecast_rank),r.driver_name,r.constructor,Number(r.recent_five_gp_points),Number(r.venue_2025_points),r.qatar_fp2_position===''?null:Number(r.qatar_fp2_position),Number(r.projected_event_points),Number(r.low_sensitivity_points),Number(r.high_sensitivity_points)]);
forecastSheet.getRange(`A9:J${9+fdData.length}`).values=[fdHeaders,...fdData];forecastSheet.getRange('A9:J9').format={fill:RED,font:{bold:true,color:'#FFFFFF'},wrapText:true};
forecastSheet.getRange(`A9:J${9+fdData.length}`).format.wrapText=true;forecastSheet.getRange('A:A').format.columnWidth=25;forecastSheet.getRange('B:B').format.columnWidth=9;forecastSheet.getRange('C:C').format.columnWidth=26;forecastSheet.getRange('D:D').format.columnWidth=24;forecastSheet.getRange('E:J').format.columnWidth=17;
const driverProjected=finalRows.filter(r=>r.entity_type==='Driver').sort((a,b)=>Number(a.current_position)-Number(b.current_position));
forecastSheet.getRange('L4:Q4').values=[['Driver final points projection','Current','Qatar','Abu Dhabi','Base final','Low / high']];forecastSheet.getRange('L4:Q4').format={fill:RED,font:{bold:true,color:'#FFFFFF'},wrapText:true};
forecastSheet.getRange(`L5:Q${4+driverProjected.length}`).values=driverProjected.map(r=>[r.entity,Number(r.current_points),Number(r.qatar_projected_points),Number(r.abu_dhabi_projected_points),Number(r.projected_final_points),`${Number(r.low_scenario_final_points).toFixed(1)} / ${Number(r.high_scenario_final_points).toFixed(1)}`]);
forecastSheet.getRange('L:L').format.columnWidth=25;forecastSheet.getRange('M:Q').format.columnWidth=17;forecastSheet.getRange(`L4:Q${4+driverProjected.length}`).format.wrapText=true;
forecastSheet.getRange('A56:Q58').merge();forecastSheet.getRange('A56').values=[['Method is a transparent heuristic, not a trained probability model. Scores are not win probabilities. Base points are a normalized allocation of the 101-point Grand Prix pool. Low/high values are sensitivity scenarios, not confidence intervals. Qatar FP2 was disrupted by two red flags; Abu Dhabi weekend conditions were unknown at cutoff. Preserve this frozen forecast; compare with official results in a separate post-season validation report.']];forecastSheet.getRange('A56:Q58').format={fill:PALE,font:{size:10,color:INK},wrapText:true,verticalAlignment:'center'};

const qatarScorecard=wb.worksheets.add('Qatar Scorecard');qatarScorecard.showGridLines=false;qatarScorecard.tabColor=RED;
qatarScorecard.getRange('A1:H1').merge();qatarScorecard.getRange('A1').values=[['QATAR GP | REAL-WORLD FORECAST VALIDATION']];qatarScorecard.getRange('A1:H1').format={fill:BLUE,font:{name:'Aptos Display',size:16,bold:true,color:'#FFFFFF'},rowHeight:34};
qatarScorecard.getRange('A2:H2').merge();qatarScorecard.getRange('A2').values=[['Race-day snapshot frozen 29 Nov before the start; actuals from FIA final classification, scored 1 Dec. Original 27 Nov forecast remains unchanged.']];qatarScorecard.getRange('A2:H2').format={fill:PALE,font:{size:10,color:INK},wrapText:true};
const scoreData=[['Qatar race-day metric','Observed score','Interpretation'],['Winner hit','0 / 1 (0%)','Russell forecast; Antonelli won.'],['Podium-driver coverage','2 / 3 (66.7%)','Russell and Antonelli covered.'],['Exact podium positions','0 / 3','No driver was forecast in the exact podium place.'],['Top-ten coverage','9 / 10 (90%)','One predicted top-ten driver did not finish in actual top ten.'],['Exact classified places','3 / 22 (13.6%)','Leclerc P7, Bearman P11, Albon P17.'],['Position MAE','1.68 places','19 numerically classified finishers; DNFs excluded.'],['Driver-points MAE','2.00 points','Mean absolute error across 22 entrants.']];
qatarScorecard.getRange('A4:C11').values=scoreData;qatarScorecard.getRange('A4:C4').format={fill:RED,font:{bold:true,color:'#FFFFFF'},wrapText:true};qatarScorecard.getRange('A4:C11').format.wrapText=true;qatarScorecard.getRange('A:A').format.columnWidth=28;qatarScorecard.getRange('B:B').format.columnWidth=19;qatarScorecard.getRange('C:C').format.columnWidth=58;
const accuracyTable=[['Method','Original 20 races','Through Qatar','Interpretation'],['Grid + recent points, 60:40','40.0%','38.1%','8/20 to 8/21 exact winners'],['Pole-sitter baseline','70.0%','66.7%','14/20 to 14/21 exact winners'],['Qatar race-day grid-only pick','—','0/1 winner','A separate single-event forecast']];
qatarScorecard.getRange('E4:H7').values=accuracyTable;qatarScorecard.getRange('E4:H4').format={fill:RED,font:{bold:true,color:'#FFFFFF'},wrapText:true};qatarScorecard.getRange('E4:H7').format.wrapText=true;qatarScorecard.getRange('E:E').format.columnWidth=34;qatarScorecard.getRange('F:G').format.columnWidth=18;qatarScorecard.getRange('H:H').format.columnWidth=43;
qatarScorecard.getRange('A14:H16').merge();qatarScorecard.getRange('A14').values=[['Interpretation: 40% and 70% are correct only for their original 20-race sample, not guaranteed rates. The one-race Qatar score should not be treated as a stable future accuracy estimate. Updated decision rule: use qualifying/grid as primary exact-winner baseline; recent form and 2025 venue points support the Abu Dhabi shortlist. See the Qatar Error Review and Abu Dhabi Shortlist tabs.']];qatarScorecard.getRange('A14:H16').format={fill:PALE,font:{size:10,color:INK},wrapText:true,verticalAlignment:'center'};

const modelGate=wb.worksheets.add('Abu Dhabi Model Gate');modelGate.showGridLines=false;modelGate.tabColor=RED;
modelGate.getRange('A1:H1').merge();modelGate.getRange('A1').values=[['ABU DHABI CANDIDATE MODEL GATE | RETROSPECTIVE DIAGNOSTIC']];modelGate.getRange('A1:H1').format={fill:BLUE,font:{name:'Aptos Display',size:15,bold:true,color:'#FFFFFF'},rowHeight:32};
modelGate.getRange('A2:H3').merge();modelGate.getRange('A2').values=[['The 65/35 shortlist weights were specified after the 2026 outcomes in this period were visible. This replay is diagnostic, not independent validation or an expected future accuracy estimate. The shortlist is reference-only; use the penalty-adjusted grid as the primary Abu Dhabi winner baseline.']];modelGate.getRange('A2:H3').format={fill:PALE,font:{size:10,color:INK},wrapText:true,verticalAlignment:'center'};
const mgHeaders=candidateBacktestSummary.headers;const mgData=[mgHeaders,...candidateBacktestSummary.values];modelGate.getRange(`A5:${colName(mgHeaders.length)}${4+mgData.length}`).values=mgData;modelGate.getRange(`A5:${colName(mgHeaders.length)}5`).format={fill:RED,font:{bold:true,color:'#FFFFFF'},wrapText:true};modelGate.getRange(`A5:${colName(mgHeaders.length)}${4+mgData.length}`).format.wrapText=true;
modelGate.getRange('A:A').format.columnWidth=24;modelGate.getRange('B:B').format.columnWidth=19;modelGate.getRange('C:K').format.columnWidth=16;modelGate.getRange('L:M').format.columnWidth=52;
const evHeaders=candidateBacktestEvents.headers;const evStart=10;modelGate.getRange(`A${evStart}:${colName(evHeaders.length)}${evStart+candidateBacktestEvents.values.length}`).values=[evHeaders,...candidateBacktestEvents.values];modelGate.getRange(`A${evStart}:${colName(evHeaders.length)}${evStart}`).format={fill:BLUE,font:{bold:true,color:'#FFFFFF'},wrapText:true};modelGate.getRange(`A${evStart}:${colName(evHeaders.length)}${evStart+candidateBacktestEvents.values.length}`).format.wrapText=true;

const tables = [
  ['Race Results',results,'RaceResults'],['Qualifying',qualifying,'QualifyingResults'],['Sprint Results',sprints,'SprintResults'],
  ['Driver Standings',drivers,'DriverStandings'],['Constructor Standings',teams,'ConstructorStandings'],['Grid Finish',gridDelta,'GridFinish'],
  ['Driver Progression',progression,'DriverProgression'],['Team Progression',teamProgression,'TeamProgression'],['Race Sessions',sessions,'RaceSessions'],
  ['Tyre Stints',stints,'TyreStints'],['Pit Stops',pits,'PitStops'],['Weather',weather,'RaceWeather'],
  ['Rule Changes',rules,'RuleChanges'],['Driver Views',views,'DriverViews'],
  ['Audience & Finance',audience,'AudienceFinance'],['Audience YoY',audienceYoy,'AudienceYoY'],['Sources',sourceRegister,'Sources']
  ,['Race Results 2025',race25,'RaceResults2025'],['Qualifying 2025',qualifying25,'Qualifying2025'],['Sprint Results 2025',sprint25,'SprintResults2025'],
  ['Driver Standings 2025',drivers25,'DriverStandings2025'],['Team Standings 2025',teams25,'TeamStandings2025'],
  ['Season Comparison',comparisonSummary,'SeasonComparison'],['Event Comparison',comparisonEvents,'EventComparison'],
  ['Regulation Phases',regulationPhases,'RegulationPhases'],['Forecast Performance',backtestMetrics,'ForecastPerformance'],
  ['Backtest Ranks',backtestRanks,'BacktestRanks'],['Upcoming Candidates',upcomingCandidates,'UpcomingCandidates'],['Qatar Forecast',qatarWeather,'QatarForecast']
  ,['Pit Review Candidates',pitReview,'PitReviewCandidates']
  ,['Lane Duration Exceptions',laneExceptions,'LaneDurationExceptions']
  ,['Qatar FP1 Update',qatarFp1,'QatarFP1Indicators']
  ,['Pit Weather Context',pitWeatherContext,'PitWeatherContext']
  ,['Qatar Forecast History',qatarWeatherHistory,'QatarForecastHistory']
  ,['Qatar Session Status',qatarAvailability,'QatarSessionStatus']
  ,['Qatar FIA Decisions',qatarDecisions,'QatarFIADecisions']
  ,['Source Data Manifest',sourceManifest,'SourceDataManifest']
  ,['Transformation Log',transformationLog,'TransformationLog']
  ,['Qatar FP2 Results',qatarFp2,'QatarFP2Results']
  ,['Forecast Event Drivers',forecastEdition,'ForecastEventDrivers']
  ,['Projected Final Standings',projectedFinal,'ProjectedFinalStandings']
  ,['Qatar Post-Race Validation',qatarValidation,'QatarPostRaceValidation']
  ,['Accuracy Update',accuracyUpdate,'ForecastAccuracyUpdate']
  ,['Abu Dhabi Shortlist',abuDhabiCandidates,'AbuDhabiCandidateShortlist']
  ,['Abu Dhabi Backtest Events',candidateBacktestEvents,'AbuDhabiBacktestEvents']
  ,['Abu Dhabi Backtest Summary',candidateBacktestSummary,'AbuDhabiBacktestSummary']
  ,['Abu Dhabi Race-Day Forecast',abuDhabiRaceDayForecast,'AbuDhabiRaceDayForecast']
  ,['Abu Dhabi Validation',abuDhabiValidation,'AbuDhabiValidation']
  ,['Abu Dhabi Accuracy',abuDhabiAccuracy,'AbuDhabiAccuracy']
];
for (const [name, data, tableName] of tables) addTable(wb,name,data,tableName);
const manifestSheet = wb.worksheets.getItem('Source Data Manifest');
const manifestWidths = [22,70,21,14,28,48,18,68,48];
manifestWidths.forEach((width,i)=>{manifestSheet.getRange(`${colName(i+1)}:${colName(i+1)}`).format.columnWidth=width;});
manifestSheet.getRange(`A1:I${sourceManifest.values.length+1}`).format.wrapText=true;
manifestSheet.getRange(`A1:I${sourceManifest.values.length+1}`).format.autofitRows();
manifestSheet.getRange(`A2:A${sourceManifest.values.length+1}`).format.numberFormat='yyyy-mm-dd hh:mm:ss';
const transformSheet = wb.worksheets.getItem('Transformation Log');
const transformWidths = [12,20,50,48,78,66,72,56,56,40];
transformWidths.forEach((width,i)=>{transformSheet.getRange(`${colName(i+1)}:${colName(i+1)}`).format.columnWidth=width;});
transformSheet.getRange(`A1:J${transformationLog.values.length+1}`).format.wrapText=true;
transformSheet.getRange(`A1:J${transformationLog.values.length+1}`).format.autofitRows();
const qatarDecisionSheet = wb.worksheets.getItem('Qatar FIA Decisions');
const qatarDecisionWidths = [14,32,24,32,19,50,38,44,42,48,58,24];
qatarDecisionWidths.forEach((width,i)=>{qatarDecisionSheet.getRange(`${colName(i+1)}:${colName(i+1)}`).format.columnWidth=width;});
qatarDecisionSheet.getRange('A1:L4').format.wrapText=true;
qatarDecisionSheet.getRange('A1:L4').format.autofitRows();
qatarDecisionSheet.getRange('L2:L4').format.numberFormat='yyyy-mm-dd hh:mm:ss';

const noteData = {headers:['Topic','Method / definition','Important limit'],values:[
  ['Snapshot','Data cutoff is 2026-11-27; race and championship snapshot is after Las Vegas.','Qatar and Abu Dhabi are not in observed results.'],
  ['Season change','2026 uses a new power-unit/chassis package and Active Aero / Overtake Mode; FIA amendments changed energy limits during the year.','Multiple changes overlap, so this project reports associations and driver statements, not isolated causal effects.'],
  ['Pit visits','Stationary `stop_duration` is analyzed separately from `lane_duration`.','No field records a missing wheel bolt. Specific failure attribution requires video or a primary incident report.'],
  ['Tyres / weather','Observed compounds and stint lengths are summarized with time-stamped weather samples.','No direct degradation measurement; weather samples do not necessarily line up with pit decisions.'],
  ['Pit-weather joins','1,684 2025/26 pit visits are paired to same-session nearest weather samples and lap-boundary tyre context.','Nearest weather offset and join basis are retained. Ambiguous or unmatched stints stay blank; the joins do not establish causation.'],
  ['Forecast snapshots','Qatar session forecasts are stored with retrieval timestamps, weather units, and direction.','F1Weather is third-party forecast data; never present it as observed air, track, or tyre temperature.'],
  ['Race forecast','Championship champion prediction is replaced with a frozen pre-qualifying Qatar/Abu Dhabi forecast and final-points scenarios.','The forecast is a transparent heuristic; do not interpret scores as probabilities. Preserve the frozen snapshot for later validation.'],
  ['Backtest result','Grid + prior-five-race points had 40% exact-winner and 90% top-three coverage across 20 races.','Pole-sitter baseline had 70% exact hits; the model is not proven and is not the best exact-winner baseline.'],
  ['Remaining races','Verstappen, Antonelli and Norris lead the pre-qualifying recent-form ranking.','Recent points share is not win probability; qualifying, circuit, weather and race strategy are not included.'],
  ['Qatar FP1 addendum','Selected official session indicators are in the Qatar FP1 Update sheet. Mercedes finished one-two; Antonelli led Russell by 0.507 seconds, with the reported fastest lap on Medium tyres.','Practice is not a race forecast. No verified timestamped FP1 weather data; OpenF1 request returned HTTP 401. Frozen pre-race data and backtest are unchanged.'],
  ['Qatar FIA decisions','Documents 17–19 summarize FP1 lap-time deletions, Hadjar’s pit-exit procedural error, and Perez’s late media commitment.','Each ruling is incident-specific. Doc 17 includes PIT/NEXT LAP markers; Doc 19 concerns media attendance, not race performance.'],
  ['Detail file boundary','Full laps, race-control, position, interval, overtake and final session-result rows are retained in CSV and SQLite.','The workbook uses summary views for those high-volume tables; interval data is SQL-first.'],
  ['Audience / finance','2025 audience and survey data are context; 2026 company revenue is shown with event-count context.','No causal claim that technical changes caused audience or revenue movement.']
]};
addTable(wb,'Methods & Limits',noteData,'MethodsLimits');

wb.recalculate();
const preview = await wb.render({sheetName:'Overview',range:'A1:Q10',scale:1,format:'png'});
await fs.writeFile(path.join(OUT,'workbook_overview_preview.png'),new Uint8Array(await preview.arrayBuffer()));
const pitWeatherPreview = await wb.render({sheetName:'Pit Weather Context',range:'A1:J10',scale:1,format:'png'});
await fs.writeFile(path.join(OUT,'workbook_pit_weather_context_preview.png'),new Uint8Array(await pitWeatherPreview.arrayBuffer()));
const qatarDecisionPreview = await wb.render({sheetName:'Qatar FIA Decisions',range:'A1:L4',scale:1,format:'png'});
await fs.writeFile(path.join(OUT,'workbook_qatar_fia_decisions_preview.png'),new Uint8Array(await qatarDecisionPreview.arrayBuffer()));
const manifestPreview = await wb.render({sheetName:'Source Data Manifest',range:'A1:I6',scale:1,format:'png'});
await fs.writeFile(path.join(OUT,'workbook_source_manifest_preview.png'),new Uint8Array(await manifestPreview.arrayBuffer()));
const transformationPreview = await wb.render({sheetName:'Transformation Log',range:'A1:J8',scale:1,format:'png'});
await fs.writeFile(path.join(OUT,'workbook_transformation_log_preview.png'),new Uint8Array(await transformationPreview.arrayBuffer()));
const forecastPreview = await wb.render({sheetName:'Forecast Edition',range:'A1:Q16',scale:1,format:'png'});
await fs.writeFile(path.join(OUT,'workbook_forecast_edition_preview.png'),new Uint8Array(await forecastPreview.arrayBuffer()));
const qatarScorePreview = await wb.render({sheetName:'Qatar Scorecard',range:'A1:H16',scale:1,format:'png'});
await fs.writeFile(path.join(OUT,'workbook_qatar_scorecard_preview.png'),new Uint8Array(await qatarScorePreview.arrayBuffer()));
const xlsx = await SpreadsheetFile.exportXlsx(wb);
await xlsx.save(path.join(OUT,'F1_2026_Season_Analysis.xlsx'));
console.log(JSON.stringify({file:path.join(OUT,'F1_2026_Season_Analysis.xlsx'),sheets:tables.length+4,rows:{stints:stints.values.length,pitStops:pits.values.length,pitReview:pitReview.values.length,laneExceptions:laneExceptions.values.length,weather:weather.values.length,comparisonEvents:comparisonEvents.values.length,backtestRanks:backtestRanks.values.length,qatarValidation:qatarValidation.values.length,sourceManifest:sourceManifest.values.length,transformationSteps:transformationLog.values.length},charts:6}));
