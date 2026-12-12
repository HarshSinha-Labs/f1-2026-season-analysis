import fs from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { Presentation } from '@oai/artifact-tool';

const ROOT=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const OUT=path.join(ROOT,'outputs','f1_2026_portfolio');
const NAVY='#15324B', RED='#E10600', INK='#182634', MUTED='#536779', WHITE='#FFFFFF', PALE='#F3F6F8', BLUE='#23749A', TEAL='#14806F', GOLD='#D9A321';
function parseCsv(s){const rows=[];let row=[],field='',q=false;for(let i=0;i<s.length;i++){const c=s[i];if(q){if(c==='"'&&s[i+1]==='"'){field+='"';i++;}else if(c==='"')q=false;else field+=c;}else if(c==='"')q=true;else if(c===','){row.push(field);field='';}else if(c==='\n'){row.push(field.replace(/\r$/,''));rows.push(row);row=[];field='';}else field+=c;}if(field||row.length){row.push(field);rows.push(row);}const h=rows.shift().map((v,i)=>i===0?v.replace(/^\uFEFF/,''):v);return rows.filter(r=>r.length>1||r[0]).map(r=>Object.fromEntries(h.map((k,i)=>[k,r[i]??''])));}
const read=async p=>parseCsv(await fs.readFile(path.join(ROOT,p),'utf8'));
const n=x=>Number(x)||0;
const fmt=x=>n(x).toFixed(1);
const [forecast, finals, teams, race25, race26, compSummary, metrics, audience, rules, views, abuValidation, abuMetrics]=await Promise.all([
 read('data/powerbi_ready/f1_2026_forecast_event_driver.csv'),read('data/powerbi_ready/f1_2026_projected_final_standings.csv'),read('data/processed/constructor_standings_snapshot_2026.csv'),read('data/processed/race_results_2025.csv'),read('data/processed/race_results_2026.csv'),read('data/processed/season_comparison_summary_2025_2026.csv'),read('data/processed/race_winner_backtest_metrics_2026.csv'),read('data/powerbi_ready/audience_yoy_comparison.csv'),read('data/research/regulation_change_log_2026.csv'),read('data/research/driver_rule_views_2026.csv'),read('data/validation/abu_dhabi_race_day_validation_2026-12-07.csv'),read('data/validation/abu_dhabi_race_day_accuracy_2026-12-07.csv')]);
const stamp=forecast[0].snapshot_utc;
const p=Presentation.create({slideSize:{width:1280,height:720}});
function addText(slide,text,x,y,w,h,size=22,color=INK,bold=false,align='left'){
 const sh=slide.shapes.add({geometry:'textbox',position:{left:x,top:y,width:w,height:h},fill:'none',line:{style:'solid',fill:'none',width:0}});
 sh.text=text;sh.text.style={fontSize:`${size}pt`,typeface:'Aptos',color,bold,alignment:align,verticalAlignment:'middle',wrap:true};return sh;
}
function addSlide(title,section='2026 Formula 1 Season Analysis',evidence=stamp+' UTC'){
 const s=p.slides.add();s.background.fill=PALE;
 addText(s,section.toUpperCase(),58,24,800,22,12,RED,true);
 addText(s,title,58,55,1160,54,31,NAVY,true);
 addText(s,evidence.startsWith('Evidence cutoff')?evidence:'Evidence cutoff '+evidence,58,680,950,20,11,MUTED,false);
 return s;
}
function note(s,text,urls=[]){s.speakerNotes.text=[text,'Sources: '+urls.join(' | ')];}
function button(s,label,uri,x,y,w=330){const sh=s.shapes.add({geometry:'roundRect',name:label,hyperlink:{uri,isExternal:true},position:{left:x,top:y,width:w,height:48},fill:RED,line:{style:'solid',fill:RED,width:1},borderRadius:8});sh.text=label;sh.text.style={fontSize:'15pt',typeface:'Aptos',bold:true,color:WHITE,alignment:'center',verticalAlignment:'middle',wrap:true};return sh;}
function chart(s,type,categories,series,pos,opts={}){
 return s.charts.add(type,{position:pos,categories,series,hasLegend:series.length>1,legend:series.length>1?{position:'bottom',overlay:false,textStyle:{fill:MUTED,fontSize:14}}:undefined,
   chartFill:PALE,plotAreaFill:PALE,
   barOptions:type==='bar'?{direction:'bar',grouping:series.length>1?'clustered':'clustered',gapWidth:65}:undefined,
   xAxis:{textStyle:{fill:MUTED,fontSize:13},majorGridlines:{style:'solid',fill:'#D9E2E8',width:1}},
   yAxis:{textStyle:{fill:MUTED,fontSize:14},majorGridlines:{style:'solid',fill:'#D9E2E8',width:1}},
   dataLabels:{showValue:true,position:'outEnd',textStyle:{fill:INK,fontSize:13,bold:true}},...opts});
}
// 1. Cover
{
 const s=p.slides.add();s.background.fill=NAVY;
 addText(s,'FORMULA 1 · 2026',70,86,500,30,16,'#B7D5E5',true);
 addText(s,'Race performance,\nstrategy and forecasting',70,158,900,180,42,WHITE,true);
 addText(s,'A data-led portfolio analysis and frozen pre-qualifying forecast edition',72,370,850,70,22,'#E4EDF2');
 addText(s,`Qatar + Abu Dhabi predictions · Cutoff ${stamp} UTC`,72,532,1000,30,15,'#D3E2E9');
 addText(s,'Forecasts are analyst scenarios, not probabilities. Season-end validation will follow official classifications.',72,605,1050,45,13,'#D3E2E9');
 note(s,'Introduce the scope: 21 completed rounds, the two remaining race forecasts, and the separate post-season validation plan.',['https://www.formula1.com/en/racing/2026']);
}
// 2. Question and scope
{
 const s=addSlide('Research question and analytical scope');
 addText(s,'How are the 2026 technical and sporting changes shaping race performance and strategy, and what can the available evidence support about race outcomes and the sport’s commercial context?',64,140,1100,115,27,NAVY,true);
 const blocks=[['Race results','21 completed rounds · qualifying · Sprint · standings'],['Race operations','Tyre stints · pit timing · weather · race control · position changes'],['Rules and people','2026 regulation updates · attributed driver views · event decisions'],['Audience context','Published fan, attendance, viewing and financial indicators']];
 blocks.forEach((b,i)=>{const y=315+i*72;addText(s,b[0],78,y,270,30,20,RED,true);addText(s,b[1],365,y,820,34,19,INK);});
 addText(s,'Forecast target: Qatar and Abu Dhabi race winners and final driver / constructor points. Both championships were already mathematically decided after Las Vegas.',78,610,1090,48,17,MUTED,true);
 note(s,'The project separates observed facts, sourced statements, analyst interpretation and forecast scenarios.',['https://www.formula1.com/en/results/2026/drivers','https://www.formula1.com/en/results/2026/team']);
}
// 3. Data foundation
{
 const s=addSlide('Evidence foundation and workflow');
 const stats=[['462','2026 GP results'],['457','qualifying entries'],['132','Sprint entries'],['1,324','2026 tyre stints'],['863','pit visits'],['3,531','weather samples']];
 stats.forEach((x,i)=>{const col=i%3,row=Math.floor(i/3);const xx=80+col*380, yy=155+row*150;addText(s,x[0],xx,yy,310,54,35,RED,true);addText(s,x[1],xx,yy+55,310,32,18,NAVY,true);});
 addText(s,'Workflow: original payloads → cleaned and sorted tables → quality checks → analysis → Excel / SQL / dashboard / report. Source hashes and transformation steps are recorded.',80,500,1100,86,21,INK);
 addText(s,'OpenF1 session detail is unofficial; official Formula 1 / FIA records remain the reference for classifications and decisions.',80,610,1090,44,15,MUTED);
 note(s,'Jolpica-compatible results and OpenF1 session data were reconciled and documented in the source register, manifest and transformation log.',['https://openf1.org/','https://www.formula1.com/en/results/2026/races']);
}
// 4. Championship status
{
 const s=addSlide('The championships are settled; race forecasts remain useful');
 const d=finals.filter(x=>x.entity_type==='Driver').sort((a,b)=>n(a.current_position)-n(b.current_position));
 const t=finals.filter(x=>x.entity_type==='Constructor').sort((a,b)=>n(a.current_position)-n(b.current_position));
 addText(s,'Drivers',88,142,400,35,22,RED,true);addText(s,`${d[0].entity}  ${n(d[0].current_points)} pts`,88,196,470,44,25,NAVY,true);addText(s,`${d[1].entity}  ${n(d[1].current_points)} pts`,88,248,470,38,20,INK);addText(s,'Lead: 98 · maximum left: 50',88,303,470,34,17,MUTED);
 addText(s,'Constructors',680,142,440,35,22,RED,true);addText(s,`${t[0].entity}  ${n(t[0].current_points)} pts`,680,196,480,44,25,NAVY,true);addText(s,`${t[1].entity}  ${n(t[1].current_points)} pts`,680,248,480,38,20,INK);addText(s,'Lead: 149 · maximum left: 100',680,303,480,34,17,MUTED);
 addText(s,'Forecast analysis focuses on the final two race winners, event points, finishing order and reasons the model may miss.',90,442,1050,78,23,INK,true);
 addText(s,'Both weekends are non-Sprint events. The last two races can add up to 50 points per driver and 100 per constructor.',90,552,1050,48,18,MUTED);
 note(s,'Current standings through Las Vegas establish that both championship outcomes exceed the remaining maximum points.',['https://www.formula1.com/en/results/2026/drivers','https://www.formula1.com/en/results/2026/team','https://www.formula1.com/en/racing/2026']);
}
// 5. Matched circuits comparison
{
 const s=addSlide('2025 and 2026 at 19 shared circuit labels');
 const row=(scope,year)=>compSummary.find(x=>x.comparison_scope===scope&&n(x.season)===year);
 const a=row('matched_circuits',2025),b=row('matched_circuits',2026);
 chart(s,'bar',['API-detected overtakes / event','Pit visits / event','Mean sampled track temp °C'],[
  {name:'2025',values:[n(a.overtakes_api_per_event_mean),n(a.pit_visits_per_event_mean),n(a.mean_track_c_per_event_mean)],fill:GOLD},
  {name:'2026',values:[n(b.overtakes_api_per_event_mean),n(b.pit_visits_per_event_mean),n(b.mean_track_c_per_event_mean)],fill:RED}],{left:110,top:140,width:1030,height:400},{hasLegend:true,xAxis:{title:'Event-level mean',textStyle:{fill:MUTED,fontSize:14}}});
 addText(s,'The differences are descriptive. Calendar mix, weather, race interruptions, car and tyre changes, and API measurement context are not controlled.',110,575,1050,54,17,MUTED);
 note(s,'Comparison uses 19 shared circuit labels and event-level OpenF1 aggregates. Do not interpret as causal effects of 2026 regulations.',['https://openf1.org/','https://www.formula1.com/en/racing/2026']);
}
// 6. Strategy and weather evidence
{
 const s=addSlide('Tyres, pit execution and weather');
 chart(s,'bar',['Mean stint length (laps)','Pit visits','Stops ≥ 5 seconds'],[
  {name:'2026 snapshot',values:[18.5,863,125],fill:BLUE}],{left:110,top:150,width:520,height:345},{hasLegend:false,xAxis:{title:'Observed project aggregates'}});
 addText(s,'Qatar constraints',700,150,420,32,22,RED,true);
 addText(s,'C1 / C2 / C3 tyres\n27-lap maximum per set\n57 laps · minimum two stops',700,205,440,130,21,NAVY,true);
 addText(s,'Pit timing is a review signal, not proof of crew error or a missing bolt. Weather and tyre context must be time-aligned to the stop.',700,390,440,120,18,INK);
 addText(s,'FP1 timestamped weather series was not verified. Forecasts are kept separate from observed session samples.',110,570,1050,40,16,MUTED);
 addText(s,'Saved Qatar race forecast (17:38 UTC): 23.9°C, 0% rain, ESE wind 3.1 km/h (gust 9 km/h); forecast only, not an observation.',110,615,1050,34,13,MUTED);
 note(s,'Tyre, pit and weather aggregates describe observed records. Qatar’s tyre limits come from the official Pirelli event preview; stop causes require direct incident evidence.',['https://www.pirelli.com/tyres/en-ww/motorsport/f1','https://openf1.org/','https://f1weather.com/']);
}
// 7. Regulation, drivers, audience
{
 const s=addSlide('Rules, driver views and the audience question');
 addText(s,'2026 technical package',78,144,450,34,23,RED,true);
 addText(s,'New power-unit / chassis package\nActive Aero and Overtake Mode\nFIA refinements during the year',78,203,475,144,20,NAVY,true);
 addText(s,'What evidence says',658,144,460,34,23,RED,true);
 addText(s,'Driver comments are mixed and circuit-specific. Regulation changes overlap, so simple before / after comparisons do not isolate a rule effect.',658,203,470,132,18,INK);
 addText(s,'Commercial context',78,425,450,34,23,RED,true);
 addText(s,'F1 reports +6% attendance at the same first 11 races and midseason digital growth of +19% in social followers, +12% impressions and +54% video views.',78,478,1030,92,19,INK);
 addText(s,'These are partial-period company reports with different audience definitions. No full-season 2026 total was available; revenue is not a direct measure of fan interest.',78,590,1030,38,16,MUTED);
 note(s,'Rule log distinguishes implemented 2026 changes from later proposals. Driver views are attributed but not a representative survey; audience metrics are midseason measures and do not show rule-change causation.',['https://www.fia.com/regulation/category/110','https://www.formula1.com/en/latest/article/in-numbers-from-record-crowds-to-environmental-initiatives-the-incredible-stats-behind-the-2026-f1-season-so-far.fqLZeO0jmXKY8oEu6aT34.fqLZeO0jmXKY8oEu6aT34','https://www.libertymedia.com/investors/financial-information/sec-filings/content/0001560385-26-000028/0001560385-26-000028.pdf']);
}
// 8. Qatar race prediction
{
 const s=addSlide('Qatar Grand Prix forecast');
 const rows=forecast.filter(x=>x.event_name==='Qatar Grand Prix').sort((a,b)=>n(a.forecast_rank)-n(b.forecast_rank)).slice(0,8);
 const cat=rows.map(x=>`${x.forecast_rank}. ${x.driver_name}`), vals=rows.map(x=>n(x.model_score));
 chart(s,'bar',cat,[{name:'Heuristic score (not probability)',values:vals,fill:RED}],{left:100,top:135,width:690,height:430},{hasLegend:false,xAxis:{title:'Rank score · unitless'}});
 addText(s,'Primary pick',855,157,300,30,17,MUTED,true);addText(s,rows[0].driver_name,855,201,350,54,29,NAVY,true);addText(s,`${fmt(rows[0].projected_event_points)} base points`,855,265,350,38,19,INK);
 const ant=rows.find(x=>x.driver_code==='ANT');
 addText(s,'Competing signal',855,343,350,30,17,MUTED,true);addText(s,`Antonelli P1 in FP2\n${ant?.projected_event_points ?? ''} base points in model`,855,388,350,76,18,INK);
 addText(s,'FP2 was disrupted by two red flags and extended. Qualifying and race strategy may change this ranking.',100,590,1070,48,16,MUTED);
 note(s,'Qatar heuristic weights are 50% recent-five-GP mean points, 25% 2025 Qatar result and 25% normalized FP2 rank. FP2 was interrupted twice and is not race pace.',['https://www.formula1.com/en/results/2026/races/1301/qatar/practice/2','https://www.formula1.com/en/latest/article/fp2-antonelli-tops-extended-second-practice-from-russell-and-norris-in-qatar.6jAa2kcIAVqOPHW30oipfm']);
}
// 9. Abu Dhabi prediction
{
 const s=addSlide('Abu Dhabi Grand Prix forecast');
 const rows=forecast.filter(x=>x.event_name==='Abu Dhabi Grand Prix').sort((a,b)=>n(a.forecast_rank)-n(b.forecast_rank)).slice(0,8);
 chart(s,'bar',rows.map(x=>`${x.forecast_rank}. ${x.driver_name}`),[{name:'Heuristic score (not probability)',values:rows.map(x=>n(x.model_score)),fill:BLUE}],{left:100,top:135,width:690,height:430},{hasLegend:false,xAxis:{title:'Rank score · unitless'}});
 addText(s,'Primary pick',855,157,300,30,17,MUTED,true);addText(s,rows[0].driver_name,855,201,350,54,29,NAVY,true);addText(s,`${fmt(rows[0].projected_event_points)} base points`,855,265,350,38,19,INK);
 addText(s,'Inputs',855,343,300,30,17,MUTED,true);addText(s,'Recent form + 2025 venue result',855,388,350,50,18,INK);
 addText(s,'No 2026 Abu Dhabi practice, qualifying, weather or grid evidence existed at the cutoff. Refresh only in a later forecast version.',100,590,1070,48,16,MUTED);
 note(s,'Abu Dhabi heuristic weights are 65% recent-five-GP mean points and 35% 2025 Abu Dhabi points. No weekend-specific 2026 evidence is available in this frozen edition.',['https://www.formula1.com/en/racing/2026/united-arab-emirates']);
}
// 10. Final season points projection
{
 const s=addSlide('Projected final Drivers’ Championship points');
 const rows=finals.filter(x=>x.entity_type==='Driver').sort((a,b)=>n(a.projected_position)-n(b.projected_position)).slice(0,10);
 chart(s,'bar',rows.map(x=>`${x.projected_position}. ${x.entity}`),[
  {name:'Current points',values:rows.map(x=>n(x.current_points)),fill:'#8FA1AE'},
  {name:'Projected final points',values:rows.map(x=>n(x.projected_final_points)),fill:RED}],{left:100,top:125,width:1070,height:450},{hasLegend:true,xAxis:{title:'Points'}});
 addText(s,'Base: Antonelli 424.3 · Verstappen 342.6 · Norris 290.6. Low/high sensitivity fields are available in the full data table.',100,590,1070,44,16,MUTED);
 note(s,'Final-points projections add the two forecast event allocations to current Las Vegas points. Sensitivity fields are not statistical intervals.',['https://www.formula1.com/en/results/2026/drivers']);
}
// 11. Model checks and limits
{
 const s=addSlide('Backtest, limits and what success means');
 const m=metrics.find(x=>x.model==='Grid + prior five-race points, 60:40'), pole=metrics.find(x=>x.model==='Pole-sitter baseline');
 chart(s,'bar',['Grid + prior-five points','Pole sitter','Prior points leader'],[
  {name:'Exact winner rate (%)',values:[100*n(m.exact_winner_hit_rate),100*n(pole.exact_winner_hit_rate),100*n(metrics.find(x=>x.model==='Prior championship points leader').exact_winner_hit_rate)],fill:TEAL}],{left:100,top:135,width:680,height:390},{hasLegend:false,xAxis:{title:'20-race chronological backtest'}});
 addText(s,'40%',850,160,220,68,38,RED,true);addText(s,'historical blended exact hits',850,225,310,50,18,NAVY,true);
 addText(s,'70%',850,322,220,62,34,BLUE,true);addText(s,'pole-sitter baseline',850,384,310,42,18,NAVY,true);
 addText(s,'The pre-qualifying forecast rule has not yet been backtested. The 20-race result is descriptive, not a future accuracy guarantee.',100,576,1080,55,16,MUTED);
 note(s,'The 60:40 model was evaluated with actual grid; this differs from the current pre-qualifying formula and must not be represented as its validation.',['forecast_methodology.md','forecast_edition_methodology.md']);
}
// 12. Interview handoff and validation
{
 const s=addSlide('Portfolio handoff and season-end validation');
 const lines=[['Original data','Raw payloads, source register, file checksums'],['Analyst workflow','Transformation log, data dictionary, validation report'],['Analysis tools','Excel workbook, SQL query set and SQLite database'],['Presentation','Offline interactive dashboard and this editable deck'],['Forecast audit','Freeze this edition; append official outcomes and calculate scorecard']];
 lines.forEach((x,i)=>{const y=135+i*82;addText(s,x[0],82,y,280,32,19,RED,true);addText(s,x[1],365,y,820,35,19,INK);});
 addText(s,'The season-end report is a separate deliverable: exact hits, top-three coverage, points error, position error, baselines and documented misses.',82,576,1090,52,17,MUTED);
 note(s,'Walk interviewers from question and source quality through cleaning, measures, forecast method, uncertainty and future validation.',['README.md','data_dictionary.md','validation_report.md','forecast_edition_methodology.md']);
}

// 13. Click-through scenario dashboard for live what-if questions.
{
 const s=addSlide('Change the scenario while presenting');
 addText(s,'Interactive forecast sensitivity workbench',78,132,940,36,23,RED,true);
 addText(s,'Select a race and driver, then change the assumed effects of weather, tyre plan, and pit-lane time. The browser workbench recalculates expected event points, redistributes the 101-point race pool, and reranks the field.',78,180,1090,86,20,NAVY,true);
 const fields=[['WEATHER','Choose dry, wet, hot or changing conditions; enter the assumed relative time change.'],['TYRE PLAN','Switch compound strategy and enter the assumed relative time change.'],['PIT TIME','Add seconds per affected stop and choose the number of affected stops.'],['OUTPUT','See adjusted point totals, winner pick, and rank movement side by side.']];
 fields.forEach((x,i)=>{const y=300+i*62;addText(s,x[0],84,y,190,28,15,RED,true);addText(s,x[1],290,y,850,36,18,INK);});
 addText(s,'The seconds-to-points conversion is editable and assumption-based. It has not been fitted or validated against race outcomes; use it to explain sensitivity, not as a causal estimate.',84,556,1060,50,15,MUTED);
 const liveUrl=pathToFileURL(path.join(OUT,'F1_2026_Live_Scenario_Explorer.html')).href;
 const pbiUrl=pathToFileURL(path.join(OUT,'F1_2026_Forecast_Analysis.pbix')).href;
 button(s,'Open live scenario explorer',liveUrl+'#scenario',84,618,330);
 button(s,'Open local Power BI report',pbiUrl,438,618,330);
 note(s,'In slide show, click the live scenario explorer link to open the offline dashboard in the default browser. Adjust the controls, then return with Alt+Tab. A Power BI Desktop report can also be opened with the second button. A Power BI export-to-PowerPoint snapshot is static; embedding a live Power BI add-in requires a Power BI Service report and account access.',['forecast_edition_methodology.md','data/powerbi_ready/f1_2026_forecast_event_driver.csv','data/powerbi_ready/f1_2026_projected_final_standings.csv']);
}

// 14. Matched on-track attendance and indexed online measures.
{
 const s=addSlide('2025 vs 2026 audience: track and online');
 addText(s,'ON-TRACK · MATCHED FIRST 11 RACES',78,130,510,28,16,RED,true);
 chart(s,'bar',['2025 · same 11 events','2026 · same 11 events'],[
  {name:'Weekend attendance (millions)',values:[3.4,3.7],fill:BLUE}],{left:80,top:168,width:510,height:286},{hasLegend:false,xAxis:{title:'Weekend attendances · source counts rounded'}});
 addText(s,'F1’s reported like-for-like change: +6%. The chart uses rounded attendance values (~3.4m and ~3.7m), whose ratio will not exactly reproduce +6%.',86,467,495,72,14,MUTED);
 addText(s,'ONLINE · INDEXED MIDSEASON GROWTH',640,130,560,28,16,RED,true);
 chart(s,'bar',['Social followers','Social impressions','Social video views'],[
  {name:'2025 matched period = 100',values:[100,100,100],fill:'#8FA1AE'},
  {name:'2026 reported index',values:[119,112,154],fill:RED}],{left:620,top:168,width:590,height:286},{hasLegend:true,xAxis:{title:'2025 = 100; reported growth applied to index'}});
 addText(s,'F1 reported +19% followers, +12% impressions, and +54% video views. 2026 reported social following: more than 125m.',632,467,580,65,14,MUTED);
 addText(s,'Separate broadcast examples: Italy TV audiences +27% through the British GP; China GP weekend TV audiences more than doubled; Monaco reached nearly 80m global event viewers, up double digits.',82,551,1100,39,13,INK);
 addText(s,'Midseason window ends at Hungary. These are different measures, not a combined count. 2026 full-season totals were unavailable.',82,592,1090,27,12,MUTED);
 const liveUrl=pathToFileURL(path.join(OUT,'F1_2026_Live_Scenario_Explorer.html')).href;
 button(s,'Open interactive audience dashboard',liveUrl+'#audience',82,628,370);
 note(s,'2026 F1 midseason audience update (29 Jul 2026): about 3.7m attendees vs about 3.4m at the same first 11 events in 2025, with the official reported increase of 6%. Counts are rounded; do not recalculate the reported rate from them. Digital measures use 2025 index = 100 because matching absolute counts were not published for each metric. The 2025 season-end attendance total was 6.75m, but it is not like-for-like with a 2026 midseason total.',['https://www.formula1.com/en/latest/article/in-numbers-from-record-crowds-to-environmental-initiatives-the-incredible-stats-behind-the-2026-f1-season-so-far.fqLZeO0jmXKY8oEu6aT34.fqLZeO0jmXKY8oEu6aT34','https://www.libertymedia.com/investors/financial-information/sec-filings/content/0001560385-26-000028/0001560385-26-000028.pdf']);
}

// 15. Regulation timeline and attributed driver evidence.
{
 const s=addSlide('Rule changes and driver views');
 addText(s,'2026 CHANGE LOG',80,126,300,28,16,RED,true);
 rules.filter(r=>r.season_scope==='2026').slice(0,3).forEach((r,i)=>{const y=150+i*88;addText(s,r.announcement_date,82,y,135,22,12,MUTED,true);addText(s,r.rule_area,224,y,260,24,13,RED,true);addText(s,((r.change_summary||'').slice(0,142).trimEnd()+'…'),224,y+22,930,52,13,INK);});
 addText(s,'DRIVER COMMENTS',80,422,260,27,15,RED,true);
 const comments=views.slice(0,2).map(r=>`${r.driver}: ${r.driver==='George Russell'?'Said the cars felt nicer after later refinements; raised tyre pressures as a shared concern.':'Preferred the previous cars; said energy management still reduced enjoyment on some circuits.'}`).join('\n');
 addText(s,comments,82,452,1070,68,12,INK);
 addText(s,'Attributed examples, not representative polling. Future proposals are separate; overlapping 2026 changes limit causal claims.',82,527,1090,35,12,MUTED);
 const liveUrl=pathToFileURL(path.join(OUT,'F1_2026_Live_Scenario_Explorer.html')).href;
 button(s,'Open rule-change and driver-view dashboard',liveUrl+'#rules',82,612,430);
 note(s,'The local interactive dashboard filters the regulation log by rule area and preserves status, reason, and analysis treatment. It also includes attributed driver comments and interpretation limits. Sources are linked per row.',['data/research/regulation_change_log_2026.csv','data/research/driver_rule_views_2026.csv']);
}

// 16. Post-race score for the immutable Abu Dhabi grid baseline.
{
 const s=addSlide('Abu Dhabi forecast: post-race score','2026 Formula 1 Season Analysis','Evidence cutoff · forecast frozen 2026-12-06 12:48:45 UTC · scored 2026-12-07');
 const cards=[['0 / 1','Exact winner','Hadjar pick · Verstappen won'],['1 / 3','Podium drivers','Antonelli was the only covered podium driver'],['8 / 10','Top-ten coverage','Two forecast top-ten drivers fell outside actual top ten'],['2.158','Position MAE','19 classified drivers · DNFs excluded'],['2.727','Points MAE','22 starters · absolute error per driver']];
 cards.forEach((x,i)=>{const col=i%3,row=Math.floor(i/3),xx=78+col*390,yy=142+row*165;addText(s,x[0],xx,yy,330,55,34,RED,true);addText(s,x[1],xx,yy+54,330,30,17,NAVY,true);addText(s,x[2],xx,yy+85,335,55,13,MUTED);});
 addText(s,'This is one event scored against the official FIA classification, not season accuracy or a calibrated probability. The pre-race forecast CSV remains unchanged.',82,494,1080,56,17,INK,true);
 addText(s,'Use the Abu Dhabi Validation and Abu Dhabi Accuracy workbook sheets for every driver and metric. The Power BI model must be refreshed separately from the updated export CSVs.',82,565,1080,48,14,MUTED);
 addText(s,'Forecast frozen 6 Dec 2026, 12:48:45 UTC · scored 7 Dec 2026 · FIA Doc 63',82,626,1080,24,12,MUTED,true);
 note(s,'FIA Doc 63 Final Race Classification. Scorecard and limitations: data/validation/abu_dhabi_race_day_error_review_2026-12-07.md.',['https://www.fia.com/system/files/decision-document/2026_abu_dhabi_grand_prix_-_final_race_classification.pdf']);
}

await fs.mkdir(path.join(OUT,'deck_previews'),{recursive:true});
for(let i=0;i<p.slides.items.length;i++){
 const blob=await p.export({slide:p.slides.items[i],format:'png',scale:1});
 await fs.writeFile(path.join(OUT,'deck_previews',`slide-${String(i+1).padStart(2,'0')}.png`),new Uint8Array(await blob.arrayBuffer()));
}
const finalDeck=path.join(OUT,'F1_2026_Interactive_Forecast_Presentation.pptx');
const pptx=await p.export({format:'pptx'});await fs.writeFile(finalDeck,new Uint8Array(await pptx.arrayBuffer()));
console.log(`Created ${p.slides.items.length} slides in ${finalDeck}`);
