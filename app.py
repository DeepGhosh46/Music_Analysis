import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import data_processor as dp
import os

# Set page config
st.set_page_config(
    page_title="Atlantic Spain - Top 50 Song Lifecycle Dashboard",
    page_icon="🎵",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for premium dark branding
st.markdown("""
<style>
    /* Main Background and text colors */
    .stApp {
        background: linear-gradient(135deg, #090A0F 0%, #151824 100%);
        color: #F0F2F6;
    }
    
    /* Sidebar styling */
    section[data-testid="stSidebar"] {
        background-color: #0E1118 !important;
        border-right: 1px solid #1E293B;
    }
    
    /* Headings and Titles */
    h1, h2, h3 {
        font-family: 'Outfit', 'Inter', sans-serif !important;
        background: linear-gradient(90deg, #00C6FF 0%, #0072FF 50%, #B800FF 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-weight: 800 !important;
    }
    
    /* Styled metric cards */
    .metric-card {
        background: rgba(21, 27, 45, 0.6);
        border: 1px solid rgba(0, 198, 255, 0.2);
        border-radius: 12px;
        padding: 20px;
        box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.37);
        backdrop-filter: blur(8px);
        -webkit-backdrop-filter: blur(8px);
        text-align: center;
        transition: transform 0.3s ease;
    }
    .metric-card:hover {
        transform: translateY(-5px);
        border-color: rgba(184, 0, 255, 0.4);
    }
    .metric-value {
        font-size: 2.2rem;
        font-weight: 800;
        color: #00C6FF;
        margin-bottom: 5px;
    }
    .metric-label {
        font-size: 0.9rem;
        text-transform: uppercase;
        letter-spacing: 1.5px;
        color: #8C9FC2;
    }
    
    /* Tabs styling */
    .stTabs [data-baseweb="tab-list"] {
        gap: 24px;
        background-color: transparent;
        border-bottom: 2px solid #1E293B;
    }
    .stTabs [data-baseweb="tab"] {
        height: 50px;
        white-space: pre-wrap;
        background-color: transparent;
        border: none;
        color: #8C9FC2;
        font-weight: 600;
        font-size: 1.1rem;
        transition: color 0.3s ease;
    }
    .stTabs [aria-selected="true"] {
        color: #00C6FF !important;
        border-bottom: 3px solid #00C6FF !important;
    }
</style>
""", unsafe_allow_html=True)

# ----------------- DATA LOADING -----------------
# Resolve path relative to the script directory for portability (local and cloud)
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(SCRIPT_DIR, "Atlantic_Spain.xlsx")

@st.cache_data(show_spinner=False)
def get_cached_data():
    if not os.path.exists(DATA_PATH):
        st.error(f"Excel file not found at {DATA_PATH}. Please ensure it is present in the workspace.")
        return None, None, None, None
    
    df_cleaned = dp.load_and_clean_data(DATA_PATH)
    df_songs = dp.get_song_lifecycle_metrics(df_cleaned)
    df_classified = dp.classify_lifecycle_stages(df_cleaned, df_songs)
    df_churn = dp.get_daily_churn_metrics(df_cleaned)
    
    return df_cleaned, df_songs, df_classified, df_churn

df_cleaned, df_songs, df_classified, df_churn = get_cached_data()

if df_cleaned is not None:
    # ----------------- SIDEBAR FILTERS -----------------
    st.sidebar.markdown("<h2 style='margin-bottom: 0px;'>🎛️ Control Panel</h2>", unsafe_allow_html=True)
    st.sidebar.write("Configure dashboard parameters:")
    
    # 1. Date Range
    min_date = df_cleaned['date_parsed'].min().date()
    max_date = df_cleaned['date_parsed'].max().date()
    
    selected_date_range = st.sidebar.date_input(
        "Select Date Range",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date
    )
    
    # Check if selected_date_range is a tuple of (start, end)
    if isinstance(selected_date_range, tuple) and len(selected_date_range) == 2:
        start_date, end_date = selected_date_range
    else:
        start_date, end_date = min_date, max_date
        
    # Convert dates to datetime
    start_dt = pd.to_datetime(start_date)
    end_dt = pd.to_datetime(end_date)
    
    # 2. Explicit content filter
    explicit_options = ["Clean", "Explicit"]
    selected_explicit = st.sidebar.multiselect(
        "Content Casing (Explicit)",
        options=explicit_options,
        default=explicit_options
    )
    is_explicit_filter = []
    if "Explicit" in selected_explicit:
        is_explicit_filter.append(True)
    if "Clean" in selected_explicit:
        is_explicit_filter.append(False)
        
    # 3. Album type filter
    album_options = ["Single", "Album"]
    selected_albums = st.sidebar.multiselect(
        "Release Format (Album Type)",
        options=album_options,
        default=album_options
    )
    album_filter = [x.lower() for x in selected_albums]
    
    # 4. Lifecycle Stage Filter
    stage_options = ["New Entry", "Growth Phase", "Peak Phase", "Mature Phase", "Decline Phase"]
    selected_stages = st.sidebar.multiselect(
        "Filter by Daily Lifecycle Stage",
        options=stage_options,
        default=stage_options
    )
    
    # ----------------- FILTER DATASETS -----------------
    # Filter daily dataset
    df_classified_filtered = df_classified[
        (df_classified['date_parsed'] >= start_dt) & 
        (df_classified['date_parsed'] <= end_dt) &
        (df_classified['is_explicit'].isin(is_explicit_filter)) &
        (df_classified['album_type'].isin(album_filter)) &
        (df_classified['lifecycle_stage'].isin(selected_stages))
    ].copy()
    
    # Filter song-level metrics dataset
    df_songs_filtered = df_songs[
        (df_songs['entry_date'] <= end_dt) & 
        (df_songs['exit_date'] >= start_dt) &
        (df_songs['is_explicit'].isin(is_explicit_filter)) &
        (df_songs['album_type'].isin(album_filter))
    ].copy()
    
    # Filter churn dataset
    df_churn_filtered = df_churn[
        (df_churn['date'] >= start_dt) & 
        (df_churn['date'] <= end_dt)
    ].copy()
    
    # Header Banner
    st.markdown("<h1 style='text-align: center; margin-top: -15px;'>🎵 Atlantic Recording Corporation</h1>", unsafe_allow_html=True)
    st.markdown("<h4 style='text-align: center; color: #8C9FC2; font-weight: 400; margin-bottom: 25px;'>Spain Top 50 - Song Lifecycle & Playlist Rotation Intelligence</h4>", unsafe_allow_html=True)
    
    # ----------------- KPI SUMMARY -----------------
    # Compute metrics for filtered sets
    if len(df_songs_filtered) > 0:
        avg_longevity_act = df_songs_filtered['total_days'].mean()
        avg_longevity_span = df_songs_filtered['span_days'].mean()
        avg_peak_time = df_songs_filtered['time_to_peak'].mean()
        ratio_single_album = 1.0
        
        album_groups = df_songs_filtered.groupby('album_type')['total_days'].mean()
        if 'single' in album_groups and 'album' in album_groups and album_groups['album'] > 0:
            ratio_single_album = album_groups['single'] / album_groups['album']
    else:
        avg_longevity_act = 0
        avg_longevity_span = 0
        avg_peak_time = 0
        ratio_single_album = 0
        
    avg_churn = df_churn_filtered['churn_rate'].mean() * 100 if len(df_churn_filtered) > 0 else 0
    avg_rsi = df_churn_filtered['retention_rate'].mean() * 100 if len(df_churn_filtered) > 0 else 0
    
    col1, col2, col3, col4, col5 = st.columns(5)
    
    with col1:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-value">{avg_longevity_act:.1f}d</div>
            <div class="metric-label">Avg Playlist Days</div>
        </div>
        """, unsafe_allow_html=True)
        
    with col2:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-value">{avg_peak_time:.1f}d</div>
            <div class="metric-label">Time to Peak</div>
        </div>
        """, unsafe_allow_html=True)
        
    with col3:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-value">{avg_churn:.1f}%</div>
            <div class="metric-label">Daily Churn Rate</div>
        </div>
        """, unsafe_allow_html=True)
        
    with col4:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-value">{avg_rsi:.1f}%</div>
            <div class="metric-label">Retention Index (RSI)</div>
        </div>
        """, unsafe_allow_html=True)
        
    with col5:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-value">{ratio_single_album:.2f}x</div>
            <div class="metric-label">Single/Album Ratio</div>
        </div>
        """, unsafe_allow_html=True)
        
    st.markdown("<br>", unsafe_allow_html=True)
    
    # ----------------- TABS SETUP -----------------
    tab_overview, tab_rotation, tab_attributes = st.tabs([
        "📊 Overview & Song Lifecycles", 
        "🔄 Playlist Rotation & Stages", 
        "🧠 Content & Attribute Analysis"
    ])
    
    # ========================================================
    # TAB 1: OVERVIEW & SONG LIFECYCLES
    # ========================================================
    with tab_overview:
        st.markdown("### 🧬 Song Lifecycle Distribution & Timeline")
        st.write("This timeline maps songs based on their release/first entry date, their total active days (longevity), and their peak rank achieved.")
        
        if len(df_songs_filtered) > 0:
            # Create a nice hover template
            df_plot_songs = df_songs_filtered.copy()
            df_plot_songs['explicit_str'] = df_plot_songs['is_explicit'].map({True: 'Explicit', False: 'Clean'})
            df_plot_songs['album_type_str'] = df_plot_songs['album_type'].str.capitalize()
            
            fig_timeline = px.scatter(
                df_plot_songs,
                x='entry_date',
                y='total_days',
                size='popularity',
                color='peak_position',
                hover_name='song',
                hover_data={
                    'artist': True,
                    'entry_date': '|%Y-%m-%d',
                    'exit_date': '|%Y-%m-%d',
                    'total_days': ':.0f',
                    'peak_position': ':.0f',
                    'time_to_peak': ':.0f',
                    'explicit_str': True,
                    'album_type_str': True
                },
                color_continuous_scale="Viridis_r",
                labels={
                    'entry_date': 'First Entry Date',
                    'total_days': 'Longevity (Active Days)',
                    'peak_position': 'Peak Rank Achieved',
                    'popularity': 'API Popularity'
                },
                height=550
            )
            
            fig_timeline.update_layout(
                plot_bgcolor="rgba(0,0,0,0)",
                paper_bgcolor="rgba(0,0,0,0)",
                font_color="#F0F2F6",
                xaxis=dict(showgrid=True, gridcolor="#1E293B"),
                yaxis=dict(showgrid=True, gridcolor="#1E293B"),
                coloraxis_colorbar=dict(title="Peak Rank", tickvals=[1, 10, 20, 30, 40, 50])
            )
            
            st.plotly_chart(fig_timeline, use_container_width=True)
        else:
            st.warning("No song lifecycle data matching filters.")
            
        # Grid of two charts: Top Song Table & Churn Volatility
        col_left, col_right = st.columns([2, 3])
        
        with col_left:
            st.markdown("### 🏆 Top Performing Tracks")
            st.write("Tracks with the highest longevity (active days) inside the current filters.")
            if len(df_songs_filtered) > 0:
                top_songs = df_songs_filtered.sort_values(by='total_days', ascending=False).head(10)[
                    ['song', 'artist', 'total_days', 'peak_position', 'time_to_peak', 'album_type', 'is_explicit']
                ]
                # Capitalize release formats
                top_songs['album_type'] = top_songs['album_type'].str.capitalize()
                top_songs['is_explicit'] = top_songs['is_explicit'].map({True: 'Explicit', False: 'Clean'})
                
                top_songs.columns = ['Song', 'Artist', 'Active Days', 'Peak Rank', 'Days to Peak', 'Format', 'Content']
                st.dataframe(top_songs, use_container_width=True, hide_index=True)
            else:
                st.write("No data.")
                
        with col_right:
            st.markdown("### 📉 Playlist Churn Volatility")
            st.write("Daily churn rate percentage over time. High peaks show rapid playlist rotation.")
            if len(df_churn_filtered) > 0:
                # Add rolling average
                df_churn_plot = df_churn_filtered.copy()
                df_churn_plot['churn_pct'] = df_churn_plot['churn_rate'] * 100
                df_churn_plot['rolling_avg'] = df_churn_plot['churn_pct'].rolling(window=14, min_periods=1).mean()
                
                fig_churn = go.Figure()
                fig_churn.add_trace(go.Scatter(
                    x=df_churn_plot['date'],
                    y=df_churn_plot['churn_pct'],
                    name="Daily Churn",
                    line=dict(color='rgba(0, 198, 255, 0.4)', width=1.5)
                ))
                fig_churn.add_trace(go.Scatter(
                    x=df_churn_plot['date'],
                    y=df_churn_plot['rolling_avg'],
                    name="14-day SMA",
                    line=dict(color='#B800FF', width=3)
                ))
                fig_churn.update_layout(
                    plot_bgcolor="rgba(0,0,0,0)",
                    paper_bgcolor="rgba(0,0,0,0)",
                    font_color="#F0F2F6",
                    xaxis=dict(showgrid=True, gridcolor="#1E293B"),
                    yaxis=dict(showgrid=True, gridcolor="#1E293B", title="Churn Rate (%)"),
                    height=300,
                    margin=dict(l=10, r=10, t=10, b=10),
                    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
                )
                st.plotly_chart(fig_churn, use_container_width=True)
            else:
                st.write("No churn data.")

    # ========================================================
    # TAB 2: PLAYLIST ROTATION & STAGES
    # ========================================================
    with tab_rotation:
        st.markdown("### 🔄 Daily Entry vs Exit Flow Chart")
        st.write("This bar chart displays the daily influx (Entries) and outflux (Exits) of songs on Spain's Top 50. Balanced flow indicates steady circulation, while offsets indicate playlist expansion/contraction (where deduplication errors or double days occur).")
        
        if len(df_churn_filtered) > 0:
            # Group daily entries/exits by month to make it clean
            df_flow = df_churn_filtered.copy()
            df_flow['month'] = df_flow['date'].dt.to_period('M').astype(str)
            df_monthly_flow = df_flow.groupby('month').agg(
                Entries=('entries_count', 'sum'),
                Exits=('exits_count', 'sum')
            ).reset_index()
            
            fig_flow = go.Figure()
            fig_flow.add_trace(go.Bar(
                x=df_monthly_flow['month'],
                y=df_monthly_flow['Entries'],
                name="New Entries (Additions)",
                marker_color='#00C6FF'
            ))
            fig_flow.add_trace(go.Bar(
                x=df_monthly_flow['month'],
                y=-df_monthly_flow['Exits'],
                name="Exits (Dropouts)",
                marker_color='#EF553B'
            ))
            
            fig_flow.update_layout(
                barmode='relative',
                plot_bgcolor="rgba(0,0,0,0)",
                paper_bgcolor="rgba(0,0,0,0)",
                font_color="#F0F2F6",
                xaxis=dict(showgrid=True, gridcolor="#1E293B", title="Month"),
                yaxis=dict(showgrid=True, gridcolor="#1E293B", title="Number of Tracks"),
                height=400,
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
            )
            st.plotly_chart(fig_flow, use_container_width=True)
        else:
            st.write("No flow data.")

        st.markdown("### 📊 Lifecycle Stage Composition Over Time")
        st.write("Composition of Spain's Top 50 playlist over time, showing the proportion of songs classified in each lifecycle stage.")
        
        if len(df_classified_filtered) > 0:
            # Group by date and lifecycle_stage
            df_stage_comp = df_classified_filtered.groupby(['date_parsed', 'lifecycle_stage']).size().unstack(fill_value=0).reset_index()
            
            # Resample weekly to smooth curves
            df_stage_comp = df_stage_comp.set_index('date_parsed').resample('W').mean().reset_index()
            
            # Melt back for Plotly
            df_stage_melt = df_stage_comp.melt(id_vars='date_parsed', var_name='Lifecycle Stage', value_name='Average Tracks')
            
            fig_stage = px.area(
                df_stage_melt,
                x='date_parsed',
                y='Average Tracks',
                color='Lifecycle Stage',
                color_discrete_map={
                    'New Entry': '#00C6FF',
                    'Growth Phase': '#0072FF',
                    'Peak Phase': '#00CC96',
                    'Mature Phase': '#FFA15A',
                    'Decline Phase': '#EF553B'
                },
                labels={'date_parsed': 'Date', 'Average Tracks': 'Average Number of Tracks'},
                height=450
            )
            
            fig_stage.update_layout(
                plot_bgcolor="rgba(0,0,0,0)",
                paper_bgcolor="rgba(0,0,0,0)",
                font_color="#F0F2F6",
                xaxis=dict(showgrid=True, gridcolor="#1E293B"),
                yaxis=dict(showgrid=True, gridcolor="#1E293B", range=[0, 50]),
                height=400
            )
            st.plotly_chart(fig_stage, use_container_width=True)
        else:
            st.warning("No stage classification data matching filters.")

    # ========================================================
    # TAB 3: CONTENT & ATTRIBUTE ANALYSIS
    # ========================================================
    with tab_attributes:
        col_att_left, col_att_right = st.columns(2)
        
        with col_att_left:
            st.markdown("### 🔞 Explicit vs Clean Maturity Pathways (Survival Curve)")
            st.write("This survival chart details the proportion of tracks remaining active on the playlist as age in days increases. Steeper drops indicate faster decay.")
            
            if len(df_songs_filtered) > 0:
                # Build survival analysis for explicit vs clean
                survival_data = []
                for is_exp in [False, True]:
                    sub_songs = df_songs_filtered[df_songs_filtered['is_explicit'] == is_exp]
                    if len(sub_songs) == 0:
                        continue
                    
                    max_days = int(sub_songs['total_days'].max())
                    total_tracks_count = len(sub_songs)
                    
                    # Compute percentage remaining for each age
                    for day in range(1, max_days + 1):
                        remaining = len(sub_songs[sub_songs['total_days'] >= day])
                        pct = (remaining / total_tracks_count) * 100
                        survival_data.append({
                            'Content Type': 'Explicit' if is_exp else 'Clean',
                            'Age (Active Days)': day,
                            'Survival Rate (%)': pct
                        })
                
                df_survival = pd.DataFrame(survival_data)
                
                if len(df_survival) > 0:
                    fig_surv = px.line(
                        df_survival,
                        x='Age (Active Days)',
                        y='Survival Rate (%)',
                        color='Content Type',
                        color_discrete_map={'Explicit': '#EF553B', 'Clean': '#00C6FF'},
                        height=350
                    )
                    fig_surv.update_layout(
                        plot_bgcolor="rgba(0,0,0,0)",
                        paper_bgcolor="rgba(0,0,0,0)",
                        font_color="#F0F2F6",
                        xaxis=dict(showgrid=True, gridcolor="#1E293B"),
                        yaxis=dict(showgrid=True, gridcolor="#1E293B", range=[0, 100])
                    )
                    st.plotly_chart(fig_surv, use_container_width=True)
                else:
                    st.write("No explicit content matches.")
            else:
                st.write("No data.")
                
        with col_att_right:
            st.markdown("### 💿 Singles vs Album Tracks Longevity Decay")
            st.write("Survival curves comparing the active playlist duration for Single releases vs Album tracks.")
            
            if len(df_songs_filtered) > 0:
                # Build survival analysis for single vs album
                survival_data_album = []
                for a_type in ['single', 'album']:
                    sub_songs = df_songs_filtered[df_songs_filtered['album_type'] == a_type]
                    if len(sub_songs) == 0:
                        continue
                    
                    max_days = int(sub_songs['total_days'].max())
                    total_tracks_count = len(sub_songs)
                    
                    for day in range(1, max_days + 1):
                        remaining = len(sub_songs[sub_songs['total_days'] >= day])
                        pct = (remaining / total_tracks_count) * 100
                        survival_data_album.append({
                            'Format': 'Single' if a_type == 'single' else 'Album Track',
                            'Age (Active Days)': day,
                            'Survival Rate (%)': pct
                        })
                
                df_survival_album = pd.DataFrame(survival_data_album)
                
                if len(df_survival_album) > 0:
                    fig_surv_album = px.line(
                        df_survival_album,
                        x='Age (Active Days)',
                        y='Survival Rate (%)',
                        color='Format',
                        color_discrete_map={'Single': '#00CC96', 'Album Track': '#FFA15A'},
                        height=350
                    )
                    fig_surv_album.update_layout(
                        plot_bgcolor="rgba(0,0,0,0)",
                        paper_bgcolor="rgba(0,0,0,0)",
                        font_color="#F0F2F6",
                        xaxis=dict(showgrid=True, gridcolor="#1E293B"),
                        yaxis=dict(showgrid=True, gridcolor="#1E293B", range=[0, 100])
                    )
                    st.plotly_chart(fig_surv_album, use_container_width=True)
                else:
                    st.write("No album type matches.")
            else:
                st.write("No data.")
                
        # Lower row: Duration vs Longevity analysis
        st.markdown("### ⏱️ Track Duration vs. Playlist Retention Analysis")
        st.write("Does track duration affect a song's longevity? Shorter tracks are often believed to rotate faster, whereas longer tracks might reflect catalog stability.")
        
        if len(df_songs_filtered) > 0:
            df_songs_filtered['duration_mins'] = df_songs_filtered['duration_ms'] / 60000.0
            
            fig_dur = px.scatter(
                df_songs_filtered,
                x='duration_mins',
                y='total_days',
                color='album_type',
                color_discrete_map={'single': '#00CC96', 'album': '#FFA15A'},
                trendline="ols",
                labels={
                    'duration_mins': 'Song Duration (Minutes)',
                    'total_days': 'Longevity (Active Days)',
                    'album_type': 'Format'
                },
                hover_name='song',
                hover_data={'artist': True, 'total_days': True, 'duration_mins': ':.2f'},
                height=400
            )
            
            fig_dur.update_layout(
                plot_bgcolor="rgba(0,0,0,0)",
                paper_bgcolor="rgba(0,0,0,0)",
                font_color="#F0F2F6",
                xaxis=dict(showgrid=True, gridcolor="#1E293B"),
                yaxis=dict(showgrid=True, gridcolor="#1E293B")
            )
            st.plotly_chart(fig_dur, use_container_width=True)
        else:
            st.write("No data.")
else:
    st.error("Data could not be loaded. Please check the Excel file location.")
