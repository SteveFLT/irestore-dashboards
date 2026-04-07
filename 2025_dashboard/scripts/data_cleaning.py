import pandas as pd
import numpy as np
import re

# ==========================================
# TEXT & FORMAT CLEANING FUNCTIONS
# ==========================================
def clean_order(val):
    if pd.isna(val) or str(val).strip().lower() == 'nan': return None
    v = str(val).strip().upper()
    if v.endswith('.0'): v = v[:-2]
    v = re.sub(r'^[#E]+', '', v)
    return v if v else None

def clean_tracking(val):
    if pd.isna(val) or str(val).strip().lower() == 'nan': return None
    v = str(val).strip().upper()
    if v.endswith('.0'): v = v[:-2]
    return v if v else None

def clean_zip(val):
    if pd.isna(val) or str(val).strip().lower() == 'nan': return None
    v = str(val).strip().upper()
    v = v.split('.')[0]
    v = v.split('-')[0]
    return v[:5] if v else None

def clean_cost(val):
    if pd.isna(val) or str(val).strip().lower() == 'nan': return 0.0
    v = str(val).replace('$', '').replace(',', '').strip()
    try: return abs(float(v))
    except: return 0.0

def clean_weight(val):
    if pd.isna(val) or str(val).strip().lower() == 'nan' or val is None: return np.nan
    v = str(val).strip().lower()
    if 'lb' in v or 'oz' in v:
        parts = re.findall(r'\d+\.?\d*', v)
        if len(parts) >= 2: return float(parts[0]) + (float(parts[1]) / 16.0)
        elif len(parts) == 1:
            if 'oz' in v and 'lb' not in v: return float(parts[0]) / 16.0
            return float(parts[0])
    match = re.search(r'\d+\.?\d*', v)
    if match:
        try: return abs(float(match.group()))
        except: return np.nan
    return np.nan

def clean_carrier(val):
    if pd.isna(val) or str(val).strip().lower() == 'nan': return None
    v = str(val).strip().upper()
    if 'USPS' in v: return 'USPS'
    if 'UPS' in v: return 'UPS'
    if 'DHL' in v: return 'DHL'
    if 'FEDEX' in v: return 'FEDEX'
    return v

def clean_city(val):
    if pd.isna(val) or str(val).strip().lower() == 'nan': return None
    return str(val).strip().title()

def clean_country(val):
    if pd.isna(val) or str(val).strip().lower() == 'nan': return None
    v = str(val).strip().upper()
    if v in ['UNITED STATES', 'USA', 'UNITED STATES OF America', 'US']: return 'US'
    if v in ['CANADA', 'CA']: return 'CA'
    if v in ['AUSTRALIA', 'AU']: return 'AU'
    if v in ['UNITED KINGDOM', 'UK', 'GREAT BRITAIN']: return 'UK'
    return v

def clean_channel(val):
    if pd.isna(val) or str(val).strip().lower() == 'nan': return 'Unknown'
    v = str(val).strip()
    if v in ['Candid', 'Faire', 'Shopify Wholesale']: return 'Wholesale'
    if v in ['Costco', 'Costco Dropship', 'Costco Product Giveaway']: return 'Costco'
    return v