import pandas as pd
import os

from config import BASE_DIR, OUTPUT_DIR
from data_processing import (
    ingest_and_combine_bases,
    ingest_historical_2024,
    prep_details,
    perform_fallback_merge,
    apply_zone_mapping,
    load_mh_rates,
    load_rs_rates,
    load_sf_rates
)
from modeling import apply_dual_warehouse_model
from kpi_engine import generate_kpis

# These modules will be generated in the next step:
from charts import create_charts, create_yoy_charts, create_q4_diagnostics
from maps import (
    create_avg_cost_heatmap,
    create_masonhub_cost_heatmap,
    create_redstag_cost_heatmap,
    create_shipfusion_cost_heatmap,
    create_dual_warehouse_heatmap,
    create_dual_warehouse_zone_heatmap,
    create_dual_warehouse_heatmap_tn,
    create_dual_warehouse_zone_heatmap_tn,
    create_dual_warehouse_heatmap_sf,
    create_dual_warehouse_zone_heatmap_sf,
    create_volume_heatmap
)

# ==========================================
# 6. MAIN PIPELINE ORCHESTRATOR
# ==========================================
def main():
    bases = [os.path.join(BASE_DIR, 'shopify.csv'), os.path.join(BASE_DIR, 'fulfil.csv')]
    details = [
        os.path.join(BASE_DIR, 'supplemental1.csv'), 
        os.path.join(BASE_DIR, 'supplemental2.csv'), 
        os.path.join(BASE_DIR, 'ups.csv'), 
        os.path.join(BASE_DIR, 'usps.csv'),
        os.path.join(BASE_DIR, 'dhl.csv')
    ]
    zone_file_90638 = os.path.join(BASE_DIR, 'USPS_Zone_Chart_90638_Final.csv')
    zone_file_18705 = os.path.join(BASE_DIR, 'USPS_Zone_Chart_187_Origin_Final.csv')
    zone_file_379 = os.path.join(BASE_DIR, 'USPS_Zone_Chart_379_Origin_Standard.csv')
    zone_file_174 = os.path.join(BASE_DIR, 'USPS_Zone_Chart_174_Origin_Standard.csv')
    hist_2024_ss_file = os.path.join(BASE_DIR, '2024_Shipstation.csv')
    hist_2024_sh_file = os.path.join(BASE_DIR, '2024_Shopify.csv')
    
    # Run pipeline
    base_df = ingest_and_combine_bases(bases[0], bases[1])
    detail_df = prep_details(details)
    final_2025_df = perform_fallback_merge(base_df, detail_df)
    
    # Filter 2025 Data
    if 'std_date' in final_2025_df.columns:
        final_2025_df['std_date'] = pd.to_datetime(final_2025_df['std_date'], errors='coerce', utc=True).dt.tz_localize(None)
        initial_len = len(final_2025_df)
        final_2025_df = final_2025_df[final_2025_df['std_date'].dt.year == 2025].copy()
        print(f"Filtered out {initial_len - len(final_2025_df)} records that were not shipped in 2025.")
    
    # Apply Zone Mappings for 2025
    final_2025_df = apply_zone_mapping(final_2025_df, zone_file_90638, output_col='Zone')
    final_2025_df = apply_zone_mapping(final_2025_df, zone_file_18705, output_col='masonhub zone')
    final_2025_df = apply_zone_mapping(final_2025_df, zone_file_379, output_col='redstag zone')
    final_2025_df = apply_zone_mapping(final_2025_df, zone_file_174, output_col='shipfusion zone')
    
    # Load Rate Cards
    mh_rate_file = os.path.join(BASE_DIR, 'MasonHub_RateCard.xlsx')
    rs_rate_file = os.path.join(BASE_DIR, 'RedStag_RateCard.xlsx')
    sf_rate_file = os.path.join(BASE_DIR, 'ShipFusion_RateCard.xlsx')
    
    mh_rates_dict = load_mh_rates(mh_rate_file)
    rs_rates_dict = load_rs_rates(rs_rate_file)
    sf_rates_dict = load_sf_rates(sf_rate_file)
    
    # Apply Dual Warehouse Optimization Model to 2025
    final_2025_df = apply_dual_warehouse_model(final_2025_df, mh_rates_dict, rs_rates_dict, sf_rates_dict)
    
    # Ingest 2024 Data 
    df_2024 = ingest_historical_2024(hist_2024_ss_file, hist_2024_sh_file)
    if not df_2024.empty and 'std_date' in df_2024.columns:
        df_2024['std_date'] = pd.to_datetime(df_2024['std_date'], errors='coerce', utc=True).dt.tz_localize(None)
        df_2024 = df_2024[df_2024['std_date'].dt.year == 2024].copy()
    
    # Combine everything for master export & YoY charts
    master_df = pd.concat([final_2025_df, df_2024], ignore_index=True)
    
    # Save FULL final dataset (including Costco and 2024)
    output_path = os.path.join(OUTPUT_DIR, 'final_shipping_dataset.csv')
    master_df.to_csv(output_path, index=False)
    print(f"Dataset compiled and saved to: {output_path}")
    
    # Generate KPIs for 2025 (and export JS for HTML Dashboard)
    generate_kpis(final_2025_df, df_2024)
    
    # Generate YoY Charts & Deep Dive Diagnostics
    if not df_2024.empty:
        create_yoy_charts(master_df)
        create_q4_diagnostics(master_df)

    # ---------------------------------------------------------
    # GENERATE GEOGRAPHIC MAPS (INCLUDES ZONES 9 & A) - 2025 Only
    # ---------------------------------------------------------
    print("Generating Geographic Maps (including Zones 9 & A)...")
    create_volume_heatmap(final_2025_df)
    create_dual_warehouse_heatmap(final_2025_df)
    create_dual_warehouse_zone_heatmap(final_2025_df)
    create_dual_warehouse_heatmap_tn(final_2025_df)
    create_dual_warehouse_zone_heatmap_tn(final_2025_df)
    create_dual_warehouse_heatmap_sf(final_2025_df)
    create_dual_warehouse_zone_heatmap_sf(final_2025_df)
    
    # Pass cost-filtered df to cost-specific heatmaps
    full_cost_filtered_df = final_2025_df[final_2025_df['Order_Channel'] != 'Costco'].copy()
    create_avg_cost_heatmap(full_cost_filtered_df)
    create_masonhub_cost_heatmap(full_cost_filtered_df)
    create_redstag_cost_heatmap(full_cost_filtered_df)
    create_shipfusion_cost_heatmap(full_cost_filtered_df)

    # ---------------------------------------------------------
    # EXCLUDE OUTLIER ZONES FOR STANDARD CHARTS - 2025 Only
    # ---------------------------------------------------------
    # Exclude outlier Zones 9 and A from all standard visualizations to prevent skewing
    print("Excluding outlier Zones 9 and A for standard charts...")
    viz_df = final_2025_df[~final_2025_df['Zone'].astype(str).isin(['9', 'A', '9.0'])].copy()
    if 'masonhub zone' in viz_df.columns:
        viz_df = viz_df[~viz_df['masonhub zone'].astype(str).isin(['9', 'A', '9.0'])].copy()
    if 'redstag zone' in viz_df.columns:
        viz_df = viz_df[~viz_df['redstag zone'].astype(str).isin(['9', 'A', '9.0'])].copy()

    # Generate static & interactive standard visualizations using clean subset
    create_charts(viz_df, df_2024)
    
    print("Success! Process complete.")

if __name__ == "__main__":
    main()