"""Self-contained offline 7-tab HTML5 Studio generator (docs/index.html)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def build_offline_studio(
    metrics: dict[str, Any],
    live_model: dict[str, Any],
    dossier_md: str,
    out_path: Path,
) -> Path:
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    m_json = json.dumps(metrics, ensure_ascii=False)
    l_json = json.dumps(live_model, ensure_ascii=False)
    d_json = json.dumps(dossier_md, ensure_ascii=False)

    html = f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>Smart-City Traffic Conformal Ops Studio · UCI #492</title>
<style>
  :root {{ --bg:#f4f7fb; --card:#fff; --ink:#0f172a; --muted:#475569; --accent:#2563eb; --teal:#0d9488; --amber:#d97706; --red:#dc2626; --border:#e2e8f0; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif; background:var(--bg); color:var(--ink); line-height:1.48; }}
  header {{ background:linear-gradient(120deg,#0f172a,#2563eb); color:#fff; padding:22px 24px; }}
  header h1 {{ margin:0 0 6px; font-size:1.38rem; }}
  header p {{ margin:0; font-size:0.9rem; color:#dbeafe; }}
  .badge {{ display:inline-block; background:rgba(255,255,255,0.16); padding:3px 9px; border-radius:99px; font-size:0.74rem; margin:6px 6px 0 0; }}
  .warn {{ background:#fef3c7; border-left:4px solid var(--amber); padding:10px 14px; font-size:0.84rem; color:#78350f; margin:14px auto 0; max-width:1180px; border-radius:6px; }}
  nav {{ display:flex; flex-wrap:wrap; gap:6px; max-width:1180px; margin:14px auto 0; padding:0 16px; }}
  nav button {{ border:1px solid var(--border); background:#fff; color:var(--ink); padding:8px 13px; border-radius:8px; cursor:pointer; font-weight:600; font-size:0.82rem; }}
  nav button.active {{ background:var(--accent); color:#fff; border-color:var(--accent); }}
  main {{ max-width:1180px; margin:14px auto 34px; padding:0 16px; }}
  .tab {{ display:none; }}
  .tab.active {{ display:block; }}
  .grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(210px,1fr)); gap:12px; margin-bottom:14px; }}
  .card {{ background:var(--card); border:1px solid var(--border); border-radius:12px; padding:15px 16px; box-shadow:0 1px 3px rgba(15,23,42,.04); margin-bottom:14px; }}
  .kpi .lbl {{ font-size:0.76rem; color:var(--muted); text-transform:uppercase; letter-spacing:.03em; }}
  .kpi .val {{ font-size:1.45rem; font-weight:800; color:var(--ink); margin-top:4px; }}
  .kpi .sub {{ font-size:0.77rem; color:var(--muted); margin-top:2px; }}
  table {{ width:100%; border-collapse:collapse; font-size:0.84rem; }}
  th,td {{ padding:7px 9px; border-bottom:1px solid var(--border); text-align:left; }}
  th {{ background:#f8fafc; font-weight:700; color:#334155; }}
  td.num,th.num {{ text-align:right; font-variant-numeric:tabular-nums; }}
  .pill {{ display:inline-block; padding:2px 8px; border-radius:99px; font-size:0.74rem; font-weight:700; }}
  .pass {{ background:#dcfce7; color:#166534; }}
  .rev {{ background:#fef3c7; color:#92400e; }}
  .fail {{ background:#fee2e2; color:#991b1b; }}
  .form-grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(195px,1fr)); gap:10px; }}
  label {{ display:block; font-size:0.78rem; font-weight:600; color:#334155; margin-bottom:4px; }}
  input[type=number],select {{ width:100%; padding:6px 8px; border:1px solid #cbd5e1; border-radius:6px; font-size:0.86rem; }}
  .bar-row {{ display:grid; grid-template-columns:190px 1fr 80px; align-items:center; gap:8px; margin:5px 0; font-size:0.8rem; }}
  .bar-track {{ background:#e2e8f0; height:12px; border-radius:6px; overflow:hidden; }}
  .bar-fill {{ height:100%; border-radius:6px; }}
  .btn {{ background:var(--accent); color:#fff; border:none; padding:9px 15px; border-radius:8px; font-weight:700; cursor:pointer; font-size:0.84rem; }}
  pre {{ background:#0f172a; color:#e2e8f0; padding:14px; border-radius:10px; overflow:auto; font-size:0.78rem; max-height:430px; white-space:pre-wrap; }}
  footer {{ text-align:center; color:var(--muted); font-size:0.8rem; padding:16px; }}
</style>
</head>
<body>
<header>
  <h1>Smart-City Traffic Conformal Ops Studio · UCI #492</h1>
  <p>6 años de tráfico real I-94, reparación de 4 defectos reales, Conformal ACI P90 y despacho de carril gestionado</p>
  <div>
    <span class="badge">48.204 filas crudas</span>
    <span class="badge">0 filas sintéticas</span>
    <span class="badge">Bug festivos 00:00 reparado</span>
    <span class="badge">100 % offline</span>
    <span class="badge">Alejandro Montejo de Luna</span>
  </div>
</header>
<div class="warn">
  <strong>Aviso metodológico:</strong> Los costes operativos de carril gestionado (€180/h) y penalización por congestión severa (€950/h si ≥5.000 veh/h) son <strong>ilustrativos</strong> para evaluación pedagógica.
</div>
<nav id="tabs">
  <button class="active" data-tab="t1">1. Resumen</button>
  <button data-tab="t2">2. Defectos y Backtest</button>
  <button data-tab="t3">3. Conformal P90 y Coste</button>
  <button data-tab="t4">4. Clima y Festivos</button>
  <button data-tab="t5">5. Simulador en vivo</button>
  <button data-tab="t6">6. Explicabilidad</button>
  <button data-tab="t7">7. Dossier y Ledger</button>
</nav>
<main>
  <section id="t1" class="tab active"></section>
  <section id="t2" class="tab"></section>
  <section id="t3" class="tab"></section>
  <section id="t4" class="tab"></section>
  <section id="t5" class="tab"></section>
  <section id="t6" class="tab"></section>
  <section id="t7" class="tab"></section>
</main>
<footer>Código MIT © 2026 Alejandro Montejo de Luna · Dataset UCI #492 (DOI: 10.24432/C5X60B)</footer>
<script>
const M = {m_json};
const L = {l_json};
const DOSSIER_MD = {d_json};
const fmtEur = v => '€' + Math.round(v).toLocaleString('es-ES');
const badge = v => `<span class="pill ${{v==='PASS'?'pass':(v==='REVIEW_REQUIRED'?'rev':'fail')}}">${{v}}</span>`;

document.querySelectorAll('#tabs button').forEach(btn => btn.addEventListener('click', () => {{
  document.querySelectorAll('#tabs button').forEach(b => b.classList.remove('active'));
  document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
  btn.classList.add('active');
  document.getElementById(btn.dataset.tab).classList.add('active');
}}));

const gbt = M.models_summary.find(x => x.model==='causal_gbt_d3_clean');
const hb = M.holiday_bug_impact;
document.getElementById('t1').innerHTML = `
  <div class="grid">
    <div class="card kpi"><div class="lbl">Filas crudas (Bronze)</div><div class="val">${{M.n_bronze_rows.toLocaleString('es-ES')}}</div><div class="sub">${{M.n_duplicate_timestamps.toLocaleString('es-ES')}} dup. → ${{M.n_gold_causal_hours.toLocaleString('es-ES')}} Gold causales</div></div>
    <div class="card kpi"><div class="lbl">GBT d=3 causal (2018)</div><div class="val">${{gbt.wape_pct.toFixed(2)}}%</div><div class="sub">WAPE · MAE ${{gbt.mae.toFixed(0)}} veh/h · R² ${{gbt.r2.toFixed(4)}}</div></div>
    <div class="card kpi"><div class="lbl">Fix festivos 00:00</div><div class="val">−${{hb.mae_reduction_pct.toFixed(1)}}%</div><div class="sub">MAE diurno ${{hb.raw_bug_mae.toFixed(0)}} → ${{hb.fixed_mae.toFixed(0)}} veh/h</div></div>
    <div class="card kpi"><div class="lbl">Split P90 (2018)</div><div class="val">${{M.conformal.summary[1].coverage_pct.toFixed(1)}}%</div><div class="sub">Margen +${{M.conformal.q_split_veh.toFixed(0)}} veh/h</div></div>
  </div>
  <div class="card"><h3>Comparativa de 6 modelos (2018 no visto)</h3>
    <table><thead><tr><th>Modelo</th><th class="num">MAE</th><th class="num">WAPE</th><th class="num">R²</th><th>Desplegable</th></tr></thead>
    <tbody>${{M.models_summary.map(r => `<tr><td>${{r.label_es}}</td><td class="num">${{r.mae.toFixed(1)}}</td><td class="num">${{r.wape_pct.toFixed(2)}}%</td><td class="num">${{r.r2.toFixed(4)}}</td><td>${{badge(r.deployable?'PASS':'FAIL')}}</td></tr>`).join('')}}</tbody></table>
  </div>
  <div class="card"><h3>8 Aserciones SQL Medallion</h3>
    <table><thead><tr><th>Aserción</th><th>Estado</th><th class="num">Observado</th></tr></thead>
    <tbody>${{M.sql_assertions.map(a => `<tr><td><code>${{a.assertion}}</code></td><td>${{badge(a.passed?'PASS':'FAIL')}}</td><td class="num">${{a.observed}}</td></tr>`).join('')}}</tbody></table>
  </div>`;

document.getElementById('t2').innerHTML = `
  <div class="card"><h3>4 Defectos reales auditados en UCI #492</h3>
    <ul>
      <li><strong>${{M.n_duplicate_timestamps.toLocaleString('es-ES')}} timestamps duplicados:</strong> el split ingenuo con <code>lag-1</code> en Bronze tenía <strong>${{M.duplicate_lag_trap_2018.exact_duplicate_pairs_2018}} pares duplicados (${{M.duplicate_lag_trap_2018.duplicate_pct_2018}}%)</strong> en 2018.</li>
      <li><strong>${{M.n_zero_kelvin_repaired}} temperaturas 0 K</strong> reparadas con la última lectura válida.</li>
      <li><strong>${{M.n_rain_spikes_repaired}} pico extremo de lluvia (9.831,3 mm/h)</strong> el 2016-07-11 17:00 reparado.</li>
      <li><strong>Bug de festivos solo a medianoche (00:00):</strong> propagado a <strong>${{M.n_holiday_daytime_fixed}} horas diurnas</strong> en ${{M.n_holiday_dates}} fechas festivas.</li>
    </ul>
  </div>
  <div class="card"><h3>Backtest anual expansivo (2015–2018)</h3>
    <table><thead><tr><th>Año</th><th class="num">n train</th><th class="num">n eval</th><th class="num">Ridge WAPE</th><th class="num">GBT WAPE</th><th class="num">GBT MAE</th><th class="num">GBT R²</th></tr></thead>
    <tbody>${{M.expanding_backtest.map(b => `<tr><td><strong>${{b.eval_year}}</strong></td><td class="num">${{b.n_train}}</td><td class="num">${{b.n_eval}}</td><td class="num">${{b.ridge_wape_pct.toFixed(2)}}%</td><td class="num">${{b.gbt_wape_pct.toFixed(2)}}%</td><td class="num">${{b.gbt_mae.toFixed(1)}}</td><td class="num">${{b.gbt_r2.toFixed(4)}}</td></tr>`).join('')}}</tbody></table>
  </div>`;

document.getElementById('t3').innerHTML = `
  <div class="card"><h3>Comparativa de intervalos P90 (objetivo nominal 90%)</h3>
    <table><thead><tr><th>Método</th><th class="num">Cobertura</th><th class="num">Pinball P90</th><th class="num">Margen medio</th></tr></thead>
    <tbody>${{M.conformal.summary.map(c => `<tr><td>${{c.label_es}}</td><td class="num"><strong>${{c.coverage_pct.toFixed(2)}}%</strong></td><td class="num">${{c.pinball_p90.toFixed(2)}}</td><td class="num">+${{c.avg_headroom_veh.toFixed(0)}} veh/h</td></tr>`).join('')}}</tbody></table>
  </div>
  <div class="card"><h3>Coste ilustrativo de despacho de carril gestionado (2018, umbral ≥ 5.000 veh/h)</h3>
    <table><thead><tr><th>Política</th><th class="num">Horas activ.</th><th class="num">Catch ≥5k</th><th class="num">Coste (€)</th><th class="num">Reducción</th></tr></thead>
    <tbody>${{M.dispatch_economics.policies.map(p => `<tr><td>${{p.label_es}}</td><td class="num">${{p.hours_dispatched}}</td><td class="num">${{p.catch_rate_pct.toFixed(1)}}%</td><td class="num"><strong>${{fmtEur(p.total_cost_eur)}}</strong></td><td class="num">−${{p.cost_reduction_pct.toFixed(1)}}%</td></tr>`).join('')}}</tbody></table>
  </div>`;

document.getElementById('t4').innerHTML = `
  <div class="card"><h3>Cobertura P90 por tipo de día (brecha Split: ${{M.regime_audit.daytype_split_cov_gap_pp.toFixed(2)}} pp)</h3>
    <table><thead><tr><th>Día</th><th class="num">n</th><th class="num">MAE</th><th class="num">WAPE</th><th class="num">Split P90</th><th class="num">Scaled P90</th><th class="num">Online ACI</th></tr></thead>
    <tbody>${{M.regime_audit.by_day_type.map(r => `<tr><td><strong>${{r.slice}}</strong></td><td class="num">${{r.n}}</td><td class="num">${{r.mae.toFixed(1)}}</td><td class="num">${{r.wape_pct.toFixed(2)}}%</td><td class="num">${{r.split_p90_cov_pct.toFixed(1)}}%</td><td class="num">${{r.scaled_p90_cov_pct.toFixed(1)}}%</td><td class="num">${{r.aci_p90_cov_pct.toFixed(1)}}%</td></tr>`).join('')}}</tbody></table>
  </div>
  <div class="card"><h3>Cobertura P90 por régimen climático (brecha Split: ${{M.regime_audit.weather_split_cov_gap_pp.toFixed(2)}} pp)</h3>
    <table><thead><tr><th>Clima</th><th class="num">n</th><th class="num">MAE</th><th class="num">WAPE</th><th class="num">Split P90</th><th class="num">Scaled P90</th><th class="num">Online ACI</th></tr></thead>
    <tbody>${{M.regime_audit.by_weather.map(r => `<tr><td><strong>${{r.slice}}</strong></td><td class="num">${{r.n}}</td><td class="num">${{r.mae.toFixed(1)}}</td><td class="num">${{r.wape_pct.toFixed(2)}}%</td><td class="num">${{r.split_p90_cov_pct.toFixed(1)}}%</td><td class="num">${{r.scaled_p90_cov_pct.toFixed(1)}}%</td><td class="num">${{r.aci_p90_cov_pct.toFixed(1)}}%</td></tr>`).join('')}}</tbody></table>
  </div>`;

document.getElementById('t5').innerHTML = `
  <div class="card"><h3>Simulador horario I-94 en vivo (Ridge causal + Split Conformal P90)</h3>
    <div class="form-grid">
      <div><label>Tráfico t−1h (veh/h)</label><input type="number" id="s_l1" value="4600" /></div>
      <div><label>Tráfico t−2h (veh/h)</label><input type="number" id="s_l2" value="4200" /></div>
      <div><label>Tráfico t−24h (veh/h)</label><input type="number" id="s_l24" value="4700" /></div>
      <div><label>Tráfico t−168h (veh/h)</label><input type="number" id="s_l168" value="4650" /></div>
      <div><label>Hora (0–23)</label><input type="number" min="0" max="23" id="s_hr" value="8" /></div>
      <div><label>Temperatura (°C)</label><input type="number" id="s_t" value="-4" /></div>
      <div><label>Festivo día completo</label><select id="s_hol"><option value="0">No</option><option value="1">Sí (reparado)</option></select></div>
      <div><label>Fin de semana</label><select id="s_wk"><option value="0">No</option><option value="1">Sí</option></select></div>
    </div>
    <div id="sim-out" style="margin-top:14px;"></div>
  </div>`;
function runSim() {{
  const l1 = +document.getElementById('s_l1').value, l2 = +document.getElementById('s_l2').value;
  const l24 = +document.getElementById('s_l24').value, l168 = +document.getElementById('s_l168').value;
  const hr = +document.getElementById('s_hr').value, tc = +document.getElementById('s_t').value;
  const hol = +document.getElementById('s_hol').value, wk = +document.getElementById('s_wk').value;
  const ang = 2*Math.PI*hr/24;
  const x = [l1,l2,l24,l168,l1-l2,l1/Math.max(l168,100),Math.sin(ang),Math.cos(ang),Math.sin(2*ang),Math.cos(2*ang),wk,[7,8,9,15,16,17,18].includes(hr)?1:0,hol,tc,0,0,75,0,0,1];
  let pred = L.intercept;
  const cs = [];
  for (let j=0;j<x.length;j++) {{
    const c = ((x[j]-L.scaler.means[j])/L.scaler.stds[j]) * L.coef[j];
    pred += c; cs.push({{lbl: L.feature_labels_es[j], c}});
  }}
  pred = Math.max(0, pred);
  const p90 = pred + L.q_split_p90_veh;
  const disp = p90 >= L.congestion_threshold_veh;
  cs.sort((a,b)=>Math.abs(b.c)-Math.abs(a.c));
  const mx = Math.max(...cs.slice(0,6).map(d=>Math.abs(d.c)), 50);
  document.getElementById('sim-out').innerHTML = `
    <div class="grid">
      <div class="card kpi"><div class="lbl">Predicción Ridge</div><div class="val">${{Math.round(pred).toLocaleString('es-ES')}}</div><div class="sub">veh/h</div></div>
      <div class="card kpi"><div class="lbl">Cota Split P90</div><div class="val">${{Math.round(p90).toLocaleString('es-ES')}}</div><div class="sub">+${{L.q_split_p90_veh.toFixed(0)}} veh/h</div></div>
      <div class="card kpi"><div class="lbl">Carril gestionado</div><div class="val" style="font-size:1.1rem;">${{disp?'ACTIVAR (≥5k)':'ESPERA (<5k)'}}</div><div class="sub">${{badge(disp?'FAIL':'PASS')}}</div></div>
    </div>
    ${{cs.slice(0,6).map(d => `<div class="bar-row"><span>${{d.lbl}}</span><div class="bar-track"><div class="bar-fill" style="width:${{(100*Math.abs(d.c)/mx).toFixed(1)}}%;background:${{d.c>=0?'#0d9488':'#dc2626'}}"></div></div><span style="text-align:right;font-weight:700;">${{d.c>=0?'+':''}}${{Math.round(d.c)}}</span></div>`).join('')}}`;
}}
['s_l1','s_l2','s_l24','s_l168','s_hr','s_t','s_hol','s_wk'].forEach(id => document.getElementById(id).addEventListener('input', runSim));
runSim();

const tp = M.permutation_importance.features.slice(0,10);
const mp = Math.max(...tp.map(x=>x.mae_increase_mean), 1);
const ex = M.example_peak_explanation;
document.getElementById('t6').innerHTML = `
  <div class="card"><h3>Top-10 motores de tráfico (GBT d=3, 2018)</h3>
    ${{tp.map(p => `<div class="bar-row"><span>${{p.label_es}}</span><div class="bar-track"><div class="bar-fill" style="width:${{(100*p.mae_increase_mean/mp).toFixed(1)}}%;background:#2563eb"></div></div><span style="text-align:right;font-weight:700;">+${{p.mae_increase_mean.toFixed(1)}}</span></div>`).join('')}}
  </div>
  <div class="card"><h3>Hora pico real ${{ex.date_time}} (${{ex.weather_regime}})</h3>
    <p>Real: <strong>${{ex.actual_veh.toLocaleString('es-ES')}} veh/h</strong> · Predicho Ridge: <strong>${{Math.round(ex.predicted_veh).toLocaleString('es-ES')}} veh/h</strong>.</p>
  </div>`;

document.getElementById('t7').innerHTML = `
  <div class="card"><h3>Ledger SQLite SHA-256</h3>
    <p>Estado: ${{badge(M.sqlite_ledger_valid?'PASS':'FAIL')}} · Eventos: <strong>${{M.sqlite_ledger_rows}}</strong> · Head: <code>${{M.sqlite_ledger_head}}</code></p>
    <button class="btn" id="dl-btn">Descargar dossier Markdown</button>
  </div>
  <div class="card"><pre id="dp"></pre></div>`;
document.getElementById('dp').textContent = DOSSIER_MD;
document.getElementById('dl-btn').addEventListener('click', () => {{
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([DOSSIER_MD], {{type:'text/markdown;charset=utf-8'}}));
  a.download = 'traffic_ops_governance_dossier.md'; a.click();
}});
</script>
</body>
</html>"""
    out_path.write_text(html, encoding="utf-8")
    return out_path
