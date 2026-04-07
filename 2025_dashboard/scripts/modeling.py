import pandas as pd
import numpy as np
import math

def apply_dual_warehouse_model(df, mh_rates_dict, rs_rates_dict, sf_rates_dict):
    print("Applying Dual-Warehouse Optimization Model (Cost-Based Dual Node Routing with FF & Storage Fees)...")
    
    us_df = df[(df['std_country'] == 'US') & (df['Order_Channel'] != 'Costco')].dropna(subset=['Zone', 'std_cost']).copy()
    zone_avg_costs = us_df.groupby('Zone')['std_cost'].mean().to_dict()

    PA_FLAT_RATE = 10.42
    TN_FLAT_RATE = 15.38
    SF_FALLBACK_RATE = 11.55 

    df['std_items_num'] = pd.to_numeric(df.get('std_items', pd.Series(1, index=df.index)), errors='coerce').fillna(1).clip(lower=1)
    df['std_weight_num'] = pd.to_numeric(df['std_weight'], errors='coerce')
    
    # Chronological sort required to calculate ShipFusion Pick-Fee waiver correctly
    df = df.sort_values('std_date').copy()

    # -----------------------------------------
    # ASSUMPTIONS FOR STORAGE & RECEIVING MODEL
    # -----------------------------------------
    ITEMS_PER_PALLET = 100.0   # Assumed units per standard pallet
    CU_FT_PER_ITEM = 0.65      # Assumed cubic feet per unit
    STORAGE_MONTHS = 1.5       # Assumed inventory holding period (months) before a unit ships
    DAYS_PER_MONTH = 30.4      # Standard multiplier for daily storage rates
    
    # Calculate volume metrics per order
    pallets_per_order = df['std_items_num'] / ITEMS_PER_PALLET
    cuft_per_order = df['std_items_num'] * CU_FT_PER_ITEM
    
    # Since MasonHub and Red Stag bill based on average space used over the month, and inventory depletes linearly,
    # the average capacity utilized over the holding period is 50% of the initial received volume.
    AVG_UTILIZATION = 0.50

    def clean_zone_str(z):
        try: return str(int(float(z)))
        except: return str(z).strip()

    def get_cost_from_dict(rates_dict, sw, zone_val, fallback):
        if pd.isna(sw) or sw <= 0 or pd.isna(zone_val): return fallback
        z_str = clean_zone_str(zone_val)
        available_w = sorted([k[1] for k in rates_dict.keys() if k[0] == z_str])
        if not available_w: return fallback
        target_w = available_w[-1] 
        for w in available_w:
            if sw <= w:
                target_w = w
                break
        return rates_dict.get((z_str, target_w), fallback)

    # Baseline CA cost (Shipping only; Baseline storage is considered sunk cost for net comparison)
    ca_cost = df.apply(lambda row: row['std_cost'] if pd.notna(row['std_cost']) and row['std_cost'] > 0 else zone_avg_costs.get(clean_zone_str(row['Zone']), 15.00), axis=1)
    z_ca = pd.to_numeric(df['Zone'], errors='coerce')
    
    # -----------------------------------------
    # 1. MasonHub Logic (PA)
    # -----------------------------------------
    z_pa = pd.to_numeric(df['masonhub zone'], errors='coerce')
    mh_pick = 1.80 + (df['std_items_num'] - 1) * 0.30
    mh_pack = 0.60 
    mh_ff = mh_pick + mh_pack
    
    # Prorated Receiving and Storage Cost per Order
    mh_rec = pallets_per_order * 15.00
    mh_stor = (pallets_per_order * AVG_UTILIZATION) * STORAGE_MONTHS * (0.822 * DAYS_PER_MONTH)
    
    def calc_mh_wt(w):
        if pd.isna(w) or w <= 0: return np.nan
        if w <= 1.0: return math.ceil(w * 16) / 16.0
        return float(math.ceil(w))
        
    mh_ship = df.apply(lambda row: get_cost_from_dict(mh_rates_dict, calc_mh_wt(row['std_weight_num']), row['masonhub zone'], PA_FLAT_RATE), axis=1)
    
    # Win Condition: Closer geographically AND pure Shipping Cost is cheaper than CA Shipping
    mh_wins = ((z_pa < z_ca) & (mh_ship < ca_cost)) | (z_ca.isna() & z_pa.notna())
    
    df['Optimal_Warehouse'] = np.where(mh_wins, 'PA (MasonHub)', 'CA (90638)')
    df['Optimal_Zone'] = np.where(mh_wins, df['masonhub zone'], df['Zone'])
    
    df['Projected_Optimal_Ship_Cost'] = np.where(mh_wins, mh_ship, ca_cost)
    df['Projected_Optimal_FF_Cost'] = np.where(mh_wins, mh_ff, 0.0)
    df['Projected_Optimal_Rec_Cost'] = np.where(mh_wins, mh_rec, 0.0)
    df['Projected_Optimal_Stor_Cost'] = np.where(mh_wins, mh_stor, 0.0)
    df['Projected_Optimal_Cost'] = np.where(mh_wins, mh_ship + mh_ff + mh_rec + mh_stor, ca_cost)

    # -----------------------------------------
    # 2. Red Stag Logic (TN)
    # -----------------------------------------
    z_tn = pd.to_numeric(df['redstag zone'], errors='coerce')
    rs_pick = 1.40 + (df['std_items_num'] - 1) * 0.25
    rs_pack = 0.60 + np.where(df['std_weight_num'] > 4.0, 0.20, 0.0)
    rs_ff = rs_pick + rs_pack
    
    rs_rec = pallets_per_order * 12.50
    rs_stor = (cuft_per_order * AVG_UTILIZATION) * STORAGE_MONTHS * 0.35
    
    def calc_rs_wt(w):
        if pd.isna(w) or w <= 0: return np.nan
        return float(math.ceil(w))
        
    rs_ship = df.apply(lambda row: get_cost_from_dict(rs_rates_dict, calc_rs_wt(row['std_weight_num']), row['redstag zone'], TN_FLAT_RATE), axis=1)
    
    rs_wins = ((z_tn < z_ca) & (rs_ship < ca_cost)) | (z_ca.isna() & z_tn.notna())
    
    df['Optimal_Warehouse_TN'] = np.where(rs_wins, 'TN (Red Stag)', 'CA (90638)')
    df['Optimal_Zone_TN'] = np.where(rs_wins, df['redstag zone'], df['Zone'])
    
    df['Projected_Optimal_Ship_Cost_TN'] = np.where(rs_wins, rs_ship, ca_cost)
    df['Projected_Optimal_FF_Cost_TN'] = np.where(rs_wins, rs_ff, 0.0)
    df['Projected_Optimal_Rec_Cost_TN'] = np.where(rs_wins, rs_rec, 0.0)
    df['Projected_Optimal_Stor_Cost_TN'] = np.where(rs_wins, rs_stor, 0.0)
    df['Projected_Optimal_Cost_TN'] = np.where(rs_wins, rs_ship + rs_ff + rs_rec + rs_stor, ca_cost)

    # -----------------------------------------
    # 3. ShipFusion Logic (PA)
    # -----------------------------------------
    z_sf = pd.to_numeric(df['shipfusion zone'], errors='coerce')
    
    def calc_sf_wt(w):
        if pd.isna(w) or w <= 0: return np.nan
        if w <= 1.0: return math.ceil(w * 16) / 16.0
        return float(math.ceil(w))
        
    sf_ship = df.apply(lambda row: get_cost_from_dict(sf_rates_dict, calc_sf_wt(row['std_weight_num']), row['shipfusion zone'], SF_FALLBACK_RATE), axis=1)
    
    sf_pack = 1.20
    sf_pick = 1.99 + (df['std_items_num'] - 1) * 0.41
    
    sf_rec = pallets_per_order * 10.00
    
    # ShipFusion bills on an end-of-month snapshot, meaning depleting inventory isn't credited daily.
    # We model this penalty by assuming a higher snapshot utilization rate (e.g., 80%) across the full ceiling of months.
    SF_SNAPSHOT_UTILIZATION = 0.80
    sf_stor = (pallets_per_order * SF_SNAPSHOT_UTILIZATION) * math.ceil(STORAGE_MONTHS) * 25.00
    
    sf_wins = ((z_sf < z_ca) & (sf_ship < ca_cost)) | (z_ca.isna() & z_sf.notna())
    
    # 3 Month / 31,552 Order Waived Logic
    # The waiver applies only to the first 3 months AND up to a maximum of 31,552 ShipFusion routed orders.
    sf_win_cumsum = sf_wins.cumsum()
    if not df.empty and pd.notna(df['std_date'].iloc[0]):
        start_date = df['std_date'].iloc[0]
        end_waiver_date = start_date + pd.DateOffset(months=3)
        is_within_time = df['std_date'] <= end_waiver_date
    else:
        is_within_time = pd.Series(True, index=df.index)
        
    is_waived_win = sf_wins & is_within_time & (sf_win_cumsum <= 31552)
    is_full_win = sf_wins & ~is_waived_win
    
    sf_ff_cost = np.where(is_waived_win, sf_pack, np.where(is_full_win, sf_pack + sf_pick, 0.0))
    sf_final_cost = np.where(sf_wins, sf_ship + sf_ff_cost + sf_rec + sf_stor, ca_cost)
    
    # Run-Rate Logic (No waivers)
    sf_ff_cost_runrate = np.where(sf_wins, sf_pack + sf_pick, 0.0)
    
    df['Optimal_Warehouse_SF'] = np.where(sf_wins, 'PA (ShipFusion)', 'CA (90638)')
    df['Optimal_Zone_SF'] = np.where(sf_wins, df['shipfusion zone'], df['Zone'])
    
    df['Projected_Optimal_Ship_Cost_SF'] = np.where(sf_wins, sf_ship, ca_cost)
    df['Projected_Optimal_FF_Cost_SF'] = sf_ff_cost
    df['Projected_Optimal_Rec_Cost_SF'] = np.where(sf_wins, sf_rec, 0.0)
    df['Projected_Optimal_Stor_Cost_SF'] = np.where(sf_wins, sf_stor, 0.0)
    df['Projected_Optimal_Cost_SF'] = sf_final_cost
    
    df['Projected_Optimal_FF_Cost_SF_RunRate'] = sf_ff_cost_runrate

    return df