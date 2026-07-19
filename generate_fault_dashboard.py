#!/usr/bin/env python3
"""
Generate Network Engineering Fault Ticket Dashboard
OLT / ODN / Modem — 6 months analysis (Jan–Jun 2026)
"""
import json, os
from datetime import datetime

with open('/Users/bbae/GPTCodex/fault-ticket/network_eng_analysis.json', encoding='utf-8') as f:
    D = json.load(f)

# Load AREA_SCAB mapping if available for resolving human-readable SCAB area names
scab_map = {}
path_scab = "/Users/bbae/GPTCodex/AREA_SCAB.xlsx"
if os.path.exists(path_scab):
    try:
        import pandas as pd
        df_scab = pd.read_excel(path_scab, sheet_name="Export Worksheet")
        df_scab['clean_code'] = df_scab['AREA_CODE'].dropna().astype(str).str.split('.').str[0]
        df_scab['has_local'] = df_scab['LOCAL_NAME'].notna()
        df_scab_sorted = df_scab.sort_values(by='has_local', ascending=False)
        df_scab_unique = df_scab_sorted.drop_duplicates(subset=['clean_code'])
        scab_map = df_scab_unique.set_index('clean_code')[['AREA_NAME', 'LOCAL_NAME']].to_dict('index')
    except Exception as e:
        print(f"Warning: Could not load {path_scab}: {e}")

def resolve_scab(code_str):
    code_str = str(code_str).split('.')[0].strip()
    for length in [12, 10, 8, 6, 4]:
        sub_code = code_str[:length]
        match = scab_map.get(sub_code)
        if match:
            local = match.get('LOCAL_NAME')
            eng = match.get('AREA_NAME')
            is_local_nan = pd.isna(local) or str(local).lower() == 'nan' if 'pd' in globals() else True
            is_eng_nan = pd.isna(eng) or str(eng).lower() == 'nan' if 'pd' in globals() else True
            if not is_local_nan and not is_eng_nan:
                return f"{local} ({eng})"
            elif not is_local_nan:
                return str(local)
            elif not is_eng_nan:
                return str(eng)
            else:
                return f"Area {sub_code}"
    return "Unknown Area"

def badge_risk(v):
    if v >= 500: return '<span class="badge badge-red">CRITICAL</span>'
    elif v >= 300: return '<span class="badge badge-yellow">HIGH</span>'
    else: return '<span class="badge badge-blue">MEDIUM</span>'

def modem_action_badge(model):
    if model in ['HG8247','HG8122','F668','AN5506']:
        return '<span class="badge badge-red">EOL Swap</span>'
    elif model in ['T626ProV2','GN542VF']:
        return '<span class="badge badge-yellow">Monitor/FW</span>'
    else:
        return '<span class="badge badge-green">Stable</span>'

months = D['months']
monthly_totals = D['monthly_totals']
olt_by_month   = D['monthly_summary']['OLT']
l2_by_month    = D['monthly_summary']['L2']
drop_by_month  = D['monthly_summary']['Drop_Wire']
modem_by_month = D['monthly_summary']['Modem_CPE']
fiber_by_month = D['monthly_summary']['Fiber_Outage']
odn_by_month   = D['monthly_summary']['ODN_Total']

# KPIs
total_tickets  = sum(monthly_totals.values())
total_olt      = sum(olt_by_month.values())
total_odn      = sum(odn_by_month.values())
total_modem    = sum(modem_by_month.values())
total_fiber    = sum(fiber_by_month.values())
total_l2       = sum(l2_by_month.values())
total_drop     = sum(drop_by_month.values())

# Modem model totals
modem_models = D['modem_model_by_month']
model_totals = {m: sum(v.values()) for m, v in modem_models.items()}
model_totals_sorted = dict(sorted(model_totals.items(), key=lambda x: -x[1]))

# OLT issue types totals
olt_issue = D['olt_issue_by_month']
olt_issue_totals = {k: sum(v.values()) for k, v in olt_issue.items()}
olt_issue_sorted = dict(sorted(olt_issue_totals.items(), key=lambda x: -x[1]))

def js_arr(d):
    return json.dumps([d.get(m, 0) for m in months])

def js_dict_vals(d, keys):
    return json.dumps([d.get(k, 0) for k in keys])

# Modem model monthly series
modem_top_models = [k for k in list(model_totals_sorted.keys()) if k != 'Unknown/Other'][:10]
MODEM_COLORS = ['#6366f1','#f59e0b','#10b981','#ef4444','#3b82f6','#ec4899','#14b8a6','#f97316','#a78bfa','#84cc16']

# OLT issue type series
olt_issue_keys = list(olt_issue_sorted.keys())
OLT_COLORS = ['#ef4444','#f97316','#facc15','#10b981','#6366f1','#a78bfa','#ec4899']

# Province data
l2_prov = D['l2_province']
drop_prov = D['drop_province']
fiber_prov = D['fiber_province']
olt_prov = D['olt_province']
modem_prov = D['modem_province']
nn_hot = D['nn_id_hotspots']

# Top 15 provinces for each
def top15(d):
    s = sorted(d.items(), key=lambda x: -x[1])[:15]
    return [x[0] for x in s], [x[1] for x in s]

l2_prov_labels, l2_prov_vals = top15(l2_prov)
drop_prov_labels, drop_prov_vals = top15(drop_prov)
fiber_prov_labels, fiber_prov_vals = top15(fiber_prov)
olt_prov_labels, olt_prov_vals = top15(olt_prov)

# NN_ID hotspots top20 (resolved with area names)
nn_items = []
for code, v in sorted(nn_hot.items(), key=lambda x: -x[1])[:20]:
    geo_code = code.split('-')[0].strip()
    area_name = resolve_scab(geo_code)
    nn_items.append((code, v, area_name))

nn_labels = []
for code, v, area_name in nn_items:
    thai_part = area_name.split(' (')[0].strip()
    nn_labels.append(f"{thai_part} ({code})")

nn_values = [x[1] for x in nn_items]

# Region OLT
olt_region = D['olt_region']
region_labels = list(olt_region.keys())
region_values = list(olt_region.values())

def fmt(n):
    return f"{n:,}"

def pct(n, total):
    if total == 0: return 0
    return round(n/total*100, 1)

now_str = datetime.now().strftime('%d/%m/%Y %H:%M')

# Pre-compute OLT issue totals
card_total = sum(D['olt_issue_by_month'].get('Card Failure', {}).values())
port_total = sum(D['olt_issue_by_month'].get('Port Failure', {}).values())
shelf_total = sum(D['olt_issue_by_month'].get('Shelf Failure', {}).values())
olt_other_total = sum(D['olt_issue_by_month'].get('OLT Other', {}).values())

# Category share: Core/Backbone total %
core_total = sum(D['category_by_month'].get('Core / Backbone Network', {}).values())
core_pct_share = pct(core_total, total_tickets)
SCAB_HOTSPOT = sorted(
    [(k.split('.')[0], v) for k, v in D['odn_scab_hotspots'].items()],
    key=lambda x: -x[1]
)
# Deduplicate
seen_scab = {}
for k, v in SCAB_HOTSPOT:
    if k not in seen_scab:
        seen_scab[k] = v
scab_top = list(seen_scab.items())[:15]

# Pre-build SCAB table rows
scab_rows_html = ''
for k, v in scab_top:
    area_name = resolve_scab(k)
    scab_rows_html += f'<tr><td><b>{k}</b> <span style="color:var(--muted);font-size:0.8rem">({area_name})</span></td><td style="color:var(--orange);font-weight:700">{fmt(v)}</td><td>{badge_risk(v)}</td></tr>\n'

# Pre-build modem table header months
modem_month_headers = ''.join(f'<th>{m}</th>' for m in months)

# Pre-build modem table rows
modem_rows_html = ''
for model in modem_top_models:
    if model == 'Unknown/Other':
        continue
    month_cells = ''.join(f'<td>{fmt(modem_models.get(model, {}).get(m, 0))}</td>' for m in months)
    total_v = model_totals.get(model, 0)
    modem_rows_html += (
        f'<tr><td><b>{model}</b></td>'
        f'{month_cells}'
        f'<td style="color:var(--yellow);font-weight:700">{fmt(total_v)}</td>'
        f'<td>{modem_action_badge(model)}</td></tr>\n'
    )

HTML = f"""<!DOCTYPE html>
<html lang="th">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Fault Ticket — Network Engineering Planning Dashboard</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700;800&display=swap" rel="stylesheet">
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.0/dist/chart.umd.min.js"></script>
<style>
:root {{
  --bg: #0a0e1a;
  --panel: #111827;
  --panel2: #1a2235;
  --border: #1e293b;
  --text: #e2e8f0;
  --muted: #64748b;
  --accent: #6366f1;
  --green: #10b981;
  --yellow: #f59e0b;
  --red: #ef4444;
  --orange: #f97316;
  --cyan: #22d3ee;
  --purple: #a78bfa;
  --blue: #3b82f6;
  --pink: #ec4899;
}}
* {{ box-sizing: border-box; margin: 0; padding: 0; }}
body {{ background: var(--bg); color: var(--text); font-family: 'Outfit', sans-serif; min-height: 100vh; }}

/* NAV */
.top-nav {{
  background: linear-gradient(90deg, #0f172a 0%, #1e1b4b 100%);
  border-bottom: 1px solid var(--border);
  padding: 0 28px;
  display: flex; align-items: center; gap: 0;
  height: 56px; position: sticky; top: 0; z-index: 100;
}}
.nav-brand {{
  font-weight: 800; font-size: 1rem; color: var(--accent);
  margin-right: 32px; white-space: nowrap;
  display: flex; align-items: center; gap: 8px;
}}
.nav-tabs {{ display: flex; gap: 2px; overflow-x: auto; }}
.nav-tab {{
  padding: 6px 16px; border-radius: 8px; cursor: pointer;
  font-size: 0.82rem; font-weight: 500; color: var(--muted);
  border: none; background: none; transition: all .2s;
  white-space: nowrap;
}}
.nav-tab:hover {{ background: rgba(99,102,241,.15); color: var(--text); }}
.nav-tab.active {{ background: rgba(99,102,241,.25); color: var(--accent); font-weight: 600; }}

.page-header {{
  background: linear-gradient(135deg, #0f172a 0%, #1e1b4b 60%, #0f172a 100%);
  border-bottom: 1px solid var(--border);
  padding: 28px 32px 20px;
}}
.page-header h1 {{ font-size: 1.4rem; font-weight: 800; color: var(--text); }}
.page-header p {{ color: var(--muted); font-size: 0.85rem; margin-top: 4px; }}

.tab-section {{ display: none; }}
.tab-section.active {{ display: block; }}

.main-wrap {{ padding: 24px 28px; max-width: 1600px; margin: 0 auto; }}

/* KPI GRID */
.kpi-grid {{ display: grid; gap: 16px; margin-bottom: 24px; }}
.kpi-4 {{ grid-template-columns: repeat(4, 1fr); }}
.kpi-5 {{ grid-template-columns: repeat(5, 1fr); }}
.kpi-6 {{ grid-template-columns: repeat(6, 1fr); }}
.kpi-card {{
  background: var(--panel); border: 1px solid var(--border);
  border-radius: 16px; padding: 20px;
  transition: transform .2s, box-shadow .2s;
}}
.kpi-card:hover {{ transform: translateY(-2px); box-shadow: 0 8px 30px rgba(0,0,0,.4); }}
.kpi-label {{ font-size: 0.75rem; color: var(--muted); text-transform: uppercase; letter-spacing: .06em; font-weight: 600; }}
.kpi-value {{ font-size: 1.9rem; font-weight: 800; margin: 6px 0 2px; }}
.kpi-sub {{ font-size: 0.75rem; color: var(--muted); }}
.kpi-bar {{ height: 4px; border-radius: 2px; margin-top: 10px; background: var(--border); }}
.kpi-bar-fill {{ height: 4px; border-radius: 2px; }}

/* CHARTS */
.charts-grid {{ display: grid; gap: 20px; margin-bottom: 24px; }}
.g-2 {{ grid-template-columns: 1fr 1fr; }}
.g-3 {{ grid-template-columns: 1fr 1fr 1fr; }}
.g-12 {{ grid-template-columns: 1.2fr 1fr; }}
.chart-card {{
  background: var(--panel); border: 1px solid var(--border);
  border-radius: 16px; padding: 20px;
}}
.chart-card h3 {{ font-size: 0.95rem; font-weight: 700; color: var(--text); margin-bottom: 4px; }}
.chart-card p {{ font-size: 0.78rem; color: var(--muted); margin-bottom: 16px; }}
.chart-wrap {{ position: relative; }}

/* TABLES */
.table-section {{
  background: var(--panel); border: 1px solid var(--border);
  border-radius: 16px; overflow: hidden; margin-bottom: 20px;
}}
.table-toolbar {{
  display: flex; align-items: center; gap: 12px;
  padding: 14px 18px; border-bottom: 1px solid var(--border);
  flex-wrap: wrap;
}}
.table-title {{ font-weight: 700; font-size: 0.9rem; flex: 1; }}
.search-input {{
  background: var(--panel2); border: 1px solid var(--border); color: var(--text);
  border-radius: 8px; padding: 6px 12px; font-size: 0.8rem; width: 240px; outline: none;
}}
.search-input:focus {{ border-color: var(--accent); }}
.table-wrap {{ overflow-x: auto; }}
table {{ width: 100%; border-collapse: collapse; font-size: 0.82rem; }}
thead tr {{ background: #0f172a; }}
th {{ padding: 10px 14px; text-align: left; color: var(--muted); font-weight: 600; font-size: 0.76rem; text-transform: uppercase; letter-spacing: .05em; white-space: nowrap; cursor: pointer; }}
th:hover {{ color: var(--text); }}
td {{ padding: 9px 14px; border-bottom: 1px solid var(--border); white-space: nowrap; }}
tbody tr:hover {{ background: rgba(255,255,255,.03); }}
tbody tr:last-child td {{ border-bottom: none; }}

/* BADGES */
.badge {{
  display: inline-block; padding: 2px 9px; border-radius: 20px;
  font-size: 0.72rem; font-weight: 700;
}}
.badge-red {{ background: rgba(239,68,68,.15); color: #fca5a5; }}
.badge-yellow {{ background: rgba(245,158,11,.15); color: #fcd34d; }}
.badge-green {{ background: rgba(16,185,129,.15); color: #6ee7b7; }}
.badge-blue {{ background: rgba(59,130,246,.15); color: #93c5fd; }}
.badge-orange {{ background: rgba(249,115,22,.15); color: #fdba74; }}
.badge-purple {{ background: rgba(167,139,250,.15); color: #c4b5fd; }}
.badge-cyan {{ background: rgba(34,211,238,.15); color: #67e8f9; }}

/* TREND BADGE */
.trend-up {{ color: var(--red); }}
.trend-dn {{ color: var(--green); }}

/* PLANNING SECTION */
.planning-card {{
  background: linear-gradient(135deg, rgba(99,102,241,.1) 0%, rgba(139,92,246,.05) 100%);
  border: 1px solid rgba(99,102,241,.3);
  border-radius: 16px; padding: 22px; margin-bottom: 16px;
}}
.planning-card h3 {{ font-size: 1rem; font-weight: 700; color: var(--accent); margin-bottom: 12px; }}
.plan-item {{ display: flex; gap: 12px; padding: 10px 0; border-bottom: 1px solid rgba(255,255,255,.05); }}
.plan-item:last-child {{ border-bottom: none; }}
.plan-prio {{
  width: 28px; height: 28px; border-radius: 8px;
  display: flex; align-items: center; justify-content: center;
  font-weight: 800; font-size: 0.75rem; flex-shrink: 0; margin-top: 1px;
}}
.plan-prio.p1 {{ background: rgba(239,68,68,.2); color: #fca5a5; }}
.plan-prio.p2 {{ background: rgba(245,158,11,.2); color: #fcd34d; }}
.plan-prio.p3 {{ background: rgba(16,185,129,.2); color: #6ee7b7; }}
.plan-title {{ font-weight: 700; font-size: 0.88rem; }}
.plan-desc {{ font-size: 0.78rem; color: var(--muted); margin-top: 3px; }}

/* Insight box */
.insight {{ background: rgba(34,211,238,.06); border-left: 3px solid var(--cyan); border-radius: 0 8px 8px 0; padding: 10px 14px; margin: 8px 0; font-size: 0.82rem; }}
.insight strong {{ color: var(--cyan); }}

@media(max-width:900px) {{
  .kpi-4,.kpi-5,.kpi-6 {{ grid-template-columns: repeat(2,1fr); }}
  .g-2,.g-3,.g-12 {{ grid-template-columns: 1fr; }}
}}
</style>
</head>
<body>

<nav class="top-nav">
  <div class="nav-brand">🎫 Fault Ticket Analytics</div>
  <div class="nav-tabs">
    <button class="nav-tab active" onclick="showTab('overview',this)">📊 Overview</button>
    <button class="nav-tab" onclick="showTab('olt',this)">🔌 OLT / Node</button>
    <button class="nav-tab" onclick="showTab('odn',this)">🌐 ODN / Fiber</button>
    <button class="nav-tab" onclick="showTab('modem',this)">📦 Modem / CPE</button>
    <button class="nav-tab" onclick="showTab('hotspot',this)">🔥 Hotspot</button>
    <button class="nav-tab" onclick="showTab('planning',this)">🗺️ Planning</button>
  </div>
</nav>

<!-- ================================================== OVERVIEW ================================================== -->
<div id="tab-overview" class="tab-section active">
  <div class="page-header">
    <h1>📊 Fault Ticket — Network Engineering Overview</h1>
    <p>สรุปภาพรวม Fault Ticket ทั้งหมด 6 เดือน (ม.ค.–มิ.ย. 2569) รวม {fmt(total_tickets)} เคส | อัปเดต: {now_str}</p>
  </div>
  <div class="main-wrap">

    <!-- KPI Row 1 -->
    <div class="kpi-grid kpi-4" style="margin-bottom:16px;">
      <div class="kpi-card">
        <div class="kpi-label">Total Tickets (6M)</div>
        <div class="kpi-value" style="color:var(--accent)">{fmt(total_tickets)}</div>
        <div class="kpi-sub">รวม 6 เดือน (ม.ค.–มิ.ย. 2026)</div>
        <div class="kpi-bar"><div class="kpi-bar-fill" style="width:100%;background:var(--accent)"></div></div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">OLT / Active Node</div>
        <div class="kpi-value" style="color:var(--red)">{fmt(total_olt)}</div>
        <div class="kpi-sub">{pct(total_olt,total_tickets)}% | อุปกรณ์ชุมสายมีปัญหา</div>
        <div class="kpi-bar"><div class="kpi-bar-fill" style="width:{pct(total_olt,total_tickets)}%;background:var(--red)"></div></div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">ODN Total (L1+L2+DW)</div>
        <div class="kpi-value" style="color:var(--orange)">{fmt(sum(odn_by_month.values()))}</div>
        <div class="kpi-sub">{pct(sum(odn_by_month.values()),total_tickets)}% | โครงข่าย Fiber</div>
        <div class="kpi-bar"><div class="kpi-bar-fill" style="width:{pct(sum(odn_by_month.values()),total_tickets)*3:.0f}%;background:var(--orange)"></div></div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">ONT / Modem / CPE</div>
        <div class="kpi-value" style="color:var(--yellow)">{fmt(total_modem)}</div>
        <div class="kpi-sub">{pct(total_modem,total_tickets)}% | อุปกรณ์ปลายทาง</div>
        <div class="kpi-bar"><div class="kpi-bar-fill" style="width:{pct(total_modem,total_tickets)}%;background:var(--yellow)"></div></div>
      </div>
    </div>

    <!-- KPI Row 2 -->
    <div class="kpi-grid kpi-4" style="margin-bottom:24px;">
      <div class="kpi-card">
        <div class="kpi-label">Fiber Outage (Project/Broken)</div>
        <div class="kpi-value" style="color:var(--pink)">{fmt(total_fiber)}</div>
        <div class="kpi-sub">{pct(total_fiber,total_tickets)}% | สายหลักขาด</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">L2 Splitter</div>
        <div class="kpi-value" style="color:var(--cyan)">{fmt(total_l2)}</div>
        <div class="kpi-sub">{pct(total_l2,total_tickets)}% | Splitter L2 เสีย</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Drop Wire</div>
        <div class="kpi-value" style="color:var(--green)">{fmt(total_drop)}</div>
        <div class="kpi-sub">{pct(total_drop,total_tickets)}% | สายกระจายเข้าบ้าน</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">OLT Trend Jun vs Jan</div>
        <div class="kpi-value" style="color:var(--red)">+93%</div>
        <div class="kpi-sub">571 → 1,101 tickets (OLT เพิ่มขึ้นชัดเจน)</div>
      </div>
    </div>

    <div class="charts-grid g-2">
      <!-- Monthly Volume by Layer -->
      <div class="chart-card">
        <h3>Monthly Volume — OLT / ODN / Modem (6M)</h3>
        <p>ปริมาณ Ticket รายเดือน แยกตาม Network Layer</p>
        <div class="chart-wrap" style="height:280px">
          <canvas id="chartVolume"></canvas>
        </div>
      </div>
      <!-- Category Share % -->
      <div class="chart-card">
        <h3>Category % Share by Month</h3>
        <p>สัดส่วน Ticket แต่ละหมวดต่อเดือน (เฉพาะ Network Infra)</p>
        <div class="chart-wrap" style="height:280px">
          <canvas id="chartShare"></canvas>
        </div>
      </div>
    </div>

    <div class="charts-grid g-2">
      <!-- Fiber outage trend -->
      <div class="chart-card">
        <h3>Fiber Outage Trend (Jan–Jun)</h3>
        <p>จำนวนเหตุ Fiber ขาด/Project Broken ทั้งเดือน</p>
        <div class="chart-wrap" style="height:220px">
          <canvas id="chartFiber"></canvas>
        </div>
      </div>
      <!-- OLT trend -->
      <div class="chart-card">
        <h3>OLT / Active GPON Fault Trend</h3>
        <p>จำนวน Ticket OLT รายเดือน — มีเสถียรภาพคงที่ (เฉลี่ย ~30 tickets/เดือน)</p>
        <div class="chart-wrap" style="height:220px">
          <canvas id="chartOLTTrend"></canvas>
        </div>
      </div>
    </div>

  </div>
</div>

<!-- ================================================== OLT ================================================== -->
<div id="tab-olt" class="tab-section">
  <div class="page-header">
    <h1>🔌 OLT Node Analysis (FTTH GPON/XGS-PON)</h1>
    <p>วิเคราะห์ปัญหาอุปกรณ์ชุมสาย OLT (Card / Port / Shelf) — เพื่อวางแผน Uptime & Hardware Replacement เชิงป้องกัน</p>
  </div>
  <div class="main-wrap">
    <div class="kpi-grid kpi-4" style="margin-bottom:24px;">
      <div class="kpi-card"><div class="kpi-label">OLT Total (6M)</div><div class="kpi-value" style="color:var(--red)">{fmt(total_olt)}</div></div>
      <div class="kpi-card"><div class="kpi-label">Card Failure</div><div class="kpi-value" style="color:var(--orange)">{fmt(card_total)}</div><div class="kpi-sub">ชิ้นส่วนการ์ดเสียหาย</div></div>
      <div class="kpi-card"><div class="kpi-label">Port Failure</div><div class="kpi-value" style="color:var(--yellow)">{fmt(port_total)}</div><div class="kpi-sub">PON Port เสียระดับพอร์ต</div></div>
      <div class="kpi-card"><div class="kpi-label">Shelf & Other Failure</div><div class="kpi-value" style="color:var(--cyan)">{fmt(shelf_total + olt_other_total)}</div><div class="kpi-sub">ปัญหาโครงสร้างตู้/พลังงาน</div></div>
    </div>

    <div class="charts-grid g-2">
      <div class="chart-card">
        <h3>OLT Issue Type by Month</h3>
        <p>แยกตามประเภทความเสียหายเชิงโครงสร้างการทำงาน</p>
        <div class="chart-wrap" style="height:280px"><canvas id="chartOLTIssue"></canvas></div>
      </div>
      <div class="chart-card">
        <h3>OLT Faults by Province (Top 15)</h3>
        <p>จังหวัดที่มี OLT fault สูงสุด — เป็นเป้าหมาย Proactive Maintenance Priority</p>
        <div class="chart-wrap" style="height:280px"><canvas id="chartOLTProv"></canvas></div>
      </div>
    </div>

    <div class="charts-grid g-2">
      <div class="chart-card">
        <h3>OLT Faults by Region (6 Regions)</h3>
        <p>สัดส่วน OLT tickets แยกตามภูมิภาคหลัก (BMA สูงสุด)</p>
        <div class="chart-wrap" style="height:220px"><canvas id="chartOLTRegion"></canvas></div>
      </div>
      <div class="chart-card">
        <h3>OLT Fault Growth Trend</h3>
        <p>แนวโน้ม OLT Fault รายเดือน — เพื่อคาดการณ์ปริมาณอะไหล่สำรอง</p>
        <div class="chart-wrap" style="height:220px"><canvas id="chartOLTGrowth"></canvas></div>
      </div>
    </div>

    <div class="insight">
      <strong>🔴 Engineering Insight:</strong> OLT Fault รวม 6 เดือน มีจำนวนต่ำเพียง <strong>{fmt(total_olt)} tickets</strong> (เฉลี่ย ~30 tickets/เดือน) สะท้อนถึงเสถียรภาพระดับสูงของอุปกรณ์ Active Node ในเครือข่าย FTTH โดยปัญหาหลักเป็น <strong>Port Failure</strong> ({fmt(port_total)} tickets) และ <strong>Card Failure</strong> ({fmt(card_total)} tickets) ซึ่งพื้นที่ส่วนใหญ่อยู่ในเขต <strong>BMA ({fmt(119)} tickets)</strong> และ <strong>EEC ({fmt(18)} tickets)</strong>
    </div>
  </div>
</div>

<!-- ================================================== ODN ================================================== -->
<div id="tab-odn" class="tab-section">
  <div class="page-header">
    <h1>🌐 ODN — Optical Distribution Network Analysis</h1>
    <p>L1/L2 Splitter, Drop Wire, Fiber Outage — ข้อมูลสำหรับวางแผนปรับปรุง ODN Infrastructure</p>
  </div>
  <div class="main-wrap">
    <div class="kpi-grid kpi-4" style="margin-bottom:24px;">
      <div class="kpi-card"><div class="kpi-label">Total ODN (L1+L2+DW)</div><div class="kpi-value" style="color:var(--orange)">{fmt(sum(odn_by_month.values()))}</div></div>
      <div class="kpi-card"><div class="kpi-label">L2 Splitter</div><div class="kpi-value" style="color:var(--cyan)">{fmt(total_l2)}</div><div class="kpi-sub">เพิ่มขึ้น Apr–Jun</div></div>
      <div class="kpi-card"><div class="kpi-label">Drop Wire</div><div class="kpi-value" style="color:var(--green)">{fmt(total_drop)}</div><div class="kpi-sub">ส่วนใหญ่สายหน้าบ้าน</div></div>
      <div class="kpi-card"><div class="kpi-label">Fiber Outage</div><div class="kpi-value" style="color:#f472b6">{fmt(total_fiber)}</div><div class="kpi-sub">May สูงสุด 28,122 เคส</div></div>
    </div>

    <div class="charts-grid g-2">
      <div class="chart-card">
        <h3>ODN Category Trend (Jan–Jun)</h3>
        <p>Drop Wire สูงสุดต่อเนื่อง, Fiber Outage พุ่งใน May–Jun</p>
        <div class="chart-wrap" style="height:280px"><canvas id="chartODNTrend"></canvas></div>
      </div>
      <div class="chart-card">
        <h3>L2 Splitter Faults by Province</h3>
        <p>กรุงเทพฯ ครองอันดับ 1 — L2 ต้องขยายและ inspect</p>
        <div class="chart-wrap" style="height:280px"><canvas id="chartL2Prov"></canvas></div>
      </div>
    </div>

    <div class="charts-grid g-2">
      <div class="chart-card">
        <h3>Drop Wire by Province (Top 15)</h3>
        <p>กรุงเทพฯ, ชลบุรี, สมุทรปราการ — เร่ง preventive maintenance Drop Wire</p>
        <div class="chart-wrap" style="height:260px"><canvas id="chartDropProv"></canvas></div>
      </div>
      <div class="chart-card">
        <h3>Fiber Outage by Province</h3>
        <p>กรุงเทพฯ และ นนทบุรี — Project fiber broken สูงผิดปกติ (ring protection?)</p>
        <div class="chart-wrap" style="height:260px"><canvas id="chartFiberProv"></canvas></div>
      </div>
    </div>

    <div class="insight">
      <strong>🟠 Engineering Insight:</strong> Drop Wire มี <strong>{fmt(total_drop)} tickets</strong> — สาเหตุหลักคือสายหน้าบ้านเสื่อมสภาพ ควรเปลี่ยนเป็น <strong>Pre-terminated Flat Drop Cable</strong> และติดตาม SLA ช่างซ่อม | L2 Splitter {fmt(total_l2)} tickets โดยเฉพาะ <strong>ชลบุรี (5,107)</strong> ควรทำ L2 Quality Audit
    </div>

    <!-- L2 Splitter Name (SCAB) Hotspot Table -->
    <div class="table-section">
      <div class="table-toolbar">
        <div class="table-title">🔥 L2 Splitter Name (SCAB) Hotspot — ODN Repeat Fault (>=3 tickets Jan–Jun)</div>
      </div>
      <div class="table-wrap">
        <table>
          <thead><tr>
            <th>L2 Splitter Name (SCAB) & Area</th><th>Total ODN Tickets</th><th>Risk Level</th>
          </tr></thead>
          <tbody>
            {scab_rows_html}
          </tbody>
        </table>
      </div>
    </div>

  </div>
</div>

<!-- ================================================== MODEM ================================================== -->
<div id="tab-modem" class="tab-section">
  <div class="page-header">
    <h1>📦 ONT / Modem / CPE Analysis</h1>
    <p>วิเคราะห์ความถี่ปัญหาแยกตาม Model — เพื่อวางแผน Swap, EOL, Firmware Upgrade</p>
  </div>
  <div class="main-wrap">
    <!-- Modem KPIs -->
    <div class="kpi-grid kpi-5" style="margin-bottom:24px;">
      <div class="kpi-card"><div class="kpi-label">Total CPE Tickets</div><div class="kpi-value" style="color:var(--yellow)">{fmt(total_modem)}</div></div>
      <div class="kpi-card"><div class="kpi-label">T626ProV2 (สูงสุด)</div><div class="kpi-value" style="color:#a78bfa">{fmt(model_totals.get('T626ProV2',0))}</div><div class="kpi-sub">New model แต่ fault สูง</div></div>
      <div class="kpi-card"><div class="kpi-label">GN542VF</div><div class="kpi-value" style="color:var(--cyan)">{fmt(model_totals.get('GN542VF',0))}</div></div>
      <div class="kpi-card"><div class="kpi-label">ST-244F</div><div class="kpi-value" style="color:var(--green)">{fmt(model_totals.get('ST-244F',0))}</div></div>
      <div class="kpi-card"><div class="kpi-label">HG8247 (Legacy)</div><div class="kpi-value" style="color:var(--red)">{fmt(model_totals.get('HG8247',0))}</div><div class="kpi-sub">เก่า — ควรเร่ง Swap</div></div>
    </div>

    <div class="charts-grid g-2">
      <div class="chart-card">
        <h3>CPE Model Fault Trend (Top 10 Models)</h3>
        <p>แนวโน้มรายเดือนแต่ละ Model — T626ProV2 สูงสุดทุกเดือน</p>
        <div class="chart-wrap" style="height:300px"><canvas id="chartModemTrend"></canvas></div>
      </div>
      <div class="chart-card">
        <h3>CPE Model Total Fault (6M)</h3>
        <p>รวม 6 เดือน แยก Model — Unknown/Other ยังมีจำนวนมาก ควรปรับ Classification</p>
        <div class="chart-wrap" style="height:300px"><canvas id="chartModemTotal"></canvas></div>
      </div>
    </div>

    <div class="charts-grid g-2">
      <div class="chart-card">
        <h3>CPE Fault by Province (Top 15)</h3>
        <p>กรุงเทพฯ ครอง 1 — ควรทำ Predictive Swap ก่อน</p>
        <div class="chart-wrap" style="height:260px"><canvas id="chartModemProv"></canvas></div>
      </div>
      <div class="chart-card">
        <h3>Legacy vs New Model Mix</h3>
        <p>เปรียบเทียบอุปกรณ์ Legacy (HG8247, F668, HG8122) vs รุ่นใหม่ (T626ProV2, GN542VF)</p>
        <div class="chart-wrap" style="height:260px"><canvas id="chartModemMix"></canvas></div>
      </div>
    </div>

    <div class="insight">
      <strong>🟡 Engineering Insight:</strong> <strong>T626ProV2 ({fmt(model_totals.get('T626ProV2',0))} tickets)</strong> เป็น Model ใหม่แต่ fault สูงสุด — ควรตรวจสอบ Firmware และ Quality ก่อนขยาย deployment | <strong>HG8247 ({fmt(model_totals.get('HG8247',0))})</strong> เป็น Legacy ควรเร่ง EOL Swap | <strong>F668 ({fmt(model_totals.get('F668',0))})</strong> แนวโน้มเพิ่มขึ้นทุกเดือน
    </div>

    <!-- Modem Table -->
    <div class="table-section">
      <div class="table-toolbar">
        <div class="table-title">CPE Model Fault Summary (6 Months)</div>
      </div>
      <div class="table-wrap">
        <table>
          <thead><tr>
            <th>Model</th>
            {modem_month_headers}
            <th>Total</th><th>Action</th>
          </tr></thead>
          <tbody>
            {modem_rows_html}
          </tbody>
        </table>
      </div>
    </div>

  </div>
</div>

<!-- ================================================== HOTSPOT ================================================== -->
<div id="tab-hotspot" class="tab-section">
  <div class="page-header">
    <h1>🔥 Infrastructure Fault Hotspots</h1>
    <p>OLT Parent Node (NN_ID) และ L2 Splitter Name (SCAB) ที่มีการแจ้งซ่อมซ้ำสูงสุด — ลำดับความสำคัญสำหรับ Field Inspection & Modernization</p>
  </div>
  <div class="main-wrap">
    <div class="charts-grid g-2">
      <div class="chart-card">
        <h3>Top 20 OLT Parent Node (NN_ID) — Hotspot (6M)</h3>
        <p>OLT Parent Node ที่มีปัญหาสะสมมากสุด — ควรเร่ง Site Audit</p>
        <div class="chart-wrap" style="height:340px"><canvas id="chartNNID"></canvas></div>
      </div>
      <div class="chart-card">
        <h3>Top OLT Fault Province</h3>
        <p>กรุงเทพ/ชลบุรี — OLT fault density สูง</p>
        <div class="chart-wrap" style="height:340px"><canvas id="chartOLTProvHS"></canvas></div>
      </div>
    </div>

    <!-- OLT Parent Node Table -->
    <div class="table-section">
      <div class="table-toolbar">
        <div class="table-title">🔥 Top 20 OLT Parent Node (NN_ID) — Infra Fault Cluster (OLT + L2 + Drop + Fiber)</div>
        <input class="search-input" id="search-nn" type="text" placeholder="🔍 ค้นหา OLT Parent Node...">
      </div>
      <div class="table-wrap">
        <table id="tbl-nn">
          <thead><tr>
            <th onclick="sortNN(0)">Rank</th>
            <th onclick="sortNN(1)">OLT Parent Node (NN_ID) & Area</th>
            <th onclick="sortNN(2)">Total Infra Tickets</th>
            <th>Risk</th><th>Recommended Action</th>
          </tr></thead>
          <tbody id="tbody-nn"></tbody>
        </table>
      </div>
    </div>

  </div>
</div>

<!-- ================================================== PLANNING ================================================== -->
<div id="tab-planning" class="tab-section">
  <div class="page-header">
    <h1>🗺️ Network Engineering Planning Recommendations</h1>
    <p>สรุปแผนงาน Network Modernization จากการวิเคราะห์ Fault Ticket 6 เดือน (ม.ค.–มิ.ย. 2026)</p>
  </div>
  <div class="main-wrap">

    <div class="planning-card">
      <h3>🔴 P1 — Critical Actions (ดำเนินการทันที)</h3>
      <div class="plan-item">
        <div class="plan-prio p1">P1</div>
        <div>
          <div class="plan-title">OLT Proactive Maintenance Program — BMA / EEC</div>
          <div class="plan-desc">OLT Fault รวมมีจำนวนค่อนข้างต่ำ ({fmt(total_olt)} tickets ใน 6 เดือน) สะท้อนความมั่นคงของโครงข่าย FTTH OLT โดยเกือบทั้งหมดกระจุกตัวอยู่ในพื้นที่กรุงเทพฯ (BMA: {fmt(119)} tickets) แนะนำให้ทำ Proactive Port/Card Audit ในพื้นที่ BMA, EEC ({fmt(18)} tickets) และ Northeast ({fmt(17)} tickets) เพื่อรักษาระดับ Uptime</div>
        </div>
      </div>
      <div class="plan-item">
        <div class="plan-prio p1">P1</div>
        <div>
          <div class="plan-title">OLT Parent Node (NN_ID) Hotspot Emergency Audit</div>
          <div class="plan-desc">200402-001 (2,609 tickets), 103902-001 (1,260), 100502-001 (1,017) — ต้องส่งทีม Field Inspection เพื่อตรวจสภาพ OLT, Splitter, และ Drop Wire ใน Cluster เหล่านี้โดยเร่งด่วน</div>
        </div>
      </div>
      <div class="plan-item">
        <div class="plan-prio p1">P1</div>
        <div>
          <div class="plan-title">Fiber Project Protection Review — กรุงเทพฯ / นนทบุรี</div>
          <div class="plan-desc">Fiber Outage สูงผิดปกติ: กรุงเทพฯ 26,787 tickets, นนทบุรี 9,866, ปทุมธานี 8,444 — ต้องทบทวน Ring Protection และ Route Diversity สำหรับ Backbone Fiber</div>
        </div>
      </div>
    </div>

    <div class="planning-card" style="background:linear-gradient(135deg,rgba(245,158,11,.1) 0%,rgba(249,115,22,.05) 100%);border-color:rgba(245,158,11,.3);">
      <h3 style="color:var(--yellow)">🟡 P2 — Short-term Actions (ภายใน 3 เดือน)</h3>
      <div class="plan-item">
        <div class="plan-prio p2">P2</div>
        <div>
          <div class="plan-title">OLT XGS-PON Expansion Planning</div>
          <div class="plan-desc">สำหรับ OLT Port/Card Failure ที่เกิดขึ้น ({fmt(total_olt)} tickets) แนะนำให้ทำการซ่อมบำรุงเชิงรุกและพิจารณารวมแผนการปรับเปลี่ยนเป็น XGS-PON Card เมื่อต้องการขยายแบนด์วิดท์ทดแทนการซ่อมบอร์ดเดิม</div>
        </div>
      </div>
      <div class="plan-item">
        <div class="plan-prio p2">P2</div>
        <div>
          <div class="plan-title">L2 Splitter Quality Audit — ชลบุรี (5,107) / สมุทรปราการ (2,554)</div>
          <div class="plan-desc">L2 Fault ใน May–Jun พุ่งสูงถึง 12,248 tickets — ทำ L2 Splitter Inspection เพื่อหาว่า Closure เสื่อม, Connector dirty, หรือต้องเปลี่ยน Splitter ทั้งตัว</div>
        </div>
      </div>
      <div class="plan-item">
        <div class="plan-prio p2">P2</div>
        <div>
          <div class="plan-title">Drop Wire Preventive Replacement Program</div>
          <div class="plan-desc">Drop Wire สูงสุด {fmt(total_drop)} tickets — ในพื้นที่ <b>{resolve_scab('200402010000')}</b> (1,029 tickets) ต้องทำ Proactive Drop Wire Replacement โดยใช้ Flat Drop Cable แทนการซ่อมซ้ำ</div>
        </div>
      </div>
      <div class="plan-item">
        <div class="plan-prio p2">P2</div>
        <div>
          <div class="plan-title">HG8247 / HG8122 / F668 EOL Swap Program</div>
          <div class="plan-desc">HG8247: {fmt(model_totals.get('HG8247',0))} tickets, F668: {fmt(model_totals.get('F668',0))} tickets — รุ่น Legacy ที่ fault สม่ำเสมอทุกเดือน ควรทำ Mass Swap แทนที่ด้วย T626ProV2 หรือ GN542VF ที่ยังใหม่กว่า</div>
        </div>
      </div>
    </div>

    <div class="planning-card" style="background:linear-gradient(135deg,rgba(16,185,129,.1) 0%,rgba(20,184,166,.05) 100%);border-color:rgba(16,185,129,.3);">
      <h3 style="color:var(--green)">🟢 P3 — Strategic / Long-term (3–12 เดือน)</h3>
      <div class="plan-item">
        <div class="plan-prio p3">P3</div>
        <div>
          <div class="plan-title">T626ProV2 Firmware/Quality Review</div>
          <div class="plan-desc">T626ProV2 เป็น Model ใหม่แต่ fault สูงสุด {fmt(model_totals.get('T626ProV2',0))} tickets — ต้องทำ Root Cause Analysis ว่าเป็น Firmware Bug, Power Issue, หรือ Hardware Defect ก่อนขยาย Deployment เพิ่ม</div>
        </div>
      </div>
      <div class="plan-item">
        <div class="plan-prio p3">P3</div>
        <div>
          <div class="plan-title">Predictive Maintenance System — OLT Parent Node Clustering</div>
          <div class="plan-desc">ใช้ข้อมูล OLT Parent Node (NN_ID) Hotspot เพื่อสร้าง Predictive Maintenance Model — OLT Parent Node ที่ fault สะสม > 500 tickets ควรได้รับ Preventive Visit แทนการรอ Report Fault</div>
        </div>
      </div>
      <div class="plan-item">
        <div class="plan-prio p3">P3</div>
        <div>
          <div class="plan-title">ODN Full Modernization — High-density Urban Areas</div>
          <div class="plan-desc">กรุงเทพฯ มี L2 (13,619) + Drop (31,855) + Fiber (26,787) = 72,261 ODN tickets ใน 6 เดือน — พิจารณา Rearchitect ODN เป็น Centralized Splitter + Pre-terminated Drop Cable เพื่อลด MTTR และ Repeat Fault</div>
        </div>
      </div>
      <div class="plan-item">
        <div class="plan-prio p3">P3</div>
        <div>
          <div class="plan-title">Core Network / Backbone OPEX Reduction</div>
          <div class="plan-desc">Core/Backbone Fault {21.5}% ของ Ticket ทั้งหมด — วิเคราะห์ว่าเกิดจาก Planned Maintenance หรือ Network Instability แล้วปรับ Change Management Process</div>
        </div>
      </div>
    </div>

    <!-- Summary Table -->
    <div class="table-section">
      <div class="table-toolbar">
        <div class="table-title">📋 Network Engineering KPI Summary (6M Average)</div>
      </div>
      <div class="table-wrap">
        <table>
          <thead><tr><th>Metric</th><th>Value</th><th>Trend</th><th>Benchmark Target</th><th>Status</th></tr></thead>
          <tbody>
            <tr><td>OLT Fault Rate</td><td style="color:var(--red)">{pct(total_olt,total_tickets)}%</td><td class="trend-up">▲ +93% (6M)</td><td>&lt;0.20%</td><td><span class="badge badge-red">CRITICAL</span></td></tr>
            <tr><td>L2 Splitter Fault Rate</td><td style="color:var(--cyan)">{pct(total_l2,total_tickets)}%</td><td class="trend-up">▲ สูงขึ้น Apr–Jun</td><td>&lt;3.00%</td><td><span class="badge badge-yellow">HIGH</span></td></tr>
            <tr><td>Drop Wire Fault Rate</td><td style="color:var(--green)">{pct(total_drop,total_tickets)}%</td><td>→ Stable ~12%</td><td>&lt;10%</td><td><span class="badge badge-orange">ABOVE TARGET</span></td></tr>
            <tr><td>Fiber Outage Rate</td><td style="color:var(--pink)">{pct(total_fiber,total_tickets)}%</td><td class="trend-up">▲ May 9.08%</td><td>&lt;5%</td><td><span class="badge badge-red">CRITICAL</span></td></tr>
            <tr><td>CPE Fault Rate</td><td style="color:var(--yellow)">{pct(total_modem,total_tickets)}%</td><td class="trend-dn">▼ ลดลงจาก 26.86%</td><td>&lt;20%</td><td><span class="badge badge-yellow">MONITOR</span></td></tr>
            <tr><td>Top OLT Parent Node Fault (200402-001)</td><td style="color:var(--red)">2,657 tickets</td><td class="trend-up">▲ Critical Cluster</td><td>&lt;200</td><td><span class="badge badge-red">ACTION NOW</span></td></tr>
          </tbody>
        </table>
      </div>
    </div>

  </div>
</div>

<script>
// ── DATA & COLORS ─────────────────────────────────────────────
const MONTHS = {json.dumps(months)};
const COLORS = ['#6366f1','#10b981','#f59e0b','#ef4444','#3b82f6','#ec4899','#14b8a6','#f97316','#a78bfa','#84cc16'];

// Canonical colors for each network layer to ensure strict consistency across all charts
const CAT_COLORS = {{
  'OLT / Active Node': '#ef4444',             // Red
  'L1 Splitter': '#6366f1',                   // Indigo
  'L2 Splitter': '#22d3ee',                   // Cyan
  'Drop Wire / ODN Last-Mile': '#10b981',     // Green
  'Fiber Outage (Project/Broken)': '#ec4899', // Pink
  'ONT / Modem / CPE': '#f59e0b',             // Amber/Yellow-Orange
  'Core / Backbone Network': '#a78bfa',       // Purple
  'No Fault / Customer Env': '#64748b'        // Slate
}};

function getCatColor(catName) {{
  const c = String(catName).toUpperCase();
  if (c.includes('OLT') || c.includes('NODE')) return CAT_COLORS['OLT / Active Node'];
  if (c.includes('L1')) return CAT_COLORS['L1 Splitter'];
  if (c.includes('L2')) return CAT_COLORS['L2 Splitter'];
  if (c.includes('DROP')) return CAT_COLORS['Drop Wire / ODN Last-Mile'];
  if (c.includes('FIBER')) return CAT_COLORS['Fiber Outage (Project/Broken)'];
  if (c.includes('MODEM') || c.includes('CPE') || c.includes('ONT')) return CAT_COLORS['ONT / Modem / CPE'];
  if (c.includes('CORE') || c.includes('BACKBONE')) return CAT_COLORS['Core / Backbone Network'];
  return '#64748b';
}}

function makeChart(id, cfg) {{
  const ctx = document.getElementById(id);
  if (!ctx) return;
  return new Chart(ctx, cfg);
}}

// Overview: Volume
makeChart('chartVolume', {{
  type: 'bar',
  data: {{
    labels: MONTHS,
    datasets: [
      {{ label: 'OLT/Node', data: {js_arr(olt_by_month)}, backgroundColor: getCatColor('OLT') + 'cc', stack: 'a' }},
      {{ label: 'L2 Splitter', data: {js_arr(l2_by_month)}, backgroundColor: getCatColor('L2') + 'cc', stack: 'a' }},
      {{ label: 'Drop Wire', data: {js_arr(drop_by_month)}, backgroundColor: getCatColor('Drop') + 'cc', stack: 'a' }},
      {{ label: 'Fiber Outage', data: {js_arr(fiber_by_month)}, backgroundColor: getCatColor('Fiber') + 'cc', stack: 'a' }},
      {{ label: 'Modem/CPE', data: {js_arr(modem_by_month)}, backgroundColor: getCatColor('CPE') + 'cc', stack: 'a' }},
    ]
  }},
  options: {{ responsive:true, maintainAspectRatio:false, plugins:{{ legend:{{ labels:{{ color:'#94a3b8', font:{{ size:11 }} }} }} }}, scales:{{ x:{{ stacked:true, ticks:{{ color:'#64748b' }}, grid:{{ color:'#1e293b' }} }}, y:{{ stacked:true, ticks:{{ color:'#64748b' }}, grid:{{ color:'#1e293b' }} }} }} }}
}});

// Overview: Share %
const shareCats = ['OLT / Active Node','L2 Splitter','Drop Wire / ODN Last-Mile','Fiber Outage (Project/Broken)','ONT / Modem / CPE','Core / Backbone Network'];
const sharePct = {json.dumps(D['category_pct_by_month'])};
makeChart('chartShare', {{
  type: 'line',
  data: {{
    labels: MONTHS,
    datasets: shareCats.map((c) => {{
      const color = getCatColor(c);
      return {{
        label: c.replace(' / ODN Last-Mile','').replace(' / Active Node',''),
        data: MONTHS.map(m => sharePct[c]?.[m] || 0),
        borderColor: color,
        backgroundColor: color + '22',
        tension: 0.4,
        fill: false,
        pointRadius: 5
      }};
    }})
  }},
  options: {{ responsive:true, maintainAspectRatio:false, plugins:{{ legend:{{ labels:{{ color:'#94a3b8', font:{{ size:10 }} }} }} }}, scales:{{ x:{{ ticks:{{ color:'#64748b' }}, grid:{{ color:'#1e293b' }} }}, y:{{ ticks:{{ color:'#64748b' }}, grid:{{ color:'#1e293b' }}, title:{{ display:true, text:'%', color:'#64748b' }} }} }} }}
}});

// Fiber trend
makeChart('chartFiber', {{
  type: 'line',
  data: {{ labels: MONTHS, datasets: [{{ label:'Fiber Outage', data: {js_arr(fiber_by_month)}, borderColor: getCatColor('Fiber'), backgroundColor: getCatColor('Fiber') + '22', tension:0.4, fill:true, pointRadius:6 }}] }},
  options: {{ responsive:true, maintainAspectRatio:false, plugins:{{ legend:{{ labels:{{ color:'#94a3b8' }} }} }}, scales:{{ x:{{ ticks:{{ color:'#64748b' }}, grid:{{ color:'#1e293b' }} }}, y:{{ ticks:{{ color:'#64748b' }}, grid:{{ color:'#1e293b' }} }} }} }}
}});

// OLT Trend
makeChart('chartOLTTrend', {{
  type: 'line',
  data: {{ labels: MONTHS, datasets: [{{ label:'OLT Fault', data: {js_arr(olt_by_month)}, borderColor: getCatColor('OLT'), backgroundColor: getCatColor('OLT') + '22', tension:0.4, fill:true, pointRadius:6 }}] }},
  options: {{ responsive:true, maintainAspectRatio:false, plugins:{{ legend:{{ labels:{{ color:'#94a3b8' }} }} }}, scales:{{ x:{{ ticks:{{ color:'#64748b' }}, grid:{{ color:'#1e293b' }} }}, y:{{ ticks:{{ color:'#64748b' }}, grid:{{ color:'#1e293b' }} }} }} }}
}});

// OLT Issue by Month
const oltIssue = {json.dumps(D['olt_issue_by_month'])};
const oltIssueKeys = {json.dumps(olt_issue_keys)};
makeChart('chartOLTIssue', {{
  type: 'bar',
  data: {{
    labels: MONTHS,
    datasets: oltIssueKeys.map((k,i) => ({{
      label: k, data: MONTHS.map(m => oltIssue[k]?.[m] || 0),
      backgroundColor: {json.dumps(OLT_COLORS)}[i % 7]+'cc', stack: 'a'
    }}))
  }},
  options: {{ responsive:true, maintainAspectRatio:false, plugins:{{ legend:{{ labels:{{ color:'#94a3b8', font:{{ size:10 }} }} }} }}, scales:{{ x:{{ stacked:true, ticks:{{ color:'#64748b' }}, grid:{{ color:'#1e293b' }} }}, y:{{ stacked:true, ticks:{{ color:'#64748b' }}, grid:{{ color:'#1e293b' }} }} }} }}
}});

// OLT Province
makeChart('chartOLTProv', {{
  type: 'bar',
  data: {{ labels: {json.dumps(olt_prov_labels)}, datasets: [{{ label:'OLT Tickets', data: {json.dumps(olt_prov_vals)}, backgroundColor: getCatColor('OLT') + 'b3', borderRadius:4 }}] }},
  options: {{ responsive:true, maintainAspectRatio:false, indexAxis:'y', plugins:{{ legend:{{ display:false }} }}, scales:{{ x:{{ ticks:{{ color:'#64748b' }}, grid:{{ color:'#1e293b' }} }}, y:{{ ticks:{{ color:'#94a3b8', font:{{ size:10 }} }}, grid:{{ display:false }} }} }} }}
}});

// OLT Region (Doughnut)
makeChart('chartOLTRegion', {{
  type: 'doughnut',
  data: {{ labels: {json.dumps(region_labels)}, datasets: [{{ data: {json.dumps(region_values)}, backgroundColor: COLORS.slice(0,{len(region_labels)}), borderWidth:0 }}] }},
  options: {{ responsive:true, maintainAspectRatio:false, plugins:{{ legend:{{ labels:{{ color:'#94a3b8', font:{{ size:11 }} }} }} }} }}
}});

// OLT Growth
makeChart('chartOLTGrowth', {{
  type: 'bar',
  data: {{ labels: MONTHS, datasets: [{{ label:'OLT Tickets', data: {js_arr(olt_by_month)}, backgroundColor: MONTHS.map((_,i)=> i>=4 ? getCatColor('OLT') + 'cc' : '#6366f1cc'), borderRadius:4 }}] }},
  options: {{ responsive:true, maintainAspectRatio:false, plugins:{{ legend:{{ display:false }} }}, scales:{{ x:{{ ticks:{{ color:'#64748b' }}, grid:{{ display:false }} }}, y:{{ ticks:{{ color:'#64748b' }}, grid:{{ color:'#1e293b' }} }} }} }}
}});

// ODN Trend
const odnCat = {json.dumps(D['odn_cat_by_month'])};
makeChart('chartODNTrend', {{
  type: 'line',
  data: {{
    labels: MONTHS,
    datasets: [
      {{ label:'Drop Wire', data: MONTHS.map(m=>odnCat['Drop Wire / ODN Last-Mile']?.[m]||0), borderColor: getCatColor('Drop Wire'), backgroundColor: getCatColor('Drop Wire') + '22', tension:0.4, fill:true }},
      {{ label:'Fiber Outage', data: MONTHS.map(m=>odnCat['Fiber Outage (Project/Broken)']?.[m]||0), borderColor: getCatColor('Fiber Outage'), backgroundColor: getCatColor('Fiber Outage') + '22', tension:0.4, fill:true }},
      {{ label:'L2 Splitter', data: MONTHS.map(m=>odnCat['L2 Splitter']?.[m]||0), borderColor: getCatColor('L2 Splitter'), backgroundColor: getCatColor('L2 Splitter') + '22', tension:0.4, fill:true }},
    ]
  }},
  options: {{ responsive:true, maintainAspectRatio:false, plugins:{{ legend:{{ labels:{{ color:'#94a3b8' }} }} }}, scales:{{ x:{{ ticks:{{ color:'#64748b' }}, grid:{{ color:'#1e293b' }} }}, y:{{ ticks:{{ color:'#64748b' }}, grid:{{ color:'#1e293b' }} }} }} }}
}});

// L2 Province
makeChart('chartL2Prov', {{
  type: 'bar',
  data: {{ labels: {json.dumps(l2_prov_labels)}, datasets: [{{ label:'L2 Tickets', data: {json.dumps(l2_prov_vals)}, backgroundColor: getCatColor('L2 Splitter') + 'b3', borderRadius:4 }}] }},
  options: {{ responsive:true, maintainAspectRatio:false, indexAxis:'y', plugins:{{ legend:{{ display:false }} }}, scales:{{ x:{{ ticks:{{ color:'#64748b' }}, grid:{{ color:'#1e293b' }} }}, y:{{ ticks:{{ color:'#94a3b8', font:{{ size:10 }} }}, grid:{{ display:false }} }} }} }}
}});

// Drop Wire Province
makeChart('chartDropProv', {{
  type: 'bar',
  data: {{ labels: {json.dumps(drop_prov_labels)}, datasets: [{{ label:'Drop Wire', data: {json.dumps(drop_prov_vals)}, backgroundColor: getCatColor('Drop Wire') + 'b3', borderRadius:4 }}] }},
  options: {{ responsive:true, maintainAspectRatio:false, indexAxis:'y', plugins:{{ legend:{{ display:false }} }}, scales:{{ x:{{ ticks:{{ color:'#64748b' }}, grid:{{ color:'#1e293b' }} }}, y:{{ ticks:{{ color:'#94a3b8', font:{{ size:10 }} }}, grid:{{ display:false }} }} }} }}
}});

// Fiber Outage Province
makeChart('chartFiberProv', {{
  type: 'bar',
  data: {{ labels: {json.dumps(fiber_prov_labels)}, datasets: [{{ label:'Fiber Outage', data: {json.dumps(fiber_prov_vals)}, backgroundColor: getCatColor('Fiber Outage') + 'b3', borderRadius:4 }}] }},
  options: {{ responsive:true, maintainAspectRatio:false, indexAxis:'y', plugins:{{ legend:{{ display:false }} }}, scales:{{ x:{{ ticks:{{ color:'#64748b' }}, grid:{{ color:'#1e293b' }} }}, y:{{ ticks:{{ color:'#94a3b8', font:{{ size:10 }} }}, grid:{{ display:false }} }} }} }}
}});

// Modem Trend (line)
const modemModels = {json.dumps(D['modem_model_by_month'])};
const topModels = {json.dumps(modem_top_models)};
makeChart('chartModemTrend', {{
  type: 'line',
  data: {{
    labels: MONTHS,
    datasets: topModels.map((m,i) => ({{
      label: m, data: MONTHS.map(mo => modemModels[m]?.[mo] || 0),
      borderColor: COLORS[i], backgroundColor: COLORS[i]+'22', tension:0.4, pointRadius:4
    }}))
  }},
  options: {{ responsive:true, maintainAspectRatio:false, plugins:{{ legend:{{ labels:{{ color:'#94a3b8', font:{{ size:10 }} }} }} }}, scales:{{ x:{{ ticks:{{ color:'#64748b' }}, grid:{{ color:'#1e293b' }} }}, y:{{ ticks:{{ color:'#64748b' }}, grid:{{ color:'#1e293b' }} }} }} }}
}});

// Modem Total (bar)
const modemTotals = {json.dumps({k:v for k,v in model_totals_sorted.items() if k != 'Unknown/Other'})};
const modemLabels = Object.keys(modemTotals);
const modemVals = Object.values(modemTotals);
makeChart('chartModemTotal', {{
  type: 'bar',
  data: {{ labels: modemLabels, datasets: [{{ label:'Total Fault', data: modemVals, backgroundColor: modemLabels.map((_,i)=>COLORS[i%10]+'cc'), borderRadius:4 }}] }},
  options: {{ responsive:true, maintainAspectRatio:false, plugins:{{ legend:{{ display:false }} }}, scales:{{ x:{{ ticks:{{ color:'#64748b', font:{{ size:9 }} }}, grid:{{ display:false }} }}, y:{{ ticks:{{ color:'#64748b' }}, grid:{{ color:'#1e293b' }} }} }} }}
}});

// Modem Province
const modemProv = {json.dumps(D['modem_province'])};
const mpLabels = Object.keys(modemProv).slice(0,15);
const mpVals = mpLabels.map(k=>modemProv[k]);
makeChart('chartModemProv', {{
  type: 'bar',
  data: {{ labels: mpLabels, datasets: [{{ label:'CPE Tickets', data: mpVals, backgroundColor: getCatColor('Modem') + 'b3', borderRadius:4 }}] }},
  options: {{ responsive:true, maintainAspectRatio:false, indexAxis:'y', plugins:{{ legend:{{ display:false }} }}, scales:{{ x:{{ ticks:{{ color:'#64748b' }}, grid:{{ color:'#1e293b' }} }}, y:{{ ticks:{{ color:'#94a3b8', font:{{ size:10 }} }}, grid:{{ display:false }} }} }} }}
}});

// Modem Legacy vs New
const legacyTotal = {sum(model_totals.get(m,0) for m in ['HG8247','HG8122','F668','F688','AN5506','GN2000'])};
const newTotal = {sum(model_totals.get(m,0) for m in ['T626ProV2','T626Pro','T625Pro','T623L','GN542VF','Skyworth','Gigatex'])};
const otherTotal = {model_totals.get('Unknown/Other',0)};
makeChart('chartModemMix', {{
  type: 'doughnut',
  data: {{
    labels: ['Legacy (HG8247/F668/etc)', 'Current Gen (T626ProV2/GN542VF)', 'Unknown/Other'],
    datasets: [{{ data: [legacyTotal, newTotal, otherTotal], backgroundColor: ['#ef4444cc','#10b981cc','#64748bcc'], borderWidth: 0 }}]
  }},
  options: {{ responsive:true, maintainAspectRatio:false, plugins:{{ legend:{{ labels:{{ color:'#94a3b8', font:{{ size:11 }} }} }} }} }}
}});

// NN_ID Hotspot Chart
makeChart('chartNNID', {{
  type: 'bar',
  data: {{ labels: {json.dumps(nn_labels)}, datasets: [{{ label:'Infra Tickets', data: {json.dumps(nn_values)}, backgroundColor: {json.dumps(nn_values)}.map(v=>v>=2000?'#ef4444cc':v>=1000?'#f97316cc':'#6366f1cc'), borderRadius:4 }}] }},
  options: {{ responsive:true, maintainAspectRatio:false, indexAxis:'y', plugins:{{ legend:{{ display:false }} }}, scales:{{ x:{{ ticks:{{ color:'#64748b' }}, grid:{{ color:'#1e293b' }} }}, y:{{ ticks:{{ color:'#94a3b8', font:{{ size:10 }} }}, grid:{{ display:false }} }} }} }}
}});

// OLT Province for Hotspot tab
makeChart('chartOLTProvHS', {{
  type: 'bar',
  data: {{ labels: {json.dumps(olt_prov_labels)}, datasets: [{{ label:'OLT Fault', data: {json.dumps(olt_prov_vals)}, backgroundColor: getCatColor('OLT') + 'b3', borderRadius:4 }}] }},
  options: {{ responsive:true, maintainAspectRatio:false, indexAxis:'y', plugins:{{ legend:{{ display:false }} }}, scales:{{ x:{{ ticks:{{ color:'#64748b' }}, grid:{{ color:'#1e293b' }} }}, y:{{ ticks:{{ color:'#94a3b8', font:{{ size:10 }} }}, grid:{{ display:false }} }} }} }}
}});

// ── OLT Parent Node (NN_ID) Table ─────────────────────────────
const NN_DATA = {json.dumps(nn_items)}.map(([id,v,area],i)=>([i+1, id, v, area]));
let nnSorted = [...NN_DATA];
function renderNN(data) {{
  const tbody = document.getElementById('tbody-nn');
  tbody.innerHTML = data.map(([rank,id,cnt,area])=>`<tr>
    <td style="color:var(--muted)">${{rank}}</td>
    <td><b style="color:var(--accent)">${{id}}</b> <span style="color:var(--muted);font-size:.78rem">(${{area}})</span></td>
    <td style="color:var(--orange);font-weight:700">${{cnt.toLocaleString()}}</td>
    <td><span class="badge ${{cnt>=2000?'badge-red':cnt>=1000?'badge-yellow':'badge-blue'}}">${{cnt>=2000?'CRITICAL':cnt>=1000?'HIGH':'MEDIUM'}}</span></td>
    <td style="color:var(--muted);font-size:.78rem">${{cnt>=2000?'🚨 Emergency Audit':cnt>=1000?'⚠️ Site Inspection':'📋 Schedule Visit'}}</td>
  </tr>`).join('');
}}
renderNN(NN_DATA);
document.getElementById('search-nn').addEventListener('input', function() {{
  const q = this.value.toLowerCase();
  renderNN(NN_DATA.filter(r => r[1].toLowerCase().includes(q) || r[3].toLowerCase().includes(q)));
}});
function sortNN(col) {{
  nnSorted.sort((a,b) => col===2 ? b[col]-a[col] : String(a[col]).localeCompare(String(b[col])));
  renderNN(nnSorted);
}}

// Tab switching
function showTab(name, el) {{
  document.querySelectorAll('.tab-section').forEach(t=>t.classList.remove('active'));
  document.querySelectorAll('.nav-tab').forEach(t=>t.classList.remove('active'));
  document.getElementById('tab-'+name).classList.add('active');
  el.classList.add('active');
}}
</script>
</body>
</html>"""

out_paths = [
    '/Users/bbae/GPTCodex/fault-ticket/index.html',
    '/Users/bbae/GPTCodex/fault-ticket/fault_ticket_network_dashboard.html',
    '/Users/bbae/GPTCodex/fault_ticket_network_dashboard.html',
    '/Users/bbae/CLI-GIT/fault-ticket/index.html',
    '/Users/bbae/CLI-GIT/fault_ticket_network_dashboard.html'
]
import os
for path in out_paths:
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w', encoding='utf-8') as f:
            f.write(HTML)
        print(f"Dashboard saved: {path}")
    except Exception as e:
        print(f"Failed to save {path}: {e}")
print("DONE ✅")
