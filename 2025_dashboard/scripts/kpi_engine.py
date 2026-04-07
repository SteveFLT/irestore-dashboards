import pandas as pd
import json
import os
from config import OUTPUT_DIR

def generate_kpis(df, df_2024=None):
    print("\n" + "="*50)
    print("📊 SHIPPING ANALYTICS & KPI REPORT")
    print("="*50)
    
    costco_df = df[df['Order_Channel'] == 'Costco']
    if not costco_df.empty:
        print(f"--- SEPARATED DATA ---")
        print(f"Costco Orders Detected: {len(costco_df):,} (Included in volume/weight, Excluded from spend/cost calculations)\n")
    
    total = len(df)
    
    # Exclude Costco specifically for cost KPI calculations
    cost_df = df[df['Order_Channel'] != 'Costco'].copy()
    matched = cost_df['std_cost'].notna().sum()
    
    print(f"Total Base Orders Analyzed: {total:,}")
    print(f"Orders with Cost Data Found (Excl. Costco):  {(matched/len(cost_df) if len(cost_df)>0 else 0)*100:.2f}%\n")
    
    if matched > 0:
        total_spend = cost_df['std_cost'].sum()
        avg_cost = cost_df['std_cost'].mean()
        max_cost = cost_df['std_cost'].max()
        
        print(f"Total Current Spend (CA Only, Excl. Costco):  ${total_spend:,.2f}")
        print(f"Average Cost per Shipment:                    ${avg_cost:.2f}")
        print(f"Highest Single Shipment:                      ${max_cost:.2f}\n")
        
        # Dual-Warehouse Savings Projections
        if 'Projected_Optimal_Cost' in cost_df.columns:
            compare_df = cost_df.dropna(subset=['std_cost', 'Projected_Optimal_Cost'])
            if not compare_df.empty:
                orig_spend = compare_df['std_cost'].sum()
                new_spend = compare_df['Projected_Optimal_Cost'].sum()
                savings = orig_spend - new_spend
                mh_routed = compare_df[compare_df['Optimal_Warehouse'] == 'PA (MasonHub)']
                mh_avg_ff = mh_routed['Projected_Optimal_FF_Cost'].mean() if not mh_routed.empty else 0
                print(f"--- DUAL-WAREHOUSE OPTIMIZATION (CA + MasonHub, Excl. Costco) ---")
                print(f"Projected Shipping Spend:       ${compare_df['Projected_Optimal_Ship_Cost'].sum():,.2f}")
                print(f"Projected 3PL Pick/Pack Fees:   ${compare_df['Projected_Optimal_FF_Cost'].sum():,.2f} (Avg ${mh_avg_ff:.2f}/relocated order)")
                print(f"Projected 3PL Storage/Rec:      ${(compare_df['Projected_Optimal_Stor_Cost'].sum() + compare_df['Projected_Optimal_Rec_Cost'].sum()):,.2f}")
                print(f"Projected Total Landed Cost:    ${new_spend:,.2f}")
                print(f"Projected Savings (Net):        ${savings:,.2f} ({(savings/orig_spend)*100:.2f}%)")
                print("\n")
                
        if 'Projected_Optimal_Cost_TN' in cost_df.columns:
            compare_df_tn = cost_df.dropna(subset=['std_cost', 'Projected_Optimal_Cost_TN'])
            if not compare_df_tn.empty:
                orig_spend_tn = compare_df_tn['std_cost'].sum()
                new_spend_tn = compare_df_tn['Projected_Optimal_Cost_TN'].sum()
                savings_tn = orig_spend_tn - new_spend_tn
                rs_routed = compare_df_tn[compare_df_tn['Optimal_Warehouse_TN'] == 'TN (Red Stag)']
                rs_avg_ff = rs_routed['Projected_Optimal_FF_Cost_TN'].mean() if not rs_routed.empty else 0
                print(f"--- DUAL-WAREHOUSE OPTIMIZATION (CA + Red Stag, Excl. Costco) ---")
                print(f"Projected Shipping Spend:       ${compare_df_tn['Projected_Optimal_Ship_Cost_TN'].sum():,.2f}")
                print(f"Projected 3PL Pick/Pack Fees:   ${compare_df_tn['Projected_Optimal_FF_Cost_TN'].sum():,.2f} (Avg ${rs_avg_ff:.2f}/relocated order)")
                print(f"Projected 3PL Storage/Rec:      ${(compare_df_tn['Projected_Optimal_Stor_Cost_TN'].sum() + compare_df_tn['Projected_Optimal_Rec_Cost_TN'].sum()):,.2f}")
                print(f"Projected Total Landed Cost:    ${new_spend_tn:,.2f}")
                print(f"Projected Savings (Net):        ${savings_tn:,.2f} ({(savings_tn/orig_spend_tn)*100:.2f}%)")
                print("\n")
                
        if 'Projected_Optimal_Cost_SF' in cost_df.columns:
            compare_df_sf = cost_df.dropna(subset=['std_cost', 'Projected_Optimal_Cost_SF'])
            if not compare_df_sf.empty:
                orig_spend_sf = compare_df_sf['std_cost'].sum()
                new_spend_sf = compare_df_sf['Projected_Optimal_Cost_SF'].sum()
                savings_sf = orig_spend_sf - new_spend_sf
                sf_routed = compare_df_sf[compare_df_sf['Optimal_Warehouse_SF'] == 'PA (ShipFusion)']
                sf_avg_ff = sf_routed['Projected_Optimal_FF_Cost_SF'].mean() if not sf_routed.empty else 0
                sf_avg_ff_rr = sf_routed['Projected_Optimal_FF_Cost_SF_RunRate'].mean() if not sf_routed.empty else 0
                print(f"--- DUAL-WAREHOUSE OPTIMIZATION (CA + ShipFusion, Excl. Costco) ---")
                print(f"Projected Shipping Spend:       ${compare_df_sf['Projected_Optimal_Ship_Cost_SF'].sum():,.2f}")
                print(f"Projected 3PL Pick/Pack Fees:   ${compare_df_sf['Projected_Optimal_FF_Cost_SF'].sum():,.2f} (Avg Yr1 ${sf_avg_ff:.2f}/order | Run-Rate ${sf_avg_ff_rr:.2f}/order)")
                print(f"Projected 3PL Storage/Rec:      ${(compare_df_sf['Projected_Optimal_Stor_Cost_SF'].sum() + compare_df_sf['Projected_Optimal_Rec_Cost_SF'].sum()):,.2f}")
                print(f"Projected Total Landed Cost:    ${new_spend_sf:,.2f}")
                print(f"Projected Savings (Net):        ${savings_sf:,.2f} ({(savings_sf/orig_spend_sf)*100:.2f}%)")
                print("\n")
        
        # ---------------------------------------------------------
        # Q4 COST SPIKE DIAGNOSTICS (Q1-Q3 vs Q4)
        # ---------------------------------------------------------
        q4_metrics = {}
        if 'std_date' in cost_df.columns:
            cost_df['std_date'] = pd.to_datetime(cost_df['std_date'], errors='coerce')
            q1_q3_df = cost_df[cost_df['std_date'].dt.month <= 9].copy()
            q4_df = cost_df[cost_df['std_date'].dt.month >= 10].copy()
            
            if not q1_q3_df.empty and not q4_df.empty:
                print(f"--- Q4 COST SPIKE DIAGNOSTICS (Q1-Q3 vs Q4) ---")
                
                # 1. Overall Avg Cost
                avg_cost_q1_q3 = q1_q3_df['std_cost'].mean()
                avg_cost_q4 = q4_df['std_cost'].mean()
                cost_diff = ((avg_cost_q4 - avg_cost_q1_q3) / avg_cost_q1_q3) * 100 if avg_cost_q1_q3 > 0 else 0
                print(f"Average Cost Per Order:       ${avg_cost_q1_q3:.2f} (Q1-Q3) -> ${avg_cost_q4:.2f} (Q4)  [{cost_diff:+.1f}%]")

                # 2. Base Rate Inflation (Cost per Lb)
                valid_wt_q1_q3 = q1_q3_df[(q1_q3_df['std_weight'] > 0) & (q1_q3_df['std_cost'] > 0)].copy()
                valid_wt_q4 = q4_df[(q4_df['std_weight'] > 0) & (q4_df['std_cost'] > 0)].copy()
                
                cpl_q1_q3 = 0.0
                cpl_q4 = 0.0
                if not valid_wt_q1_q3.empty and not valid_wt_q4.empty:
                    # Filter top 1% outliers to get true proxy
                    valid_wt_q1_q3['cpl'] = valid_wt_q1_q3['std_cost'] / valid_wt_q1_q3['std_weight']
                    valid_wt_q4['cpl'] = valid_wt_q4['std_cost'] / valid_wt_q4['std_weight']
                    cpl_q1_q3 = valid_wt_q1_q3[valid_wt_q1_q3['cpl'] <= valid_wt_q1_q3['cpl'].quantile(0.99)]['cpl'].mean()
                    cpl_q4 = valid_wt_q4[valid_wt_q4['cpl'] <= valid_wt_q4['cpl'].quantile(0.99)]['cpl'].mean()
                    cpl_diff = ((cpl_q4 - cpl_q1_q3) / cpl_q1_q3) * 100 if cpl_q1_q3 > 0 else 0
                    print(f"Avg Cost Per Lb (Inflation):  ${cpl_q1_q3:.2f}/lb (Q1-Q3) -> ${cpl_q4:.2f}/lb (Q4)  [{cpl_diff:+.1f}%]")

                # 3. Carrier Mix (UPS vs USPS)
                ups_q1_q3 = 0.0
                ups_q4 = 0.0
                if 'std_carrier' in cost_df.columns:
                    ups_q1_q3 = len(q1_q3_df[q1_q3_df['std_carrier'] == 'UPS']) / len(q1_q3_df) if len(q1_q3_df) > 0 else 0
                    ups_q4 = len(q4_df[q4_df['std_carrier'] == 'UPS']) / len(q4_df) if len(q4_df) > 0 else 0
                    ups_diff = (ups_q4 - ups_q1_q3) * 100
                    print(f"UPS Premium Carrier Share:    {ups_q1_q3*100:.1f}% (Q1-Q3) -> {ups_q4*100:.1f}% (Q4)  [{ups_diff:+.1f}% shift]")

                # 4. Average Weight
                avg_wt_q1_q3 = 0.0
                avg_wt_q4 = 0.0
                if 'std_weight' in cost_df.columns:
                    avg_wt_q1_q3 = q1_q3_df[q1_q3_df['std_weight'] > 0]['std_weight'].mean()
                    avg_wt_q4 = q4_df[q4_df['std_weight'] > 0]['std_weight'].mean()
                    wt_diff = ((avg_wt_q4 - avg_wt_q1_q3) / avg_wt_q1_q3) * 100 if avg_wt_q1_q3 > 0 else 0
                    if pd.notna(avg_wt_q1_q3) and pd.notna(avg_wt_q4):
                        print(f"Average Shipment Weight:      {avg_wt_q1_q3:.2f} lbs (Q1-Q3) -> {avg_wt_q4:.2f} lbs (Q4)  [{wt_diff:+.1f}%]")

                # 5. Zone 5-8 Skew
                skew_q1_q3 = 0.0
                skew_q4 = 0.0
                if 'Zone' in cost_df.columns:
                    z_q1_q3 = q1_q3_df['Zone'].astype(str).str.extract(r'(\d+)')[0].dropna().astype(int)
                    z_q4 = q4_df['Zone'].astype(str).str.extract(r'(\d+)')[0].dropna().astype(int)
                    if len(z_q1_q3) > 0 and len(z_q4) > 0:
                        skew_q1_q3 = len(z_q1_q3[z_q1_q3 >= 5]) / len(z_q1_q3)
                        skew_q4 = len(z_q4[z_q4 >= 5]) / len(z_q4)
                        skew_diff = (skew_q4 - skew_q1_q3) * 100
                        print(f"Zone 5-8 Volume Skew:         {skew_q1_q3*100:.1f}% (Q1-Q3) -> {skew_q4*100:.1f}% (Q4)  [{skew_diff:+.1f}% shift]")
                print("\n")
                
                # Bundle into dictionary for JS export
                q4_metrics = {
                    'q1_q3_avg_cost': float(avg_cost_q1_q3) if pd.notna(avg_cost_q1_q3) else 0.0,
                    'q4_avg_cost': float(avg_cost_q4) if pd.notna(avg_cost_q4) else 0.0,
                    'q1_q3_cpl': float(cpl_q1_q3) if pd.notna(cpl_q1_q3) else 0.0,
                    'q4_cpl': float(cpl_q4) if pd.notna(cpl_q4) else 0.0,
                    'q1_q3_ups_share_pct': float(ups_q1_q3 * 100) if pd.notna(ups_q1_q3) else 0.0,
                    'q4_ups_share_pct': float(ups_q4 * 100) if pd.notna(ups_q4) else 0.0,
                    'q1_q3_avg_weight': float(avg_wt_q1_q3) if pd.notna(avg_wt_q1_q3) else 0.0,
                    'q4_avg_weight': float(avg_wt_q4) if pd.notna(avg_wt_q4) else 0.0,
                    'q1_q3_zone_skew_pct': float(skew_q1_q3 * 100) if pd.notna(skew_q1_q3) else 0.0,
                    'q4_zone_skew_pct': float(skew_q4 * 100) if pd.notna(skew_q4) else 0.0,
                }
                
        print("--- Volume by Sales Channel (All Orders) ---")
        channel_counts = df['Order_Channel'].value_counts()
        for c, count in channel_counts.items():
            print(f"{c}: {count} orders ({(count/total)*100:.1f}%)")
            
        print("\n--- Volume by Platform System (All Orders) ---")
        sys_counts = df['Source_System'].value_counts()
        for s, count in sys_counts.items():
            print(f"{s}: {count} orders ({(count/total)*100:.1f}%)")

    print("="*50 + "\n")

    # ---------------------------------------------------------
    # EXPORT METRICS TO JS FOR HTML DASHBOARD UI
    # ---------------------------------------------------------
    try:
        metrics_export = {}
        if matched > 0:
            metrics_export['current'] = {
                'total_orders': int(total),
                'analyzed_orders': int(len(cost_df)),
                'total_spend': float(total_spend),
                'avg_cost': float(avg_cost)
            }
            
            carrier_df = df[df['Order_Channel'] != 'Costco'].dropna(subset=['std_cost', 'std_carrier'])
            ups_avg = carrier_df[carrier_df['std_carrier'] == 'UPS']['std_cost'].mean() if 'UPS' in carrier_df['std_carrier'].values else 0.0
            usps_avg = carrier_df[carrier_df['std_carrier'] == 'USPS']['std_cost'].mean() if 'USPS' in carrier_df['std_carrier'].values else 0.0
            
            metrics_export['carriers'] = {
                'ups_avg': float(ups_avg) if pd.notna(ups_avg) else 0.0,
                'usps_avg': float(usps_avg) if pd.notna(usps_avg) else 0.0
            }
            
            if df_2024 is not None and not df_2024.empty:
                vol_24 = len(df_2024)
                cost_df_24 = df_2024[(df_2024['std_country'] == 'US') & (df_2024['Order_Channel'] != 'Costco')]
                spend_24 = cost_df_24['std_cost'].sum() if 'std_cost' in cost_df_24.columns else 0.0
                metrics_export['yoy'] = {
                    'vol_2024': int(vol_24),
                    'vol_2025': int(total),
                    'spend_2024': float(spend_24),
                    'spend_2025': float(total_spend)
                }
                
            if q4_metrics:
                metrics_export['q4_diagnostics'] = q4_metrics
            
            if 'Projected_Optimal_Cost' in cost_df.columns:
                compare_df = cost_df.dropna(subset=['std_cost', 'Projected_Optimal_Cost'])
                if not compare_df.empty:
                    orig = compare_df['std_cost'].sum()
                    new = compare_df['Projected_Optimal_Cost'].sum()
                    metrics_export['masonhub'] = {
                        'projected_spend': float(new),
                        'savings': float(orig - new),
                        'savings_pct': float(((orig - new) / orig) * 100) if orig > 0 else 0,
                        'storage_cost': float(compare_df['Projected_Optimal_Stor_Cost'].sum()),
                        'receiving_cost': float(compare_df['Projected_Optimal_Rec_Cost'].sum())
                    }
                    
            if 'Projected_Optimal_Cost_TN' in cost_df.columns:
                compare_df_tn = cost_df.dropna(subset=['std_cost', 'Projected_Optimal_Cost_TN'])
                if not compare_df_tn.empty:
                    orig_tn = compare_df_tn['std_cost'].sum()
                    new_tn = compare_df_tn['Projected_Optimal_Cost_TN'].sum()
                    metrics_export['redstag'] = {
                        'projected_spend': float(new_tn),
                        'savings': float(orig_tn - new_tn),
                        'savings_pct': float(((orig_tn - new_tn) / orig_tn) * 100) if orig_tn > 0 else 0,
                        'storage_cost': float(compare_df_tn['Projected_Optimal_Stor_Cost_TN'].sum()),
                        'receiving_cost': float(compare_df_tn['Projected_Optimal_Rec_Cost_TN'].sum())
                    }
                    
            if 'Projected_Optimal_Cost_SF' in cost_df.columns:
                compare_df_sf = cost_df.dropna(subset=['std_cost', 'Projected_Optimal_Cost_SF'])
                if not compare_df_sf.empty:
                    orig_sf = compare_df_sf['std_cost'].sum()
                    new_sf = compare_df_sf['Projected_Optimal_Cost_SF'].sum()
                    metrics_export['shipfusion'] = {
                        'projected_spend': float(new_sf),
                        'savings': float(orig_sf - new_sf),
                        'savings_pct': float(((orig_sf - new_sf) / orig_sf) * 100) if orig_sf > 0 else 0,
                        'storage_cost': float(compare_df_sf['Projected_Optimal_Stor_Cost_SF'].sum()),
                        'receiving_cost': float(compare_df_sf['Projected_Optimal_Rec_Cost_SF'].sum())
                    }
                    
        js_path = os.path.join(OUTPUT_DIR, 'dashboard_metrics.js')
        with open(js_path, 'w') as f:
            f.write("window.DASHBOARD_METRICS = ")
            json.dump(metrics_export, f)
            f.write(";")
        print(f"-> Exported KPI metrics to {js_path} for dynamic HTML dashboard rendering.")
    except Exception as e:
        print(f"Error exporting metrics JS: {e}")