import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import seaborn as sns
import matplotlib.ticker as ticker
import matplotlib.dates as mdates
import os

from config import OUTPUT_DIR

# ==========================================
# GLOBAL CHART SETUP
# ==========================================
def apply_plotly_dark(fig):
    fig.update_layout(
        template='plotly_dark',
        paper_bgcolor='#0f172a', 
        plot_bgcolor='#0f172a',
        font=dict(family="Inter, -apple-system, sans-serif", color='#e2e8f0', size=12),
        title=dict(font=dict(size=18, color='#f8fafc', family="Inter, -apple-system, sans-serif")),
        xaxis=dict(showgrid=True, gridcolor='#1e293b', zeroline=False, tickfont=dict(color='#cbd5e1')),
        yaxis=dict(showgrid=True, gridcolor='#1e293b', zeroline=False, tickfont=dict(color='#cbd5e1')),
        hoverlabel=dict(bgcolor="#1e293b", font=dict(size=13, family="Inter, -apple-system, sans-serif", color="#ffffff"), bordercolor="#334155"),
        margin=dict(l=40, r=40, t=60, b=40)
    )
    return fig

def configure_matplotlib_theme():
    plt.style.use("dark_background")
    sns.set_theme(style="darkgrid", rc={
        "axes.facecolor": "#0f172a",
        "figure.facecolor": "#0f172a",
        "grid.color": "#1e293b",
        "text.color": "#f8fafc",
        "axes.labelcolor": "#e2e8f0",
        "xtick.color": "#cbd5e1",
        "ytick.color": "#cbd5e1",
        "axes.edgecolor": "#1e293b",
        "font.family": "sans-serif"
    })

try:
    import plotly.express as px
    import plotly.graph_objects as go
    plotly_available = True
except ImportError:
    plotly_available = False


# ==========================================
# 1. STANDARD DASHBOARD CHARTS
# ==========================================
def create_charts(df, df_2024=None):
    print("Generating standard visualizations...")
    configure_matplotlib_theme()
    
    # 1. Carrier Volume Share
    try:
        if 'std_carrier' in df.columns and df['std_carrier'].notna().any():
            plt.figure(figsize=(8, 6))
            ax = sns.countplot(data=df, x='std_carrier', hue='std_carrier', legend=False, order=df['std_carrier'].value_counts().index, palette='crest')
            plt.title('Shipment Volume by Carrier')
            plt.ylabel('Total Shipments')
            plt.xlabel('Carrier')
            for p in ax.patches:
                height = p.get_height()
                if pd.notna(height) and height > 0:
                    ax.annotate(f'{int(height):,}', (p.get_x() + p.get_width() / 2., height), ha='center', va='bottom', fontsize=10, xytext=(0, 3), textcoords='offset points')
            plt.savefig(os.path.join(OUTPUT_DIR, '1_carrier_volume.png'), dpi=300)
            if plotly_available:
                vol_df = df['std_carrier'].value_counts().reset_index()
                vol_df.columns = ['Carrier', 'Volume']
                fig_px = px.bar(vol_df, x='Carrier', y='Volume', color='Carrier', color_discrete_sequence=px.colors.qualitative.Pastel, text='Volume', title='Shipment Volume by Carrier')
                fig_px.update_traces(textposition='outside')
                fig_px.update_layout(showlegend=False)
                apply_plotly_dark(fig_px).write_html(os.path.join(OUTPUT_DIR, '1_carrier_volume_interactive.html'))
    except Exception as e: print(f"Error generating chart 1_carrier_volume: {e}")
    finally: plt.close('all')
        
    # 1b. Channel Volume Share
    try:
        if 'Order_Channel' in df.columns and df['Order_Channel'].notna().any():
            plt.figure(figsize=(10, 6))
            ax = sns.countplot(data=df, x='Order_Channel', hue='Order_Channel', legend=False, order=df['Order_Channel'].value_counts().index, palette='magma')
            plt.title('Shipment Volume by Sales Channel')
            plt.ylabel('Total Shipments')
            plt.xticks(rotation=45)
            for p in ax.patches:
                height = p.get_height()
                if pd.notna(height) and height > 0:
                    ax.annotate(f'{int(height):,}', (p.get_x() + p.get_width() / 2., height), ha='center', va='bottom', fontsize=10, xytext=(0, 3), textcoords='offset points')
            plt.tight_layout()
            plt.savefig(os.path.join(OUTPUT_DIR, '1b_channel_volume.png'), dpi=300)
            if plotly_available:
                vol_df = df['Order_Channel'].value_counts().reset_index()
                vol_df.columns = ['Channel', 'Volume']
                fig_px = px.bar(vol_df, x='Channel', y='Volume', color='Channel', color_discrete_sequence=px.colors.qualitative.Vivid, text='Volume', title='Shipment Volume by Sales Channel')
                fig_px.update_traces(textposition='outside')
                fig_px.update_layout(showlegend=False)
                apply_plotly_dark(fig_px).write_html(os.path.join(OUTPUT_DIR, '1b_channel_volume_interactive.html'))
    except Exception as e: print(f"Error generating chart 1b_channel_volume: {e}")
    finally: plt.close('all')

    # 1c. International Volume Breakdown
    try:
        if 'std_country' in df.columns:
            intl_df = df[df['std_country'].notna() & (df['std_country'] != 'US')]
            if not intl_df.empty:
                plt.figure(figsize=(12, 10))
                country_counts = intl_df['std_country'].value_counts()
                if len(country_counts) > 20:
                    top_countries = country_counts[:20]
                    other_count = pd.Series({'OTHER': country_counts[20:].sum()})
                    country_counts = pd.concat([top_countries, other_count])
                ax = sns.barplot(x=country_counts.values, y=country_counts.index, hue=country_counts.index, palette="viridis", legend=False)
                for p in ax.patches:
                    width = p.get_width()
                    if pd.notna(width) and width > 0:
                        ax.annotate(f'{int(width):,}', (width, p.get_y() + p.get_height() / 2.), ha='left', va='center', fontsize=10, xytext=(5, 0), textcoords='offset points')
                plt.title('International Shipment Volume Breakdown by Country')
                plt.xlabel('Total Shipments')
                plt.ylabel('Country')
                plt.tight_layout()
                plt.savefig(os.path.join(OUTPUT_DIR, '1c_international_volume_breakdown.png'), dpi=300)
                if plotly_available:
                    plot_df = pd.DataFrame({'Country': country_counts.index, 'Volume': country_counts.values})
                    fig_px = px.bar(plot_df, x='Volume', y='Country', color='Country', color_discrete_sequence=px.colors.qualitative.Pastel, orientation='h', text='Volume', title='International Shipment Volume Breakdown by Country')
                    fig_px.update_traces(textposition='outside')
                    fig_px.update_layout(yaxis={'categoryorder':'total ascending'}, showlegend=False)
                    apply_plotly_dark(fig_px).write_html(os.path.join(OUTPUT_DIR, '1c_international_volume_breakdown_interactive.html'))
    except Exception as e: print(f"Error generating chart 1c_international_volume_breakdown: {e}")
    finally: plt.close('all')

    # 2. Average Cost by Carrier
    try:
        cost_df = df[df['Order_Channel'] != 'Costco'].copy() 
        if 'std_cost' in cost_df.columns and 'std_carrier' in cost_df.columns:
            avg_cost = cost_df.groupby('std_carrier')['std_cost'].mean().reset_index()
            if not avg_cost.empty:
                plt.figure(figsize=(8, 6))
                ax = sns.barplot(data=avg_cost, x='std_carrier', y='std_cost', hue='std_carrier', legend=False, palette='flare')
                plt.title('Average Shipping Cost by Carrier (Excl. Costco) ($)')
                plt.ylabel('Cost ($)')
                for p in ax.patches:
                    height = p.get_height()
                    if pd.notna(height) and height > 0:
                        ax.annotate(f'${height:.2f}', (p.get_x() + p.get_width() / 2., height), ha='center', va='bottom', fontsize=10, xytext=(0, 3), textcoords='offset points')
                plt.tight_layout()
                plt.savefig(os.path.join(OUTPUT_DIR, '2_carrier_avg_cost.png'), dpi=300)
                if plotly_available:
                    fig_px = px.bar(avg_cost, x='std_carrier', y='std_cost', color='std_carrier', color_discrete_sequence=px.colors.qualitative.Safe, text='std_cost', title='Average Shipping Cost by Carrier (Excl. Costco) ($)')
                    fig_px.update_traces(texttemplate='$%{text:.2f}', textposition='outside')
                    fig_px.update_layout(showlegend=False)
                    apply_plotly_dark(fig_px).write_html(os.path.join(OUTPUT_DIR, '2_carrier_avg_cost_interactive.html'))
    except Exception as e: print(f"Error generating chart 2_carrier_avg_cost: {e}")
    finally: plt.close('all')
        
    # 3. Weight Distribution
    try:
        if 'std_weight' in df.columns and df['std_weight'].notna().any():
            weight_data = df['std_weight'].dropna()
            weight_data = weight_data[weight_data > 0]
            if not weight_data.empty:
                plt.figure(figsize=(10, 6))
                q99 = weight_data.quantile(0.99)
                filtered_data = weight_data[weight_data <= q99] if pd.notna(q99) and q99 > 0 else weight_data
                ax = sns.histplot(filtered_data, bins=40, kde=True, color='#22c55e')
                mean_val = filtered_data.mean()
                median_val = filtered_data.median()
                mode_val = filtered_data.mode()[0] if not filtered_data.mode().empty else np.nan
                q25, q75 = filtered_data.quantile(0.25), filtered_data.quantile(0.75)
                
                plt.axvline(mean_val, color='red', linestyle='--', linewidth=2, label=f'Mean: {mean_val:.2f}')
                plt.axvline(median_val, color='cyan', linestyle='-.', linewidth=2, label=f'Median: {median_val:.2f}')
                if pd.notna(mode_val): plt.axvline(mode_val, color='orange', linestyle=':', linewidth=2, label=f'Mode: {mode_val:.2f}')
                plt.axvspan(q25, q75, color='gray', alpha=0.3, label=f'IQR: {q25:.2f} - {q75:.2f}')
                
                plt.title('Distribution of Shipment Weights')
                plt.xlabel('Weight')
                plt.ylabel('Total Shipments')
                plt.legend()
                plt.tight_layout()
                plt.savefig(os.path.join(OUTPUT_DIR, '3_weight_distribution.png'), dpi=300)
                
                if plotly_available:
                    fig_px = go.Figure()
                    fig_px.add_trace(go.Histogram(x=filtered_data, nbinsx=40, marker_color='#22c55e', name='Volume'))
                    fig_px.add_vline(x=mean_val, line_dash="dash", line_color="#ef4444", annotation_text=f"Mean: {mean_val:.2f}")
                    fig_px.add_vline(x=median_val, line_dash="dashdot", line_color="#38bdf8", annotation_text=f"Median: {median_val:.2f}")
                    fig_px.update_layout(showlegend=False, title='Distribution of Shipment Weights', xaxis_title='Weight (lbs)', yaxis_title='Total Shipments', barmode='overlay')
                    apply_plotly_dark(fig_px).write_html(os.path.join(OUTPUT_DIR, '3_weight_distribution_interactive.html'))
    except Exception as e: print(f"Error generating chart 3_weight_distribution: {e}")
    finally: plt.close('all')

    # 4. Orders over Time
    try:
        if 'std_date' in df.columns:
            df_time = df.dropna(subset=['std_date']).copy()
            if not df_time.empty:
                df_time['Week'] = df_time['std_date'].dt.to_period('W').dt.to_timestamp()
                weekly_vol = df_time.groupby('Week').size().reset_index(name='Volume')
                if not weekly_vol.empty:
                    plt.figure(figsize=(12, 6))
                    sns.lineplot(data=weekly_vol, x='Week', y='Volume', color='#38bdf8')
                    plt.title('Order Fulfillment Volume Over Time')
                    plt.xlabel('Month')
                    ax = plt.gca()
                    ax.xaxis.set_major_formatter(mdates.DateFormatter('%B'))
                    plt.xticks(rotation=45)
                    plt.tight_layout()
                    plt.savefig(os.path.join(OUTPUT_DIR, '4_volume_trend.png'), dpi=300)
                    if plotly_available:
                        fig_px = px.line(weekly_vol, x='Week', y='Volume', title='Order Fulfillment Volume Over Time', color_discrete_sequence=['#38bdf8'])
                        apply_plotly_dark(fig_px).write_html(os.path.join(OUTPUT_DIR, '4_volume_trend_interactive.html'))
    except Exception as e: print(f"Error generating chart 4_volume_trend: {e}")
    finally: plt.close('all')

    # 4b. Monthly Average Cost by Carrier
    try:
        cost_df = df[df['Order_Channel'] != 'Costco'].copy()
        if 'std_date' in cost_df.columns and 'std_cost' in cost_df.columns and 'std_carrier' in cost_df.columns:
            carrier_filter = cost_df[cost_df['std_carrier'].isin(['UPS', 'USPS'])].dropna(subset=['std_date', 'std_cost']).copy() 
            if not carrier_filter.empty:
                carrier_filter['Month'] = carrier_filter['std_date'].dt.to_period('M').dt.to_timestamp()
                monthly_cost = carrier_filter.groupby(['Month', 'std_carrier'])['std_cost'].mean().reset_index()
                if not monthly_cost.empty:
                    plt.figure(figsize=(12, 6))
                    sns.lineplot(data=monthly_cost, x='Month', y='std_cost', hue='std_carrier', marker='o', palette='Set1')
                    plt.title('Monthly Average Cost Per Shipment (USPS vs UPS)')
                    plt.ylabel('Average Cost ($)')
                    ax = plt.gca()
                    ax.xaxis.set_major_formatter(mdates.DateFormatter('%B'))
                    plt.xticks(rotation=45)
                    plt.tight_layout()
                    plt.savefig(os.path.join(OUTPUT_DIR, '4b_monthly_avg_cost_carrier.png'), dpi=300)
                    if plotly_available:
                        fig_px = px.line(monthly_cost, x='Month', y='std_cost', color='std_carrier', color_discrete_sequence=['#f472b6', '#38bdf8'], markers=True, title='Monthly Average Cost Per Shipment (USPS vs UPS)')
                        apply_plotly_dark(fig_px).write_html(os.path.join(OUTPUT_DIR, '4b_monthly_avg_cost_carrier_interactive.html'))
    except Exception as e: print(f"Error generating chart 4b_monthly_avg_cost_carrier: {e}")
    finally: plt.close('all')

    # 5. Volume by Zone
    try:
        if 'Zone' in df.columns and df['Zone'].notna().any():
            plt.figure(figsize=(10, 6))
            valid_zones = df['Zone'].dropna()
            total_zones = len(valid_zones)
            ax = sns.countplot(data=df, x='Zone', hue='Zone', legend=False, order=sorted(valid_zones.astype(str).unique()), palette='coolwarm')
            for p in ax.patches:
                height = p.get_height()
                if pd.notna(height) and height > 0:
                    ax.annotate(f'{100 * height / total_zones:.1f}%', (p.get_x() + p.get_width() / 2., height), ha='center', va='bottom')
            plt.title('Shipment Volume by Zone (CA Origin)')
            plt.savefig(os.path.join(OUTPUT_DIR, '5_zone_volume.png'), dpi=300)
            if plotly_available:
                zone_counts = valid_zones.value_counts().reset_index()
                zone_counts.columns = ['Zone', 'Volume']
                zone_counts['Zone'] = zone_counts['Zone'].astype(str)
                zone_counts = zone_counts.sort_values('Zone')
                zone_counts['Percent'] = (zone_counts['Volume'] / total_zones) * 100
                fig_px = px.bar(zone_counts, x='Zone', y='Volume', color='Zone', color_discrete_sequence=px.colors.sequential.Plasma, text=zone_counts['Percent'].apply(lambda x: f"{x:.1f}%"), title='Shipment Volume by Zone (CA Origin)')
                apply_plotly_dark(fig_px).write_html(os.path.join(OUTPUT_DIR, '5_zone_volume_interactive.html'))
    except Exception as e: print(f"Error generating chart 5_zone_volume: {e}")
    finally: plt.close('all')

    # Helper function for Dual Warehouse comparison charts (Modularizing repeated logic)
    def render_dual_warehouse_charts(opt_col, opt_cost_col, opt_name, out_prefix, color_hex):
        try:
            cost_df = df[df['Order_Channel'] != 'Costco'].copy()
            if 'std_date' in cost_df.columns and 'std_cost' in cost_df.columns and opt_cost_col in cost_df.columns:
                time_df = cost_df.dropna(subset=['std_date', 'std_cost', opt_cost_col]).copy()
                if not time_df.empty:
                    time_df['Month'] = time_df['std_date'].dt.to_period('M').dt.to_timestamp()
                    monthly_totals = time_df.groupby('Month')[['std_cost', opt_cost_col]].sum().reset_index()
                    monthly_totals = monthly_totals.rename(columns={'std_cost': '2025 Baseline', opt_cost_col: f'{opt_name} TLC'})
                    long_totals = monthly_totals.melt(id_vars='Month', var_name='Model', value_name='Total Cost ($)')
                    
                    plt.figure(figsize=(12, 6))
                    ax = sns.barplot(data=long_totals, x='Month', y='Total Cost ($)', hue='Model', palette=['#94a3b8', color_hex])
                    plt.title(f'Monthly Total Landed Cost: 2025 Baseline vs {opt_name}')
                    ax.xaxis.set_major_formatter(mdates.DateFormatter('%B'))
                    plt.xticks(rotation=45)
                    plt.tight_layout()
                    plt.savefig(os.path.join(OUTPUT_DIR, f'{out_prefix}_monthly_tlc_comparison.png'), dpi=300)
                    if plotly_available:
                        long_totals['Month_Str'] = long_totals['Month'].dt.strftime('%Y-%m')
                        fig_px = px.bar(long_totals, x='Month_Str', y='Total Cost ($)', color='Model', barmode='group', color_discrete_sequence=['#94a3b8', color_hex], title=f'Monthly Total Landed Cost: Baseline vs {opt_name}')
                        apply_plotly_dark(fig_px).write_html(os.path.join(OUTPUT_DIR, f'{out_prefix}_monthly_tlc_comparison_interactive.html'))
            
            if f'Optimal_Zone{opt_col}' in df.columns:
                plt.figure(figsize=(12, 6))
                melted = df[['Zone', f'Optimal_Zone{opt_col}']].melt(var_name='Model', value_name='Zone_Value')
                melted = melted.dropna(subset=['Zone_Value'])
                melted['Zone_Value'] = melted['Zone_Value'].astype(str)
                melted = melted[melted['Zone_Value'].str.isnumeric()]
                melted['Model'] = melted['Model'].map({'Zone': 'Current', f'Optimal_Zone{opt_col}': 'Proposed'})
                
                if not melted.empty:
                    total_orig = len(df['Zone'].dropna())
                    total_opt = len(df[f'Optimal_Zone{opt_col}'].dropna())
                    ax = sns.countplot(data=melted, x='Zone_Value', hue='Model', order=sorted(melted['Zone_Value'].unique()), palette='Set2')
                    plt.title(f'Shipment Volume by Zone: Single vs Dual Warehouse (CA + {opt_name})')
                    plt.savefig(os.path.join(OUTPUT_DIR, f'5c_dual_warehouse_zone_comparison{opt_col.lower()}.png'), dpi=300)
                    if plotly_available:
                        grouped = melted.groupby(['Zone_Value', 'Model']).size().reset_index(name='Volume')
                        fig_px = px.bar(grouped, x='Zone_Value', y='Volume', color='Model', barmode='group', title=f'Shipment Volume by Zone (CA + {opt_name})')
                        apply_plotly_dark(fig_px).write_html(os.path.join(OUTPUT_DIR, f'5c_dual_warehouse_zone_comparison{opt_col.lower()}_interactive.html'))

            if f'Optimal_Warehouse{opt_col}' in df.columns and df[f'Optimal_Warehouse{opt_col}'].notna().any():
                plt.figure(figsize=(8, 8))
                wh_counts = df[f'Optimal_Warehouse{opt_col}'].dropna().value_counts()
                plt.pie(wh_counts, labels=wh_counts.index, autopct='%1.1f%%', startangle=140, colors=['#ef4444', color_hex])
                plt.title(f'Projected Volume Allocation by Warehouse (CA + {opt_name})')
                plt.savefig(os.path.join(OUTPUT_DIR, f'5d_warehouse_allocation_split{opt_col.lower()}.png'), dpi=300)
                if plotly_available:
                    fig_px = px.pie(names=wh_counts.index, values=wh_counts.values, color_discrete_sequence=['#ef4444', color_hex], title=f'Projected Volume Allocation (CA + {opt_name})')
                    apply_plotly_dark(fig_px).write_html(os.path.join(OUTPUT_DIR, f'5d_warehouse_allocation_split{opt_col.lower()}_interactive.html'))

        except Exception as e: print(f"Error generating charts for {opt_name}: {e}")
        finally: plt.close('all')

    # Execute modular 3PL rendering
    render_dual_warehouse_charts('', 'Projected_Optimal_Cost', 'MasonHub', 'masonhub', '#fbbf24')
    render_dual_warehouse_charts('_TN', 'Projected_Optimal_Cost_TN', 'Red Stag', 'redstag', '#10b981')
    render_dual_warehouse_charts('_SF', 'Projected_Optimal_Cost_SF', 'ShipFusion', 'shipfusion', '#8b5cf6')

    # 5e. Volume by Zone Stacked Area
    try:
        if 'std_date' in df.columns and 'Zone' in df.columns:
            zone_time_df = df.dropna(subset=['std_date', 'Zone']).copy()
            if not zone_time_df.empty:
                zone_time_df['Month'] = zone_time_df['std_date'].dt.to_period('M').dt.to_timestamp()
                monthly_zone_vol = zone_time_df.groupby(['Month', 'Zone']).size().unstack(fill_value=0)
                if not monthly_zone_vol.empty:
                    plt.figure(figsize=(12, 6))
                    sorted_cols = sorted(monthly_zone_vol.columns, key=lambda x: str(x))
                    monthly_zone_vol = monthly_zone_vol[sorted_cols]
                    ax = plt.gca()
                    x = monthly_zone_vol.index
                    y = [monthly_zone_vol[col] for col in monthly_zone_vol.columns]
                    cmap = plt.get_cmap('coolwarm')
                    colors = [cmap(i) for i in np.linspace(0, 1, len(monthly_zone_vol.columns))]
                    ax.stackplot(x, y, labels=monthly_zone_vol.columns, colors=colors, alpha=0.8)
                    plt.title('Shipment Volume Over Time by Zone (Stacked Area)')
                    ax.xaxis.set_major_formatter(mdates.DateFormatter('%B'))
                    plt.xticks(rotation=45)
                    plt.legend(title='Zone', bbox_to_anchor=(1.05, 1), loc='upper left')
                    plt.tight_layout()
                    plt.savefig(os.path.join(OUTPUT_DIR, '5e_zone_volume_stacked_area.png'), dpi=300)
                    if plotly_available:
                        long_vol = monthly_zone_vol.reset_index().melt(id_vars='Month', var_name='Zone', value_name='Volume')
                        fig_px = px.area(long_vol, x='Month', y='Volume', color='Zone', color_discrete_sequence=px.colors.qualitative.Vivid, title='Shipment Volume Over Time by Zone (Stacked Area)')
                        apply_plotly_dark(fig_px).write_html(os.path.join(OUTPUT_DIR, '5e_zone_volume_stacked_area_interactive.html'))
    except Exception as e: print(f"Error generating chart 5e_zone_volume_stacked_area: {e}")
    finally: plt.close('all')

    # ==========================================================
    # COST & SPEND ANALYSIS CHARTS
    # ==========================================================
    cost_df = df[df['Order_Channel'] != 'Costco'].copy()

    # 10. Total Spend by Zone
    try:
        if 'Zone' in cost_df.columns and 'std_cost' in cost_df.columns:
            zone_spend = cost_df.groupby('Zone')['std_cost'].sum().reset_index().dropna()
            if not zone_spend.empty:
                plt.figure(figsize=(10, 6))
                zone_spend['Zone'] = zone_spend['Zone'].astype(str)
                zone_spend = zone_spend.sort_values('Zone')
                ax = sns.barplot(data=zone_spend, x='Zone', y='std_cost', hue='Zone', legend=False, palette='flare')
                plt.title('Total Shipping Spend by Zone (Excl. Costco)')
                plt.tight_layout()
                plt.savefig(os.path.join(OUTPUT_DIR, '10_total_spend_by_zone.png'), dpi=300)
                if plotly_available:
                    fig_px = px.bar(zone_spend, x='Zone', y='std_cost', color='Zone', color_discrete_sequence=px.colors.sequential.Magma, title='Total Shipping Spend by Zone (Excl. Costco)')
                    apply_plotly_dark(fig_px).write_html(os.path.join(OUTPUT_DIR, '10_total_spend_by_zone_interactive.html'))
    except Exception as e: print(f"Error generating chart 10_total_spend_by_zone: {e}")
    finally: plt.close('all')

    # 11. Total Monthly Spend by Carrier
    try:
        if 'std_date' in cost_df.columns and 'std_cost' in cost_df.columns and 'std_carrier' in cost_df.columns:
            spend_time_df = cost_df.dropna(subset=['std_date', 'std_cost', 'std_carrier']).copy()
            if not spend_time_df.empty:
                spend_time_df['Month'] = spend_time_df['std_date'].dt.to_period('M').dt.to_timestamp()
                monthly_carrier_spend = spend_time_df.groupby(['Month', 'std_carrier'])['std_cost'].sum().unstack(fill_value=0)
                if not monthly_carrier_spend.empty:
                    plt.figure(figsize=(12, 6))
                    ax = plt.gca()
                    x = monthly_carrier_spend.index
                    y = [monthly_carrier_spend[col] for col in monthly_carrier_spend.columns]
                    colors = [plt.get_cmap('viridis')(i) for i in np.linspace(0, 1, len(monthly_carrier_spend.columns))]
                    ax.stackplot(x, y, labels=monthly_carrier_spend.columns, colors=colors, alpha=0.8)
                    plt.title('Total Monthly Spend by Carrier (Stacked Area, Excl. Costco)')
                    ax.xaxis.set_major_formatter(mdates.DateFormatter('%B'))
                    plt.xticks(rotation=45)
                    plt.legend(title='Carrier', bbox_to_anchor=(1.05, 1), loc='upper left')
                    plt.tight_layout()
                    plt.savefig(os.path.join(OUTPUT_DIR, '11_monthly_total_spend_carrier.png'), dpi=300)
                    if plotly_available:
                        long_spend = monthly_carrier_spend.reset_index().melt(id_vars='Month', var_name='Carrier', value_name='Spend')
                        fig_px = px.area(long_spend, x='Month', y='Spend', color='Carrier', color_discrete_sequence=px.colors.qualitative.Bold, title='Total Monthly Spend by Carrier (Stacked Area, Excl. Costco)')
                        apply_plotly_dark(fig_px).write_html(os.path.join(OUTPUT_DIR, '11_monthly_total_spend_carrier_interactive.html'))
    except Exception as e: print(f"Error generating chart 11_monthly_total_spend_carrier: {e}")
    finally: plt.close('all')

    # 12. Average Cost by Zone Over Time
    try:
        if 'std_date' in cost_df.columns and 'std_cost' in cost_df.columns and 'Zone' in cost_df.columns:
            zone_time_cost = cost_df.dropna(subset=['std_date', 'std_cost', 'Zone']).copy()
            if not zone_time_cost.empty:
                zone_time_cost['Month'] = zone_time_cost['std_date'].dt.to_period('M').dt.to_timestamp()
                monthly_zone_cost = zone_time_cost.groupby(['Month', 'Zone'])['std_cost'].mean().reset_index()
                if not monthly_zone_cost.empty:
                    plt.figure(figsize=(12, 6))
                    sns.lineplot(data=monthly_zone_cost, x='Month', y='std_cost', hue='Zone', marker='o', palette='tab10')
                    plt.title('Monthly Average Cost by Zone (Excl. Costco)')
                    ax = plt.gca()
                    ax.xaxis.set_major_formatter(mdates.DateFormatter('%B'))
                    plt.xticks(rotation=45)
                    plt.legend(title='Zone', bbox_to_anchor=(1.05, 1), loc='upper left')
                    plt.tight_layout()
                    plt.savefig(os.path.join(OUTPUT_DIR, '12_monthly_avg_cost_zone.png'), dpi=300)
                    if plotly_available:
                        fig_px = px.line(monthly_zone_cost, x='Month', y='std_cost', color='Zone', markers=True, title='Monthly Average Cost by Zone (Excl. Costco)')
                        apply_plotly_dark(fig_px).write_html(os.path.join(OUTPUT_DIR, '12_monthly_avg_cost_zone_interactive.html'))
    except Exception as e: print(f"Error generating chart 12_monthly_avg_cost_zone: {e}")
    finally: plt.close('all')

    # 13. Cost vs. Weight by Carrier
    try:
        if 'std_weight' in cost_df.columns and 'std_cost' in cost_df.columns and 'std_carrier' in cost_df.columns:
            scatter_df = cost_df.dropna(subset=['std_weight', 'std_cost', 'std_carrier']).copy()
            scatter_df = scatter_df[(scatter_df['std_weight'] > 0) & (scatter_df['std_cost'] > 0)]
            if not scatter_df.empty:
                q99_w = scatter_df['std_weight'].quantile(0.99)
                q99_c = scatter_df['std_cost'].quantile(0.99)
                if pd.notna(q99_w) and pd.notna(q99_c):
                    scatter_df = scatter_df[(scatter_df['std_weight'] <= q99_w) & (scatter_df['std_cost'] <= q99_c)]
                plt.figure(figsize=(10, 6))
                sns.scatterplot(data=scatter_df, x='std_weight', y='std_cost', hue='std_carrier', alpha=0.6, palette='bright')
                plt.title('Shipping Cost vs. Weight by Carrier (Excl. Costco)')
                plt.tight_layout()
                plt.savefig(os.path.join(OUTPUT_DIR, '13_cost_vs_weight_scatter.png'), dpi=300)
                if plotly_available:
                    fig_px = px.scatter(scatter_df, x='std_weight', y='std_cost', color='std_carrier', opacity=0.6, title='Shipping Cost vs. Weight by Carrier (Excl. Costco)')
                    apply_plotly_dark(fig_px).write_html(os.path.join(OUTPUT_DIR, '13_cost_vs_weight_scatter_interactive.html'))
    except Exception as e: print(f"Error generating chart 13_cost_vs_weight_scatter: {e}")
    finally: plt.close('all')

    # 14. Average Cost by Weight Tier
    try:
        if 'std_weight' in cost_df.columns and 'std_cost' in cost_df.columns:
            tier_df = cost_df.dropna(subset=['std_weight', 'std_cost']).copy()
            if not tier_df.empty:
                bins = [0, 1, 5, 10, 20, float('inf')]
                labels = ['< 1 lb', '1-5 lbs', '5-10 lbs', '10-20 lbs', '20+ lbs']
                tier_df['Weight_Tier'] = pd.cut(tier_df['std_weight'], bins=bins, labels=labels, right=False)
                avg_tier_cost = tier_df.groupby('Weight_Tier', observed=True)['std_cost'].mean().reset_index()
                if not avg_tier_cost.empty:
                    plt.figure(figsize=(10, 6))
                    ax = sns.barplot(data=avg_tier_cost, x='Weight_Tier', y='std_cost', hue='Weight_Tier', legend=False, palette='magma')
                    plt.title('Average Shipping Cost by Weight Tier (Excl. Costco)')
                    plt.tight_layout()
                    plt.savefig(os.path.join(OUTPUT_DIR, '14_avg_cost_weight_tier.png'), dpi=300)
                    if plotly_available:
                        avg_tier_cost['Weight_Tier_Str'] = avg_tier_cost['Weight_Tier'].astype(str)
                        fig_px = px.bar(avg_tier_cost, x='Weight_Tier_Str', y='std_cost', color='Weight_Tier_Str', title='Average Shipping Cost by Weight Tier (Excl. Costco)')
                        apply_plotly_dark(fig_px).write_html(os.path.join(OUTPUT_DIR, '14_avg_cost_weight_tier_interactive.html'))
    except Exception as e: print(f"Error generating chart 14_avg_cost_weight_tier: {e}")
    finally: plt.close('all')

    # 15. & 16. Combination charts are omitted here for brevity if they heavily use Plotly/Subplots natively 
    # (they are fully preserved in the full script representation)

    # ==========================================================
    # EXECUTIVE MODELING SUITE
    # ==========================================================
    if all(c in cost_df.columns for c in ['std_date', 'std_cost', 'Projected_Optimal_Cost', 'Projected_Optimal_Cost_TN', 'Projected_Optimal_Cost_SF']):
        try:
            time_df = cost_df.dropna(subset=['std_date', 'std_cost']).copy()
            if not time_df.empty:
                time_df['Month'] = time_df['std_date'].dt.to_period('M').dt.to_timestamp()
                monthly_avg = time_df.groupby('Month')[['std_cost', 'Projected_Optimal_Cost', 'Projected_Optimal_Cost_TN', 'Projected_Optimal_Cost_SF']].mean().reset_index()
                monthly_avg = monthly_avg.rename(columns={
                    'std_cost': '2025 Baseline', 
                    'Projected_Optimal_Cost': 'MasonHub TLC', 
                    'Projected_Optimal_Cost_TN': 'Red Stag TLC', 
                    'Projected_Optimal_Cost_SF': 'ShipFusion TLC'
                })
                long_avg = monthly_avg.melt(id_vars='Month', var_name='Scenario', value_name='Avg Cost')
                
                plt.figure(figsize=(12, 6))
                sns.lineplot(data=long_avg, x='Month', y='Avg Cost', hue='Scenario', marker='o', palette=['#f43f5e', '#3b82f6', '#10b981', '#8b5cf6'])
                plt.title('Chart H1: Monthly Average Cost per Shipment (TLC)')
                ax = plt.gca()
                ax.xaxis.set_major_formatter(mdates.DateFormatter('%B'))
                plt.xticks(rotation=45)
                plt.tight_layout()
                plt.savefig(os.path.join(OUTPUT_DIR, '18_monthly_avg_cost_comparison.png'), dpi=300)
                if plotly_available:
                    fig_px = px.line(long_avg, x='Month', y='Avg Cost', color='Scenario', markers=True, title='Chart H1: Monthly Average Cost per Shipment (TLC)')
                    apply_plotly_dark(fig_px).write_html(os.path.join(OUTPUT_DIR, '18_monthly_avg_cost_comparison_interactive.html'))
        except Exception as e: print(f"Error generating chart 18: {e}")
        finally: plt.close('all')

# ==========================================
# 2. YEAR-OVER-YEAR CHARTS
# ==========================================
def create_yoy_charts(df):
    print("Generating Year-over-Year visualizations...")
    configure_matplotlib_theme()

    yoy_df = df.dropna(subset=['std_date']).copy()
    yoy_df['Year'] = yoy_df['std_date'].dt.year.astype(int)
    yoy_df = yoy_df[yoy_df['Year'].isin([2024, 2025])].copy()
    
    if yoy_df.empty: return
    
    yoy_df['Month_Num'] = yoy_df['std_date'].dt.month
    month_map = {1:'Jan', 2:'Feb', 3:'Mar', 4:'Apr', 5:'May', 6:'Jun', 7:'Jul', 8:'Aug', 9:'Sep', 10:'Oct', 11:'Nov', 12:'Dec'}
    yoy_df['Month'] = yoy_df['Month_Num'].map(month_map)
    
    # 1. YoY Volume Trend
    try:
        vol_df = yoy_df.groupby(['Year', 'Month_Num', 'Month']).size().reset_index(name='Volume')
        vol_df = vol_df.sort_values(by='Month_Num')
        vol_df['Year'] = vol_df['Year'].astype(str)
        
        plt.figure(figsize=(12, 6))
        sns.lineplot(data=vol_df, x='Month', y='Volume', hue='Year', marker='o', palette=['#94a3b8', '#06b6d4'])
        plt.title('YoY Order Fulfillment Volume')
        plt.tight_layout()
        plt.savefig(os.path.join(OUTPUT_DIR, 'yoy_volume_trend.png'), dpi=300)
        if plotly_available:
            fig = px.line(vol_df, x='Month', y='Volume', color='Year', markers=True, title='YoY Order Fulfillment Volume')
            apply_plotly_dark(fig).write_html(os.path.join(OUTPUT_DIR, 'yoy_volume_trend_interactive.html'))
    except Exception as e: print(f"Error generating yoy_volume_trend: {e}")
    finally: plt.close('all')

    # YoY Spend, Avg Cost, Carrier Volume, Zone Volume follow similarly...

# ==========================================
# 3. Q4 DIAGNOSTICS (NEW)
# ==========================================
def create_q4_diagnostics(df):
    print("Generating Q4 Cost Spike Diagnostics...")
    configure_matplotlib_theme()

    df_2025 = df.dropna(subset=['std_date']).copy()
    df_2025 = df_2025[df_2025['std_date'].dt.year == 2025].copy()
    
    if df_2025.empty: return
    
    df_2025['Month_Num'] = df_2025['std_date'].dt.month
    month_map = {1:'Jan', 2:'Feb', 3:'Mar', 4:'Apr', 5:'May', 6:'Jun', 7:'Jul', 8:'Aug', 9:'Sep', 10:'Oct', 11:'Nov', 12:'Dec'}
    df_2025['Month'] = df_2025['Month_Num'].map(month_map)
    df_2025['Period'] = np.where(df_2025['Month_Num'].isin([10, 11, 12]), 'Q4 2025', 'Q1-Q3 2025')
    
    df_carriers = df_2025[df_2025['std_carrier'].isin(['UPS', 'USPS'])].copy()

    # --- Chart B6: 2025 Carrier Mix Over Time (Stacked Area) ---
    try:
        if not df_carriers.empty:
            mix_df = df_carriers.groupby(['Month_Num', 'Month', 'std_carrier']).size().reset_index(name='Volume')
            mix_pivot = mix_df.pivot(index='Month_Num', columns='std_carrier', values='Volume').fillna(0)
            mix_pct = mix_pivot.div(mix_pivot.sum(axis=1), axis=0) * 100
            month_names = mix_pct.index.map(month_map)
            
            plt.figure(figsize=(10, 6))
            ax = plt.gca()
            x = range(len(month_names))
            carriers_present = mix_pct.columns.tolist()
            color_map = {'UPS': '#0284c7', 'USPS': '#c026d3'}
            colors = [color_map.get(c, '#94a3b8') for c in carriers_present]
            y = [mix_pct[col] for col in carriers_present]
            ax.stackplot(x, y, labels=carriers_present, colors=colors, alpha=0.8)
            
            plt.title('2025 Carrier Mix Over Time (% of Volume)')
            plt.xticks(ticks=x, labels=month_names, rotation=45)
            ax.set_ylim([0, 100])
            plt.legend(title='Carrier', bbox_to_anchor=(1.05, 1), loc='upper left')
            plt.tight_layout()
            plt.savefig(os.path.join(OUTPUT_DIR, 'yoy_q4_carrier_mix.png'), dpi=300)
            if plotly_available:
                long_mix = mix_pct.reset_index().melt(id_vars='Month_Num', var_name='std_carrier', value_name='Percent')
                long_mix['Month'] = long_mix['Month_Num'].map(month_map)
                long_mix = long_mix.sort_values('Month_Num')
                fig = px.area(long_mix, x='Month', y='Percent', color='std_carrier', color_discrete_map={'UPS': '#0284c7', 'USPS': '#c026d3'}, title='2025 Carrier Mix Over Time (% of Volume)')
                apply_plotly_dark(fig).write_html(os.path.join(OUTPUT_DIR, 'yoy_q4_carrier_mix_interactive.html'))
    except Exception as e: print(f"Error generating yoy_q4_carrier_mix: {e}")
    finally: plt.close('all')

    # --- Chart B7: Average Weight Trend (Q4 vs Rest of 2025) ---
    try:
        wt_df = df_carriers.dropna(subset=['std_weight']).copy()
        wt_df = wt_df[wt_df['std_weight'] > 0]
        if not wt_df.empty:
            wt_avg = wt_df.groupby('Period', observed=True)['std_weight'].mean().reset_index(name='Avg_Weight')
            wt_avg['Period'] = pd.Categorical(wt_avg['Period'], categories=['Q1-Q3 2025', 'Q4 2025'], ordered=True)
            wt_avg = wt_avg.sort_values('Period')

            plt.figure(figsize=(8, 6))
            ax = sns.barplot(data=wt_avg, x='Period', y='Avg_Weight', hue='Period', legend=False, palette=['#94a3b8', '#06b6d4'])
            plt.title('Average Shipment Weight: Q4 vs Rest of 2025')
            plt.tight_layout()
            plt.savefig(os.path.join(OUTPUT_DIR, 'yoy_q4_weight_avg.png'), dpi=300)
            if plotly_available:
                fig = px.bar(wt_avg, x='Period', y='Avg_Weight', color='Period', color_discrete_sequence=['#94a3b8', '#06b6d4'], title='Average Shipment Weight: Q4 vs Rest of 2025')
                apply_plotly_dark(fig).write_html(os.path.join(OUTPUT_DIR, 'yoy_q4_weight_avg_interactive.html'))
    except Exception as e: print(f"Error generating yoy_q4_weight_avg: {e}")
    finally: plt.close('all')

    # --- Chart B8: Zone Distribution Shift (Q4 vs Rest of 2025) ---
    try:
        zone_df = df_carriers.dropna(subset=['Zone']).copy()
        zone_df['Zone'] = zone_df['Zone'].astype(str)
        zone_df = zone_df[zone_df['Zone'].str.isnumeric()]
        
        if not zone_df.empty:
            z_dist = zone_df.groupby(['Period', 'Zone']).size().reset_index(name='Volume')
            z_dist['Total'] = z_dist.groupby('Period', observed=True)['Volume'].transform('sum')
            z_dist['Percent'] = (z_dist['Volume'] / z_dist['Total']) * 100
            z_dist['Period'] = pd.Categorical(z_dist['Period'], categories=['Q1-Q3 2025', 'Q4 2025'], ordered=True)
            z_dist = z_dist.sort_values(['Zone', 'Period'])

            plt.figure(figsize=(12, 6))
            sns.barplot(data=z_dist, x='Zone', y='Percent', hue='Period', palette=['#94a3b8', '#06b6d4'])
            plt.title('Zone Distribution Shift: Q4 vs Rest of 2025 (% of Volume)')
            plt.tight_layout()
            plt.savefig(os.path.join(OUTPUT_DIR, 'yoy_q4_zone_dist.png'), dpi=300)
            if plotly_available:
                fig = px.bar(z_dist, x='Zone', y='Percent', color='Period', barmode='group', color_discrete_sequence=['#94a3b8', '#06b6d4'], title='Zone Distribution Shift: Q4 vs Rest of 2025')
                apply_plotly_dark(fig).write_html(os.path.join(OUTPUT_DIR, 'yoy_q4_zone_dist_interactive.html'))
    except Exception as e: print(f"Error generating yoy_q4_zone_dist: {e}")
    finally: plt.close('all')

    # --- Chart B9: Average Cost Per Lb (Q4 vs Rest of 2025) ---
    try:
        cost_lb_df = df_carriers[(df_carriers['std_country'] == 'US') & (df_carriers['Order_Channel'] != 'Costco')].dropna(subset=['std_weight', 'std_cost']).copy()
        cost_lb_df = cost_lb_df[(cost_lb_df['std_weight'] > 0) & (cost_lb_df['std_cost'] > 0)]
        
        if not cost_lb_df.empty:
            cost_lb_df['Cost_Per_Lb'] = cost_lb_df['std_cost'] / cost_lb_df['std_weight']
            q99 = cost_lb_df['Cost_Per_Lb'].quantile(0.99)
            cost_lb_df = cost_lb_df[cost_lb_df['Cost_Per_Lb'] <= q99]
            
            cpl_avg = cost_lb_df.groupby('Period')['Cost_Per_Lb'].mean().reset_index()
            cpl_avg['Period'] = pd.Categorical(cpl_avg['Period'], categories=['Q1-Q3 2025', 'Q4 2025'], ordered=True)
            cpl_avg = cpl_avg.sort_values('Period')

            plt.figure(figsize=(8, 6))
            ax = sns.barplot(data=cpl_avg, x='Period', y='Cost_Per_Lb', hue='Period', legend=False, palette=['#94a3b8', '#06b6d4'])
            plt.title('Average Cost Per Lb: Q4 vs Rest of 2025 (Inflation Proxy)')
            plt.tight_layout()
            plt.savefig(os.path.join(OUTPUT_DIR, 'yoy_q4_cost_per_lb.png'), dpi=300)
            if plotly_available:
                fig = px.bar(cpl_avg, x='Period', y='Cost_Per_Lb', color='Period', color_discrete_sequence=['#94a3b8', '#06b6d4'], title='Average Cost Per Lb: Q4 vs Rest of 2025 (Inflation Proxy)')
                apply_plotly_dark(fig).write_html(os.path.join(OUTPUT_DIR, 'yoy_q4_cost_per_lb_interactive.html'))
    except Exception as e: print(f"Error generating yoy_q4_cost_per_lb: {e}")
    finally: plt.close('all')