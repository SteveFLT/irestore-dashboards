import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import os

from config import OUTPUT_DIR

try:
    import plotly.express as px
    plotly_available = True
except ImportError:
    plotly_available = False

ZIP_URL = "https://gist.githubusercontent.com/erichurst/7882666/raw/5bdc46db47d9515269ab12ed6fb2850377fd869e/US%2520Zip%2520Codes%2520from%25202013%2520Government%2520Data"
GEOJSON_URL = "https://raw.githubusercontent.com/PublicaMundi/MappingAPI/master/data/geojson/us-states.json"

def get_zip_coords():
    zip_df = pd.read_csv(ZIP_URL, dtype={'ZIP': str})
    zip_df['ZIP'] = zip_df['ZIP'].str.zfill(5)
    return zip_df

def apply_plotly_dark_map(fig):
    fig.update_layout(
        paper_bgcolor='#0f172a',
        font=dict(color='#e2e8f0', family="Inter, -apple-system, sans-serif"),
        geo=dict(bgcolor='#0f172a', lakecolor='#0f172a', landcolor='#1e293b', subunitcolor='#475569', showlakes=True, showsubunits=True),
        margin={"r":0,"t":50,"l":0,"b":0},
        hoverlabel=dict(bgcolor="#1e293b", font=dict(size=13, family="Inter, -apple-system, sans-serif", color="white"), bordercolor="#334155")
    )
    return fig

def create_volume_heatmap(df):
    print("Generating Domestic Volume Bubble Map...")
    try:
        map_df = df.dropna(subset=['std_zip', 'Zone']).copy()
        map_df = map_df[map_df['std_country'] == 'US']
        if map_df.empty: return
        
        vol_df = map_df.groupby('std_zip').size().reset_index(name='Volume')
        meta_df = map_df[['std_zip', 'Zone', 'std_city']].drop_duplicates(subset=['std_zip'])
        vol_df = pd.merge(vol_df, meta_df, on='std_zip', how='left')
        vol_df['Zone'] = vol_df['Zone'].astype(str)
        vol_df = vol_df.sort_values('Zone')
        
        zip_df = get_zip_coords()
        plot_df = pd.merge(vol_df, zip_df, left_on='std_zip', right_on='ZIP', how='inner')
        static_map_df = plot_df[(plot_df['LNG'] >= -125) & (plot_df['LNG'] <= -65) & (plot_df['LAT'] >= 25) & (plot_df['LAT'] <= 50)]
        
        if not static_map_df.empty:
            try:
                import geopandas as gpd
                fig, ax = plt.subplots(figsize=(10, 6))
                us = gpd.read_file(GEOJSON_URL)
                us = us[~us['name'].isin(['Alaska', 'Hawaii', 'Puerto Rico'])]
                us.plot(ax=ax, facecolor='#1e293b', edgecolor='#475569', linewidth=1)
                sns.scatterplot(data=static_map_df, x='LNG', y='LAT', hue='Zone', size='Volume', sizes=(10, 500), palette='viridis', alpha=0.6, edgecolor='white', linewidth=0.2, ax=ax)
                ax.set_xlim([-125, -66.5])
                ax.set_ylim([24, 50])
                plt.axis('off')
                plt.tight_layout()
                plt.savefig(os.path.join(OUTPUT_DIR, '17_volume_heatmap_geopandas.png'), dpi=300, transparent=True)
                plt.close(fig)
            except ImportError: pass

        if plotly_available:
            fig = px.scatter_geo(plot_df, lat='LAT', lon='LNG', color='Zone', size='Volume', hover_name='std_city', hover_data={'LAT': False, 'LNG': False, 'std_zip': True, 'Zone': True, 'Volume': True}, scope='usa', title='US Domestic Volume by ZIP & Zone', color_discrete_sequence=px.colors.qualitative.Prism, opacity=0.7, size_max=40)
            apply_plotly_dark_map(fig).write_html(os.path.join(OUTPUT_DIR, '17_volume_heatmap_interactive.html'))
    except Exception as e: print(f"Error generating volume heatmap: {e}")

def render_cost_heatmap(df, zone_col, cost_col, title, prefix, fallback_origin='CA'):
    print(f"Generating Cost Heatmap ({prefix})...")
    try:
        map_df = df.dropna(subset=['std_zip', 'Zone', 'std_cost', zone_col]).copy()
        map_df = map_df[map_df['std_country'] == 'US']
        if map_df.empty: return

        zone_avg = map_df.groupby('Zone')['std_cost'].mean().reset_index()
        zone_avg.rename(columns={'std_cost': 'Projected_Avg_Cost', 'Zone': 'Matched_Zone'}, inplace=True)
        zone_avg['Projected_Avg_Cost'] = zone_avg['Projected_Avg_Cost'].round(2)
        zone_avg['Matched_Zone'] = zone_avg['Matched_Zone'].astype(str)
        
        plot_df = map_df[['std_zip', zone_col, 'std_city']].drop_duplicates(subset=['std_zip'])
        plot_df[zone_col] = plot_df[zone_col].astype(str)
        
        zip_df = get_zip_coords()
        plot_df = pd.merge(plot_df, zip_df, left_on='std_zip', right_on='ZIP', how='inner')
        plot_df = pd.merge(plot_df, zone_avg, left_on=zone_col, right_on='Matched_Zone', how='left')
        plot_df = plot_df.dropna(subset=['Projected_Avg_Cost'])

        static_map_df = plot_df[(plot_df['LNG'] >= -125) & (plot_df['LNG'] <= -65) & (plot_df['LAT'] >= 25) & (plot_df['LAT'] <= 50)]

        if not static_map_df.empty:
            try:
                import geopandas as gpd
                fig, ax = plt.subplots(figsize=(10, 6))
                us = gpd.read_file(GEOJSON_URL)
                us = us[~us['name'].isin(['Alaska', 'Hawaii', 'Puerto Rico'])]
                us.plot(ax=ax, facecolor='#1e293b', edgecolor='#475569', linewidth=1)
                sns.scatterplot(data=static_map_df, x='LNG', y='LAT', hue='Projected_Avg_Cost', palette='YlOrRd', s=20, alpha=0.8, edgecolor='none', ax=ax)
                ax.set_xlim([-125, -66.5])
                ax.set_ylim([24, 50])
                plt.axis('off')
                plt.tight_layout()
                plt.savefig(os.path.join(OUTPUT_DIR, f'{prefix}_avg_cost_heatmap_geopandas.png'), dpi=300, transparent=True)
                plt.close(fig)
            except ImportError: pass

        if plotly_available:
            fig = px.scatter_geo(plot_df, lat='LAT', lon='LNG', color='Projected_Avg_Cost', hover_name='std_city', hover_data={'LAT': False, 'LNG': False, 'std_zip': True, zone_col: True, 'Projected_Avg_Cost': ':$,.2f'}, scope='usa', title=title, color_continuous_scale="YlOrRd", opacity=0.7, size_max=10)
            fig.update_coloraxes(colorbar_tickformat="$,.2f")
            apply_plotly_dark_map(fig).write_html(os.path.join(OUTPUT_DIR, f'{prefix}_avg_cost_heatmap_interactive.html'))
    except Exception as e: print(f"Error generating cost heatmap {prefix}: {e}")

def create_avg_cost_heatmap(df):
    render_cost_heatmap(df, 'Zone', 'std_cost', 'Average Shipping Cost by Zone (Excl. Costco)', '7')

def create_masonhub_cost_heatmap(df):
    render_cost_heatmap(df, 'masonhub zone', 'Projected_Optimal_Cost', 'Projected Shipping Cost based on Masonhub Zones', '8_masonhub')

def create_redstag_cost_heatmap(df):
    render_cost_heatmap(df, 'redstag zone', 'Projected_Optimal_Cost_TN', 'Projected Shipping Cost based on Red Stag Zones', '8_redstag')

def create_shipfusion_cost_heatmap(df):
    render_cost_heatmap(df, 'shipfusion zone', 'Projected_Optimal_Cost_SF', 'Projected Shipping Cost based on ShipFusion Zones', '8_shipfusion')

def render_dual_warehouse_map(df, opt_col, opt_cost_col, title, prefix, palette_map):
    print(f"Generating Dual-Warehouse Allocation Map ({prefix})...")
    try:
        if f'Optimal_Warehouse{opt_col}' not in df.columns: return
            
        map_df = df.dropna(subset=['std_zip', f'Optimal_Warehouse{opt_col}']).copy()
        map_df = map_df[map_df['std_country'] == 'US']
        if map_df.empty: return

        zip_df = get_zip_coords()
        plot_df = map_df[['std_zip', f'Optimal_Warehouse{opt_col}', f'Optimal_Zone{opt_col}', 'std_city', opt_cost_col]].drop_duplicates(subset=['std_zip'])
        plot_df = pd.merge(plot_df, zip_df, left_on='std_zip', right_on='ZIP', how='inner')

        static_map_df = plot_df[(plot_df['LNG'] >= -125) & (plot_df['LNG'] <= -65) & (plot_df['LAT'] >= 25) & (plot_df['LAT'] <= 50)]

        if not static_map_df.empty:
            try:
                import geopandas as gpd
                fig, ax = plt.subplots(figsize=(10, 6))
                us = gpd.read_file(GEOJSON_URL)
                us = us[~us['name'].isin(['Alaska', 'Hawaii', 'Puerto Rico'])]
                us.plot(ax=ax, facecolor='#1e293b', edgecolor='#475569', linewidth=1)
                sns.scatterplot(data=static_map_df, x='LNG', y='LAT', hue=f'Optimal_Warehouse{opt_col}', palette=palette_map, s=20, alpha=0.8, edgecolor='none', ax=ax)
                ax.set_xlim([-125, -66.5])
                ax.set_ylim([24, 50])
                plt.axis('off')
                plt.tight_layout()
                plt.savefig(os.path.join(OUTPUT_DIR, f'9_dual_warehouse_allocation_map{opt_col.lower()}_geopandas.png'), dpi=300, transparent=True)
                plt.close(fig)
            except ImportError: pass

        if plotly_available:
            fig = px.scatter_geo(plot_df, lat='LAT', lon='LNG', color=f'Optimal_Warehouse{opt_col}', hover_name='std_city', hover_data={'LAT': False, 'LNG': False, 'std_zip': True, f'Optimal_Zone{opt_col}': True, opt_cost_col: ':$,.2f'}, scope='usa', title=title, color_discrete_map=palette_map, opacity=0.7, size_max=10)
            apply_plotly_dark_map(fig).write_html(os.path.join(OUTPUT_DIR, f'9_dual_warehouse_allocation_map{opt_col.lower()}_interactive.html'))
    except Exception as e: print(f"Error generating dual-warehouse map {prefix}: {e}")

def create_dual_warehouse_heatmap(df):
    render_dual_warehouse_map(df, '', 'Projected_Optimal_Cost', 'Optimal Warehouse Fulfillment Allocation (CA vs PA)', '', {'CA (90638)': '#ef4444', 'PA (MasonHub)': '#3b82f6'})

def create_dual_warehouse_heatmap_tn(df):
    render_dual_warehouse_map(df, '_TN', 'Projected_Optimal_Cost_TN', 'Optimal Warehouse Fulfillment Allocation (CA vs TN)', '_tn', {'CA (90638)': '#ef4444', 'TN (Red Stag)': '#10b981'})

def create_dual_warehouse_heatmap_sf(df):
    render_dual_warehouse_map(df, '_SF', 'Projected_Optimal_Cost_SF', 'Optimal Warehouse Fulfillment Allocation (CA vs ShipFusion)', '_sf', {'CA (90638)': '#ef4444', 'PA (ShipFusion)': '#8b5cf6'})

def render_dual_warehouse_zone_map(df, opt_col, opt_cost_col, prefix):
    print(f"Generating Dual-Warehouse Zone Map ({prefix})...")
    try:
        if f'Optimal_Zone{opt_col}' not in df.columns: return
            
        map_df = df.dropna(subset=['std_zip', f'Optimal_Zone{opt_col}']).copy()
        map_df = map_df[map_df['std_country'] == 'US']
        
        col_num = f'Optimal_Zone{opt_col}_Num'
        map_df[col_num] = pd.to_numeric(map_df[f'Optimal_Zone{opt_col}'], errors='coerce')
        map_df = map_df.dropna(subset=[col_num])

        zip_df = get_zip_coords()
        plot_df = map_df[['std_zip', f'Optimal_Warehouse{opt_col}', col_num, 'std_city', opt_cost_col]].drop_duplicates(subset=['std_zip'])
        plot_df = pd.merge(plot_df, zip_df, left_on='std_zip', right_on='ZIP', how='inner')

        static_map_df = plot_df[(plot_df['LNG'] >= -125) & (plot_df['LNG'] <= -65) & (plot_df['LAT'] >= 25) & (plot_df['LAT'] <= 50)]

        if not static_map_df.empty:
            try:
                import geopandas as gpd
                fig, ax = plt.subplots(figsize=(10, 6))
                us = gpd.read_file(GEOJSON_URL)
                us = us[~us['name'].isin(['Alaska', 'Hawaii', 'Puerto Rico'])]
                us.plot(ax=ax, facecolor='#1e293b', edgecolor='#475569', linewidth=1)
                sns.scatterplot(data=static_map_df, x='LNG', y='LAT', hue=col_num, palette='viridis', s=20, alpha=0.8, edgecolor='none', ax=ax)
                ax.set_xlim([-125, -66.5])
                ax.set_ylim([24, 50])
                plt.axis('off')
                plt.tight_layout()
                plt.savefig(os.path.join(OUTPUT_DIR, f'9b_dual_warehouse_zone_gradient_map{opt_col.lower()}_geopandas.png'), dpi=300, transparent=True)
                plt.close(fig)
            except ImportError: pass

        if plotly_available:
            fig = px.scatter_geo(plot_df, lat='LAT', lon='LNG', color=col_num, hover_name='std_city', hover_data={'LAT': False, 'LNG': False, 'std_zip': True, f'Optimal_Warehouse{opt_col}': True, opt_cost_col: ':$,.2f'}, scope='usa', title=f'Optimal Warehouse Fulfillment Zones (Strategy {prefix})', color_continuous_scale="Viridis", opacity=0.7, size_max=10)
            apply_plotly_dark_map(fig).write_html(os.path.join(OUTPUT_DIR, f'9b_dual_warehouse_zone_gradient_map{opt_col.lower()}_interactive.html'))
    except Exception as e: print(f"Error generating dual-warehouse zone map {prefix}: {e}")

def create_dual_warehouse_zone_heatmap(df):
    render_dual_warehouse_zone_map(df, '', 'Projected_Optimal_Cost', '')

def create_dual_warehouse_zone_heatmap_tn(df):
    render_dual_warehouse_zone_map(df, '_TN', 'Projected_Optimal_Cost_TN', '_tn')

def create_dual_warehouse_zone_heatmap_sf(df):
    render_dual_warehouse_zone_map(df, '_SF', 'Projected_Optimal_Cost_SF', '_sf')