#!/usr/bin/env python3
"""
===============================================================
  Fault Ticket Network Engineering Analysis
  Focus: OLT / ODN / Modem (CPE/ONT)
  Purpose: Planning – Modernize, Upgrade, Replace
  Scope: All monthly files (Jan–Jun 2026)
===============================================================
"""
import pandas as pd
import numpy as np
import json
import os
from datetime import datetime

# ── File mapping ────────────────────────────────────────────
FILES = {
    'Jan-26': '/Users/bbae/GPTCodex/fault-ticket/Ticket_0126.txt',
    'Feb-26': '/Users/bbae/GPTCodex/fault-ticket/Ticket_0226.txt',
    'Mar-26': '/Users/bbae/GPTCodex/fault-ticket/Ticket_0326.txt',
    'Apr-26': '/Users/bbae/GPTCodex/fault-ticket/Ticket_0426.txt',
    'May-26': '/Users/bbae/GPTCodex/fault-ticket/DATA_FAULT_CLOSED_202605.txt',
    'Jun-26': '/Users/bbae/GPTCodex/fault-ticket/Ticket_0626.txt',
}

USE_COLS = [
    'FAULT_TICKET_SCAB', 'FAULT_OPEN_DATETIME', 'FAULT_COMPLETE_DATETIME',
    'FAULT_FAULT_TYPE_DESC',
    'FAULT_DISPO_DESC_1', 'FAULT_CAUSE_DESC_1',
    'FAULT_DISPO_DESC_1_MST', 'FAULT_CAUSE_DESC_1_MST',
    'FAULT_AM_NODE', 'FAULT_NN_ID', 'FAULT_MICRO_ID',
    'FAULT_SR_RESOLUTION',
    'SCAB_PROVINCE_T', 'SCAB_DISTRICT_T', 'SCAB_PROVINCE_E',
    'SCAB_OM_ROM', 'SCAB_OM_ROM_ABB',
    'FAULT_CLASS_OF_SERVICE',
]

def classify(dispo):
    d = str(dispo).upper()
    raw = str(dispo)
    if any(k in d for k in ['OLT', 'AM NODE', 'OLT CARD', 'OLT PORT', 'OLT SHELF', 'DSLAM']):
        return 'OLT / Active Node'
    elif any(k in d for k in ['SPLITTER L1', 'SPLITTER_L1']):
        return 'L1 Splitter'
    elif any(k in d for k in ['SPLITTER L2', 'SPLITTER_L2', 'SC-APC ที่ L2', 'COUPLER ที่ L2',
                               'สายสำเร็จSC-APC ที่ L2']):
        return 'L2 Splitter'
    elif 'สายสำเร็จ' in raw and 'L2' in d:
        return 'L2 Splitter'
    elif any(k in d for k in ['DROP WIRE', 'DROPWIRE', 'SLEEVE FIBER', 'JUMPER', 'PIGTAIL',
                               'PATCH CORD', 'PATCHCORD', 'ODF', 'F-CONNECTOR', 'RG6',
                               'SC-APC ที่ L3']) or 'สายภายในลูกค้า' in raw:
        return 'Drop Wire / ODN Last-Mile'
    elif any(k in d for k in ['GIGATEX', 'WIFI', 'MODEM', 'ADAPTOR', 'TRUEID', 'CPE', 'ONT',
                               'CUSTOMER EQUIPMENT', 'CHANGE POWER', 'SMART TV', 'HYBRID BOX',
                               'BOX', 'DECODER', 'CHANNEL', 'ST-244F', 'GN542VF', 'F688',
                               '8247W', 'HG8247', 'F668', 'T628', 'T626', 'T623', 'T625',
                               'HPH07', 'SKYWORTH', 'ZTE ZXA10', 'H662GR', 'DASAN', 'ZTE F612',
                               'ROUTER', 'SAMSUNG', 'AN5506', 'FIBERHOME', 'COMPUTER', 'NOTEBOOK',
                               'RAISECOM', 'HG8122', 'IOT', 'CCTV', 'IP1080', 'AP CUSTOMER',
                               'GN2000', 'GCOM', 'HUMAX', 'KAON', 'XPLOR', 'HG6249', 'CONFIG',
                               'HDMI', 'MESH', 'SKWAMX']) or \
       any(k in raw for k in ['แนะนำการใช้งาน', 'แนะนำ']):
        return 'ONT / Modem / CPE'
    elif any(k in d for k in ['SERVER NETWORK', 'CORE NETWORK', 'NETWORK', 'SOFT SWITCH',
                               'SOFTSWITCH', 'OPTIC FIBER']):
        return 'Core / Backbone Network'
    elif any(k in d for k in ['PROJECT FIBER BROKEN', 'FIBER BROKEN', 'BROKEN',
                               'PROJECT FIBER', 'PROACTIVE-FIBER']):
        return 'Fiber Outage (Project/Broken)'
    elif any(k in d for k in ['ไม่พบเหตุเสีย', 'MONITOR', 'PROACTIVE', 'REMOTE', 'AUDIT',
                               'CALL CENTER', 'SELFSERVICE', 'SELTSERVICE', 'MARIVOICE']) or \
         any(k in raw for k in ['ติดต่อกลับ', 'ล/คใช้งานได้แล้ว', 'ยกเว้น', 'ติดต่อล/ค']):
        return 'No Fault / Monitor / Customer Env'
    else:
        return 'Others / Unknown'

MODEM_PATTERNS = {
    'T626ProV2': ['T626PROV2', 'T626 PRO V2'],
    'T626Pro': ['T626PRO'],
    'T623L': ['T623'],
    'T625Pro': ['T625'],
    'GN542VF': ['GN542VF', 'GN542'],
    'ST-244F': ['ST-244F', 'ST244F', 'ST-244'],
    'F688': ['F688'],
    'F668': ['F668'],
    'HG8247': ['HG8247', '8247W'],
    'HG8122': ['HG8122'],
    'GN2000': ['GN2000'],
    'AN5506': ['AN5506'],
    'Skyworth': ['SKYWORTH', 'SKW'],
    'Gigatex': ['GIGATEX'],
}

def extract_modem_model(dispo):
    d = str(dispo).upper()
    for model, patterns in MODEM_PATTERNS.items():
        if any(p in d for p in patterns):
            return model
    return 'Unknown/Other'

def extract_olt_info(dispo):
    d = str(dispo).upper()
    if 'OLT CARD' in d: return 'Card Failure'
    elif 'OLT PORT' in d: return 'Port Failure'
    elif 'OLT SHELF' in d: return 'Shelf Failure'
    elif 'AM NODE' in d: return 'AM Node (Full Set)'
    elif 'DSLAM PORT' in d: return 'DSLAM Port'
    elif 'DSLAM CARD' in d: return 'DSLAM Card'
    elif 'DSLAM' in d: return 'DSLAM Other'
    else: return 'OLT Other'

def get_region_6(row):
    prov = str(row.get('SCAB_PROVINCE_T', '')).strip().replace(" ", "")
    if not prov or prov.lower() == 'nan' or prov == '':
        rom = str(row.get('SCAB_OM_ROM', '')).upper()
        if 'BMA' in rom: return 'BMA'
        elif 'SOU' in rom: return 'South'
        elif 'NOR' in rom: return 'North'
        elif 'NOE' in rom or 'NEA' in rom: return 'Northeast'
        elif 'CEW' in rom or 'CENTRAL' in rom or 'WEST' in rom: return 'Central'
        elif 'EAST' in rom: return 'EEC'
        return 'Central'
    
    if prov in ["กรุงเทพมหานคร", "นนทบุรี", "ปทุมธานี", "สมุทรปราการ", "กทม", "กทม."]:
        return "BMA"
    if prov in ["ชลบุรี", "ระยอง", "ฉะเชิงเทรา"]:
        return "EEC"
    if prov in ['เชียงใหม่', 'เชียงราย', 'ลำปาง', 'ลำพูน', 'แม่ฮ่องสอน', 'พะเยา', 'แพร่', 'น่าน', 'อุตรดิตถ์', 'พิษณุโลก', 'สุโขทัย', 'พิจิตร', 'เพชรบูรณ์']:
        return "North"
    if prov in ['นครราชสีมา', 'บุรีรัมย์', 'สุรินทร์', 'ศรีสะเกษ', 'อุบลราชธานี', 'ยโสธร', 'ชัยภูมิ', 'อำนาจเจริญ', 'หนองบัวลำภู', 'ขอนแก่น', 'อุดรธานี', 'เลย', 'หนองคาย', 'มหาสารคาม', 'ร้อยเอ็ด', 'กาฬสินธุ์', 'สกลนคร', 'นครพนม', 'มุกดาหาร', 'บึงกาฬ']:
        return "Northeast"
    if prov in ['นครศรีธรรมราช', 'ชุมพร', 'สุราษฎร์ธานี', 'ระนอง', 'ภูเก็ต', 'พังงา', 'กระบี่', 'ตรัง', 'พัทลุง', 'สตูล', 'สงขลา', 'ปัตตานี', 'ยะลา', 'นราธิวาส']:
        return "South"
    return "Central"

def load_month(month_label, path):
    print(f"  Loading {month_label} ...", flush=True)
    header = pd.read_csv(path, sep='\t', nrows=0, encoding='utf-8-sig', low_memory=False)
    avail_cols = [c for c in USE_COLS if c in header.columns]
    df = pd.read_csv(path, sep='\t', usecols=avail_cols, encoding='utf-8-sig', low_memory=False)
    df['MONTH'] = month_label
    if 'FAULT_DISPO_DESC_1' not in df.columns and 'FAULT_DISPO_DESC_1_MST' in df.columns:
        df['FAULT_DISPO_DESC_1'] = df['FAULT_DISPO_DESC_1_MST']
    df['FAULT_DISPO_DESC_1'] = df['FAULT_DISPO_DESC_1'].fillna('UNKNOWN')
    
    # Filter out FTTC/FTTB (AM NODE and DSLAM)
    mask_fttc = df['FAULT_DISPO_DESC_1'].str.upper().str.contains('AM NODE|DSLAM', na=False)
    df = df[~mask_fttc].copy()
    
    df['Category'] = df['FAULT_DISPO_DESC_1'].apply(classify)
    df['Is_OLT'] = df['Category'] == 'OLT / Active Node'
    df['Is_ODN_L1'] = df['Category'] == 'L1 Splitter'
    df['Is_ODN_L2'] = df['Category'] == 'L2 Splitter'
    df['Is_Drop'] = df['Category'] == 'Drop Wire / ODN Last-Mile'
    df['Is_Modem'] = df['Category'] == 'ONT / Modem / CPE'
    df['Is_Fiber'] = df['Category'] == 'Fiber Outage (Project/Broken)'
    print(f"    -> {len(df):,} rows (after FTTC/FTTB filter)", flush=True)
    return df

def main():
    print("=" * 65)
    print("  FAULT TICKET: OLT / ODN / Modem Analysis")
    print(f"  Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print("=" * 65)
    monthly_dfs = {}
    for month, path in FILES.items():
        if os.path.exists(path):
            monthly_dfs[month] = load_month(month, path)
    all_df = pd.concat(monthly_dfs.values(), ignore_index=True)
    all_df['Region_6'] = all_df.apply(get_region_6, axis=1)
    print(f"\nTotal: {len(all_df):,} rows across {len(monthly_dfs)} months\n")

    months_list = list(FILES.keys())

    # --- Monthly overview
    monthly_summary = all_df.groupby('MONTH').agg(
        Total=('FAULT_DISPO_DESC_1', 'count'),
        OLT=('Is_OLT', 'sum'),
        L1=('Is_ODN_L1', 'sum'),
        L2=('Is_ODN_L2', 'sum'),
        Drop_Wire=('Is_Drop', 'sum'),
        Modem_CPE=('Is_Modem', 'sum'),
        Fiber_Outage=('Is_Fiber', 'sum'),
    ).reindex(months_list).fillna(0).astype(int)
    monthly_summary['ODN_Total'] = monthly_summary['L1'] + monthly_summary['L2'] + monthly_summary['Drop_Wire']
    print("=== MONTHLY OVERVIEW ===")
    print(monthly_summary.to_string())

    # --- OLT
    olt_df = all_df[all_df['Is_OLT']].copy()
    olt_df['OLT_Issue_Type'] = olt_df['FAULT_DISPO_DESC_1'].apply(extract_olt_info)
    olt_issue_by_month = olt_df.groupby(['MONTH','OLT_Issue_Type']).size().unstack(fill_value=0).reindex(months_list).fillna(0).astype(int)
    print(f"\n=== OLT ISSUE TYPES BY MONTH ({len(olt_df):,} total) ===")
    print(olt_issue_by_month.to_string())
    olt_prov = {}
    if 'SCAB_PROVINCE_T' in olt_df.columns:
        olt_prov = olt_df.groupby('SCAB_PROVINCE_T').size().sort_values(ascending=False).head(20).to_dict()
        print("\n-- OLT by Province --"); print(pd.Series(olt_prov).to_string())
    olt_rom = {}
    if 'Region_6' in olt_df.columns:
        olt_rom = olt_df.groupby('Region_6').size().sort_values(ascending=False).to_dict()
        print("\n-- OLT by Region (6 Regions) --"); print(pd.Series(olt_rom).to_string())

    # --- ODN
    odn_df = all_df[all_df['Category'].isin(['L1 Splitter', 'L2 Splitter',
                                              'Drop Wire / ODN Last-Mile',
                                              'Fiber Outage (Project/Broken)'])].copy()
    l2_df = all_df[all_df['Is_ODN_L2']]
    drop_df = all_df[all_df['Is_Drop']]
    fiber_df = all_df[all_df['Is_Fiber']]
    print(f"\n=== ODN CATEGORY BY MONTH ({len(odn_df):,} total) ===")
    odn_cat = odn_df.groupby(['MONTH','Category']).size().unstack(fill_value=0).reindex(months_list).fillna(0).astype(int)
    print(odn_cat.to_string())
    l2_prov = {}
    if 'SCAB_PROVINCE_T' in l2_df.columns:
        l2_prov = l2_df.groupby('SCAB_PROVINCE_T').size().sort_values(ascending=False).head(20).to_dict()
        print("\n-- L2 by Province --"); print(pd.Series(l2_prov).to_string())
    drop_prov = {}
    if 'SCAB_PROVINCE_T' in drop_df.columns:
        drop_prov = drop_df.groupby('SCAB_PROVINCE_T').size().sort_values(ascending=False).head(20).to_dict()
        print("\n-- Drop Wire by Province --"); print(pd.Series(drop_prov).to_string())
    fiber_prov = {}
    if 'SCAB_PROVINCE_T' in fiber_df.columns:
        fiber_prov = fiber_df.groupby('SCAB_PROVINCE_T').size().sort_values(ascending=False).head(15).to_dict()
        print("\n-- Fiber Outage by Province --"); print(pd.Series(fiber_prov).to_string())

    # Hotspot SCABs
    l2_drop = all_df[all_df['Is_ODN_L2'] | all_df['Is_Drop']]
    scab_hotspot = {}
    if 'FAULT_TICKET_SCAB' in l2_drop.columns:
        sc = l2_drop['FAULT_TICKET_SCAB'].value_counts()
        scab_hotspot = sc[sc >= 3].head(30).to_dict()
        print(f"\n-- SCAB Hotspots (>=3 ODN tickets Jan-Jun) --"); print(pd.Series(scab_hotspot).head(20).to_string())

    # --- Modem
    modem_df = all_df[all_df['Is_Modem']].copy()
    modem_df['Model'] = modem_df['FAULT_DISPO_DESC_1'].apply(extract_modem_model)
    model_by_month = modem_df.groupby(['MONTH','Model']).size().unstack(fill_value=0).reindex(months_list).fillna(0).astype(int)
    print(f"\n=== MODEM/CPE MODEL BY MONTH ({len(modem_df):,} total) ===")
    print(model_by_month.to_string())
    modem_prov = {}
    if 'SCAB_PROVINCE_T' in modem_df.columns:
        modem_prov = modem_df.groupby('SCAB_PROVINCE_T').size().sort_values(ascending=False).head(20).to_dict()

    # --- NN_ID Hotspots
    nn_top = {}
    if 'FAULT_NN_ID' in all_df.columns:
        nn_df = all_df[all_df['FAULT_NN_ID'].notna()]
        nn_infra = nn_df[nn_df['Category'].isin(['OLT / Active Node', 'L2 Splitter',
                                                   'Drop Wire / ODN Last-Mile',
                                                   'Fiber Outage (Project/Broken)'])]
        nn_top = nn_infra.groupby('FAULT_NN_ID').size().sort_values(ascending=False).head(30).to_dict()
        print("\n=== TOP NN_ID INFRA FAULT HOTSPOTS ===")
        print(pd.Series(nn_top).head(20).to_string())

    # --- MoM share
    cat_counts = all_df.groupby(['MONTH','Category']).size().unstack(fill_value=0).reindex(months_list).fillna(0).astype(int)
    cat_pct = (cat_counts.T / cat_counts.sum(axis=1) * 100).T.round(2)
    print("\n=== CATEGORY % SHARE BY MONTH ===")
    print(cat_pct.to_string())

    # Region analysis (Nationwide)
    region_monthly = all_df.groupby(['Region_6', 'MONTH']).size().unstack(fill_value=0).reindex(months_list, axis=1).fillna(0).astype(int).to_dict(orient='index')
    region_cat = all_df.groupby(['Region_6', 'Category']).size().unstack(fill_value=0).to_dict(orient='index')
    
    region_provs = {}
    region_dists = {}
    for r in all_df['Region_6'].unique():
        if not isinstance(r, str):
            continue
        rdf = all_df[all_df['Region_6'] == r]
        if 'SCAB_PROVINCE_T' in rdf.columns:
            region_provs[r] = rdf.groupby('SCAB_PROVINCE_T').size().sort_values(ascending=False).head(10).to_dict()
        if 'SCAB_PROVINCE_T' in rdf.columns and 'SCAB_DISTRICT_T' in rdf.columns:
            dist_counts = rdf.groupby(['SCAB_PROVINCE_T', 'SCAB_DISTRICT_T']).size().sort_values(ascending=False).head(15)
            region_dists[r] = {f"{p}/{d}": int(v) for (p, d), v in dist_counts.items()}

    # Build JSON for dashboard
    dashboard_data = {
        'generated_at': datetime.now().isoformat(),
        'months': months_list,
        'monthly_totals': all_df.groupby('MONTH').size().reindex(months_list).fillna(0).astype(int).to_dict(),
        'monthly_summary': monthly_summary.to_dict(),
        'category_by_month': cat_counts.to_dict(),
        'category_pct_by_month': cat_pct.to_dict(),
        'olt_issue_by_month': olt_issue_by_month.to_dict(),
        'olt_province': olt_prov,
        'olt_region': olt_rom,
        'odn_cat_by_month': odn_cat.to_dict(),
        'l2_province': l2_prov,
        'drop_province': drop_prov,
        'fiber_province': fiber_prov,
        'odn_scab_hotspots': {str(k): v for k, v in scab_hotspot.items()},
        'modem_model_by_month': model_by_month.to_dict(),
        'modem_province': modem_prov,
        'nn_id_hotspots': nn_top,
        'region_monthly': region_monthly,
        'region_category': region_cat,
        'region_province': region_provs,
        'region_district': region_dists,
    }
    out = '/Users/bbae/GPTCodex/fault-ticket/network_eng_analysis.json'
    with open(out, 'w', encoding='utf-8') as f:
        json.dump(dashboard_data, f, ensure_ascii=False, indent=2, default=str)
    print(f"\nJSON saved: {out}")
    print("DONE ✅")

if __name__ == '__main__':
    main()
