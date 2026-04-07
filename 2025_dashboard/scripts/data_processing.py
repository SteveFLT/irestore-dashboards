import pandas as pd
import numpy as np
import os
import uuid
import re

# Import cleaners
from data_cleaning import (
    clean_order, clean_tracking, clean_zip, clean_cost, clean_weight,
    clean_carrier, clean_city, clean_country, clean_channel
)

# ==========================================
# 1. INGESTION & COMBINATION
# ==========================================
def ingest_and_combine_bases(file1, file2):
    print("Ingesting Base Order Files...")
    df_shopify = pd.read_csv(file1, dtype=str)
    df_fulfil = pd.read_csv(file2, dtype=str)
    
    if 'Source' in df_shopify.columns:
        df_shopify = df_shopify[df_shopify['Source'] != 'pos'].copy()
        
    if 'Moves - Order Channel Name' in df_fulfil.columns:
        df_fulfil = df_fulfil[~df_fulfil['Moves - Order Channel Name'].fillna('').str.strip().str.lower().eq('other')].copy()
        df_fulfil['Order_Channel'] = df_fulfil['Moves - Order Channel Name'].apply(clean_channel)
    else:
        df_fulfil['Order_Channel'] = 'Unknown'

    df_fulfil['std_order'] = df_fulfil['Moves - Order Reference'].apply(clean_order)
    df_fulfil['std_track'] = df_fulfil['Tracking Number'].apply(clean_tracking)
    df_fulfil['std_zip'] = df_fulfil['Shipment Address Zip'].apply(clean_zip)
    df_fulfil['std_city'] = df_fulfil.get('Shipment Address City').apply(clean_city)
    df_fulfil['std_country'] = df_fulfil.get('Shipment Country Name').apply(clean_country)
    df_fulfil['std_date'] = pd.to_datetime(df_fulfil['Shipped Date'], errors='coerce')
    df_fulfil['Source_System'] = 'Fulfil'
    
    df_fulfil['fallback_cost'] = df_fulfil['Shipment Cost'].apply(clean_cost) if 'Shipment Cost' in df_fulfil.columns else np.nan
    df_fulfil['fallback_carrier'] = df_fulfil['Carrier'].apply(clean_carrier) if 'Carrier' in df_fulfil.columns else np.nan
    df_fulfil['fallback_weight'] = df_fulfil['Moves - Product Weight Lbs'].apply(clean_weight) if 'Moves - Product Weight Lbs' in df_fulfil.columns else np.nan
        
    fulfil_cost_map = df_fulfil.dropna(subset=['std_order', 'fallback_cost']).set_index('std_order')['fallback_cost'].to_dict()
    fulfil_carrier_map = df_fulfil.dropna(subset=['std_order', 'fallback_carrier']).set_index('std_order')['fallback_carrier'].to_dict()
    fulfil_weight_map = df_fulfil.dropna(subset=['std_order', 'fallback_weight']).set_index('std_order')['fallback_weight'].to_dict()
    
    df_shopify['std_order'] = df_shopify['Name'].apply(clean_order)
    df_shopify['std_track'] = df_shopify['Fulfillment: Tracking Number'].apply(clean_tracking)
    df_shopify['std_zip'] = df_shopify['Shipping: Zip'].apply(clean_zip)
    df_shopify['std_city'] = df_shopify.get('Shipping: City').apply(clean_city)
    
    if 'Shipping: Country Code' in df_shopify.columns:
        df_shopify['std_country'] = df_shopify['Shipping: Country Code'].apply(clean_country)
    else:
        df_shopify['std_country'] = df_shopify.get('Shipping: Country').apply(clean_country)
        
    if 'Fulfillment: Created At' in df_shopify.columns:
        df_shopify['std_date'] = pd.to_datetime(df_shopify['Fulfillment: Created At'], errors='coerce').fillna(pd.to_datetime(df_shopify.get('Created At'), errors='coerce'))
    else:
        df_shopify['std_date'] = pd.to_datetime(df_shopify.get('Created At'), errors='coerce')
        
    df_shopify['Source_System'] = 'Shopify'
    df_shopify['Order_Channel'] = 'Shopify D2C'
    
    qty_sh = next((c for c in df_shopify.columns if 'quantity' in c.lower() or 'qty' in c.lower()), None)
    df_shopify['std_items'] = pd.to_numeric(df_shopify[qty_sh] if qty_sh else pd.Series(1, index=df_shopify.index), errors='coerce').fillna(1)
    df_shopify['std_items'] = df_shopify.groupby('std_order')['std_items'].transform('sum')
    
    qty_ff = next((c for c in df_fulfil.columns if 'quantity' in c.lower() or 'qty' in c.lower()), None)
    df_fulfil['std_items'] = pd.to_numeric(df_fulfil[qty_ff] if qty_ff else pd.Series(1, index=df_fulfil.index), errors='coerce').fillna(1)
    df_fulfil['std_items'] = df_fulfil.groupby('std_order')['std_items'].transform('sum')
    
    df_shopify['fallback_cost'] = df_shopify['std_order'].map(fulfil_cost_map)
    df_shopify['fallback_carrier'] = df_shopify['std_order'].map(fulfil_carrier_map)
    df_shopify['fallback_weight'] = df_shopify['std_order'].map(fulfil_weight_map)
    
    combined = pd.concat([df_shopify, df_fulfil], ignore_index=True)
    initial_count = len(combined)
    combined.dropna(subset=['std_order'], inplace=True)
    combined = combined.drop_duplicates(subset=['std_order'], keep='first')
    
    print(f"Combined base orders. Removed {initial_count - len(combined)} duplicates/nulls.")
    print(f"Total Unique Base Orders: {len(combined)}")
    
    combined['INTERNAL_ID'] = [uuid.uuid4().hex for _ in range(len(combined))]
    return combined

def ingest_historical_2024(shipstation_file, shopify_file):
    print("Ingesting 2024 Historical Data (ShipStation + Shopify)...")
    if not os.path.exists(shipstation_file) or not os.path.exists(shopify_file):
        print("Historical files missing. Ensure both 2024_Shipstation.csv and 2024_Shopify.csv exist.")
        return pd.DataFrame()
        
    df_ss = pd.read_csv(shipstation_file, dtype=str)
    df_sh = pd.read_csv(shopify_file, dtype=str)
    
    df_ss['std_order'] = df_ss['Order - Number'].apply(clean_order)
    df_sh['std_order'] = df_sh['Order #'].apply(clean_order)
    
    df_sh['std_date'] = pd.to_datetime(df_sh['Ship Date'], errors='coerce').fillna(pd.to_datetime(df_sh['Order Date'], errors='coerce'))
    df_sh['Order_Channel'] = df_sh['Store'].apply(clean_channel)
        
    df_sh_subset = df_sh.dropna(subset=['std_order'])[['std_order', 'std_date', 'Order_Channel']].drop_duplicates(subset=['std_order'])
    df = pd.merge(df_ss.dropna(subset=['std_order']), df_sh_subset, on='std_order', how='left')
    
    df['std_country'] = df['Ship To - Country'].apply(clean_country)
    df['std_cost'] = df['Amount - Shipping Cost'].apply(clean_cost)
    
    combined_carrier = df['Carrier - Carrier Selected'].fillna('') + " " + df['Carrier - Service Selected'].fillna('')
    df['std_carrier'] = combined_carrier.apply(clean_carrier)
    df['std_weight'] = df['Weight'].apply(clean_weight) / 16.0
    
    qty_ss = next((c for c in df.columns if 'quantity' in c.lower() or 'count' in c.lower() or 'item' in c.lower()), None)
    df['std_items'] = pd.to_numeric(df[qty_ss] if qty_ss else pd.Series(1, index=df.index), errors='coerce').fillna(1)
    df['std_items'] = df.groupby('std_order')['std_items'].transform('sum')
        
    df['Zone'] = df['Ship To - Zone']
    df['std_dim_l'] = pd.to_numeric(df['Dimensions - Length'], errors='coerce')
    df['std_dim_w'] = pd.to_numeric(df['Dimensions - Width'], errors='coerce')
    df['std_dim_h'] = pd.to_numeric(df['Dimensions - Height'], errors='coerce')
    
    df['Order_Channel'] = df['Order_Channel'].fillna('Unknown')
    df['Source_System'] = '2024_ShipStation'
    
    return df

# ==========================================
# 2. DETAIL EXTRACTION & FALLBACK MERGE
# ==========================================
def prep_details(files):
    print("Ingesting and standardizing Detail Files...")
    details = []
    for f in files:
        df = pd.read_csv(f, dtype=str)
        df.columns = df.columns.str.strip()
        
        if 'supplemental1' in f:
            df['std_order'] = df.get('Order Number').apply(clean_order)
            df['std_track'] = df.get('Tracking Number').apply(clean_tracking)
            df['std_zip'] = df.get('Ship Postal Code').apply(clean_zip)
            df['std_cost'] = df.get('Carrier Fee').apply(clean_cost)
            df['std_carrier'] = df.get('Carrier', 'Unknown').apply(clean_carrier)
            if 'Weight Oz' in df.columns: df['std_weight'] = df['Weight Oz'].apply(clean_weight) / 16.0
            elif 'Weight' in df.columns: df['std_weight'] = df['Weight'].apply(clean_weight) / 16.0
            else: df['std_weight'] = np.nan
        elif 'supplemental2' in f:
            df['std_order'] = df.get('Order ID', df.get('Reference 1')).apply(clean_order)
            df['std_track'] = df.get('Tracking #').apply(clean_tracking)
            df['std_zip'] = df.get('Postal Code').apply(clean_zip)
            df['std_cost'] = df.get('Amount Paid').apply(clean_cost)
            df['std_carrier'] = df.get('Carrier', 'Unknown').apply(clean_carrier)
            df['std_weight'] = df['Weight'].apply(clean_weight) if 'Weight' in df.columns else np.nan
        elif 'ups' in f:
            df['std_order'] = df.get('Reference No.1').apply(clean_order)
            df['std_track'] = df.get('Tracking Number').apply(clean_tracking)
            df['std_zip'] = df.get('Receiver Zip Code').apply(clean_zip)
            df['std_cost'] = df.get('Billed Charge').apply(clean_cost)
            df['std_carrier'] = 'UPS'
            df['std_weight'] = df['Weight'].apply(clean_weight) if 'Weight' in df.columns else np.nan
        elif 'usps' in f:
            df['std_order'] = df.get('Cust Ref Num2').apply(clean_order)
            df['std_track'] = df.get('Package Identification Code (PIC)').apply(clean_tracking)
            df['std_zip'] = None 
            df['std_cost'] = df.get('Postage').apply(clean_cost)
            df['std_carrier'] = 'USPS'
            df['std_weight'] = np.nan 
        elif 'dhl' in f:
            df['std_order'] = df.get('Shipment Reference 1').apply(clean_order)
            df['std_track'] = df.get('Shipment Number').apply(clean_tracking)
            df['std_zip'] = df.get('Receivers Postcode').apply(clean_zip)
            df['std_cost'] = df.get('Total Amount').apply(clean_cost)
            df['std_carrier'] = 'DHL'
            df['std_weight'] = np.nan 
            
        details.append(df[['std_order', 'std_track', 'std_zip', 'std_cost', 'std_carrier', 'std_weight']])
        
    return pd.concat(details, ignore_index=True)

def perform_fallback_merge(base_df, detail_df):
    matching_hierarchy = ['std_order', 'std_track', 'std_zip']
    final_merged = pd.DataFrame()
    remaining = base_df.copy()
    
    print("Initiating Fallback Sequence...")
    for key in matching_hierarchy:
        if remaining.empty: break
        v_det = detail_df.dropna(subset=[key])
        v_base = remaining.dropna(subset=[key])
        if v_det.empty or v_base.empty: continue
            
        matched = pd.merge(v_base, v_det, on=key, how='inner', suffixes=('', '_drop'))
        matched = matched.loc[:, ~matched.columns.str.endswith('_drop')]
        matched = matched.drop_duplicates(subset=['INTERNAL_ID'], keep='first')
        
        final_merged = pd.concat([final_merged, matched], ignore_index=True)
        remaining = remaining[~remaining['INTERNAL_ID'].isin(matched['INTERNAL_ID'])]

    final_combined = pd.concat([final_merged, remaining], ignore_index=True)
    final_combined.drop(columns=['INTERNAL_ID'], inplace=True)
    
    if 'fallback_cost' in final_combined.columns:
        if 'std_cost' not in final_combined.columns: final_combined['std_cost'] = np.nan
        final_combined['std_cost'] = final_combined['std_cost'].fillna(final_combined['fallback_cost'])
        final_combined.drop(columns=['fallback_cost'], inplace=True)
        
    if 'fallback_carrier' in final_combined.columns:
        if 'std_carrier' not in final_combined.columns: final_combined['std_carrier'] = np.nan
        final_combined['std_carrier'] = final_combined['std_carrier'].fillna(final_combined['fallback_carrier'])
        final_combined.drop(columns=['fallback_carrier'], inplace=True)
        
    if 'fallback_weight' in final_combined.columns:
        if 'std_weight' not in final_combined.columns: final_combined['std_weight'] = np.nan
        final_combined['std_weight'] = final_combined['std_weight'].fillna(final_combined['fallback_weight'])
        final_combined.drop(columns=['fallback_weight'], inplace=True)
    
    return final_combined

def apply_zone_mapping(df, zone_file, output_col='Zone'):
    if not os.path.exists(zone_file):
        df[output_col] = np.nan
        return df
    try:
        zone_df = pd.read_csv(zone_file, dtype={'ZipCode': str})
        zone_df['CleanZip'] = zone_df['ZipCode'].astype(str).str.zfill(5)
        zone_map = dict(zip(zone_df['CleanZip'], zone_df['Zone'].astype(str)))
        def get_zone(z):
            if pd.isna(z) or not str(z).strip(): return np.nan
            z_str = str(z).split('.')[0].strip().zfill(5)
            return zone_map.get(z_str, np.nan)
        df[output_col] = df['std_zip'].apply(get_zone)
    except Exception as e:
        df[output_col] = np.nan
    return df

# ==========================================
# 3. RATE LOADERS
# ==========================================
def load_mh_rates(filepath):
    rates = {}
    if not os.path.exists(filepath): return rates
    try: 
        df = pd.read_csv(filepath) if filepath.lower().endswith('.csv') else pd.read_excel(filepath)
    except: return rates
        
    wt_col = [c for c in df.columns if 'weight' in c.lower()][0]
    for _, row in df.iterrows():
        wt_str = str(row[wt_col]).lower()
        if 'oz' in wt_str: wt = float(re.sub(r'ozs?', '', wt_str).strip()) / 16.0
        elif 'lb' in wt_str: wt = float(re.sub(r'lbs?', '', wt_str).strip())
        else:
            try: wt = float(wt_str)
            except: continue
        wt = round(wt, 4)
        for col in df.columns:
            if 'zone' in col.lower():
                match = re.search(r'\d+', col)
                if match:
                    z = match.group()
                    try: rates[(z, wt)] = float(str(row[col]).replace('$','').replace(',',''))
                    except: pass
    return rates

def load_rs_rates(filepath):
    rates = {}
    if not os.path.exists(filepath): return rates
    try: 
        df = pd.read_csv(filepath) if filepath.lower().endswith('.csv') else pd.read_excel(filepath)
    except: return rates
        
    wt_col = df.columns[0]
    for _, row in df.iterrows():
        wt_str = str(row[wt_col]).lower()
        if 'oz' in wt_str: wt = float(re.sub(r'ozs?', '', wt_str).strip()) / 16.0
        elif 'lb' in wt_str: wt = float(re.sub(r'lbs?', '', wt_str).strip())
        else:
            try: wt = float(wt_str)
            except: continue
        wt = round(wt, 4)
        for col in df.columns:
            if 'zone' in col.lower():
                match = re.search(r'\d+', col)
                if match:
                    z = match.group()
                    try: rates[(z, wt)] = float(str(row[col]).replace('$','').replace(',',''))
                    except: pass
    return rates

def load_sf_rates(filepath):
    rates = {}
    if not os.path.exists(filepath): return rates
    try: 
        df = pd.read_csv(filepath) if filepath.lower().endswith('.csv') else pd.read_excel(filepath)
    except: return rates
        
    wt_col = df.columns[0] 
    for _, row in df.iterrows():
        wt_str = str(row[wt_col]).lower()
        if 'oz' in wt_str: wt = float(re.sub(r'ozs?', '', wt_str).strip()) / 16.0
        elif 'lb' in wt_str: wt = float(re.sub(r'lbs?', '', wt_str).strip())
        else:
            try: wt = float(wt_str)
            except: continue
        wt = round(wt, 4)
        for col in df.columns:
            if 'zone' in col.lower():
                match = re.search(r'\d+', col)
                if match:
                    z = match.group()
                    try: rates[(z, wt)] = float(str(row[col]).replace('$','').replace(',',''))
                    except: pass
    return rates