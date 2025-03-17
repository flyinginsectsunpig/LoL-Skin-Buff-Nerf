import streamlit as st
import pandas as pd
import plotly.express as px
import sys
import os
import datetime

# Add the root directory to the path so we can import utils
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
import utils

# Set page config
st.set_page_config(
    page_title="LoL Tracker - Skin History",
    page_icon="🎨",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Apply custom CSS
utils.apply_custom_css()

# Page title
st.markdown("<div class='main-header'><h1 style='text-align: center; color: #C89B3C;'>Champion Skin History</h1></div>", unsafe_allow_html=True)
st.markdown("<p style='text-align: center; margin-bottom: 30px;'>Track skin releases for League of Legends champions</p>", unsafe_allow_html=True)

# Load data
with st.spinner("Loading data..."):
    skin_data = utils.load_skin_data()

# Show error if data loading failed
if skin_data.empty:
    st.error("Failed to load skin data. Please check the data file and try again.")
    st.stop()

# Sidebar filters
st.sidebar.markdown("## Filters")

# Champion filter
champions = sorted(skin_data['Champion'].unique())
champion_filter = st.sidebar.selectbox("Select Champion", ['All'] + champions)

# Skin type filter
skin_types = sorted(skin_data['Type of Change'].dropna().unique())
skin_type_filter = st.sidebar.selectbox("Skin Type", ['All'] + list(skin_types))

# Year filter
years = sorted(pd.to_datetime(skin_data['Release Date']).dt.year.dropna().unique(), reverse=True)
year_filter = st.sidebar.selectbox("Year", ['All'] + [str(year) for year in years])

# Date range filter
min_date = pd.to_datetime(skin_data['Release Date']).min().date() if not pd.isna(skin_data['Release Date']).all() else datetime.date(2020, 1, 1)
max_date = pd.to_datetime(skin_data['Release Date']).max().date() if not pd.isna(skin_data['Release Date']).all() else datetime.date.today()

date_range = st.sidebar.date_input(
    "Date Range",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date
)

# Handle single date selection
if len(date_range) == 1:
    date_range = (date_range[0], date_range[0])
elif len(date_range) == 0:
    date_range = (min_date, max_date)

# Apply filters
filtered_data = skin_data.copy()

# Apply champion filter
if champion_filter != 'All':
    filtered_data = filtered_data[filtered_data['Champion'] == champion_filter]

# Apply skin type filter
if skin_type_filter != 'All':
    filtered_data = filtered_data[filtered_data['Type of Change'] == skin_type_filter]

# Apply year filter (but keep rows with NaN dates when "All" is selected)
if year_filter != 'All':
    # Keep rows matching the year or rows with NaN dates
    year_mask = (pd.to_datetime(filtered_data['Release Date'], errors='coerce').dt.year == int(year_filter))
    filtered_data = filtered_data[year_mask]

# Apply date range filter - also keep rows with NaN dates
date_mask = (
    (
        (pd.to_datetime(filtered_data['Release Date'], errors='coerce') >= pd.Timestamp(date_range[0])) & 
        (pd.to_datetime(filtered_data['Release Date'], errors='coerce') <= pd.Timestamp(date_range[1]))
    ) | 
    pd.isna(filtered_data['Release Date'])  # Include rows with NaN dates
)
filtered_data = filtered_data.loc[date_mask]

# Display filter summary
st.markdown(
    f"""
    <div class='filter-section'>
        <h3>Applied Filters</h3>
        <p><strong>Champion:</strong> {champion_filter}</p>
        <p><strong>Skin Type:</strong> {skin_type_filter}</p>
        <p><strong>Year:</strong> {year_filter}</p>
        <p><strong>Date Range:</strong> {date_range[0]} to {date_range[1]}</p>
        <p><strong>Results:</strong> {len(filtered_data)} skins found</p>
    </div>
    """,
    unsafe_allow_html=True
)

# Display statistics
col1, col2, col3 = st.columns(3)

with col1:
    # Count skins by release date
    skins_by_year = pd.DataFrame()
    if not filtered_data.empty:
        skins_by_year = filtered_data.copy()
        skins_by_year['Year'] = pd.to_datetime(skins_by_year['Release Date']).dt.year
        skins_by_year = skins_by_year.groupby('Year').size().reset_index(name='Count')
        skins_by_year = skins_by_year.sort_values('Year', ascending=False)
    
    if not skins_by_year.empty:
        st.markdown(
            f"""
            <div class='stat-card'>
                <div class='card-title'>Skins by Year</div>
                <table class='styled-table' style='width:100%'>
                    <tr>
                        <th>Year</th>
                        <th>Count</th>
                    </tr>
            """, 
            unsafe_allow_html=True
        )
        
        for _, row in skins_by_year.head(5).iterrows():
            st.markdown(
                f"""
                <tr>
                    <td>{row['Year']}</td>
                    <td>{row['Count']}</td>
                </tr>
                """, 
                unsafe_allow_html=True
            )
        
        st.markdown("</table></div>", unsafe_allow_html=True)
    else:
        st.info("No skin data available for year breakdown")

with col2:
    # Count skins by champion
    skins_by_champion = pd.DataFrame()
    if not filtered_data.empty:
        skins_by_champion = filtered_data['Champion'].value_counts().reset_index()
        skins_by_champion.columns = ['Champion', 'Count']
    
    if not skins_by_champion.empty:
        st.markdown(
            f"""
            <div class='stat-card'>
                <div class='card-title'>Top Champions by Skin Count</div>
                <table class='styled-table' style='width:100%'>
                    <tr>
                        <th>Champion</th>
                        <th>Count</th>
                    </tr>
            """, 
            unsafe_allow_html=True
        )
        
        for _, row in skins_by_champion.head(5).iterrows():
            st.markdown(
                f"""
                <tr>
                    <td>{row['Champion']}</td>
                    <td>{row['Count']}</td>
                </tr>
                """, 
                unsafe_allow_html=True
            )
        
        st.markdown("</table></div>", unsafe_allow_html=True)
    else:
        st.info("No skin data available for champion breakdown")

with col3:
    # Get skin stats
    skin_stats = utils.get_skin_stats(filtered_data)
    
    st.markdown(
        f"""
        <div class='stat-card'>
            <div class='card-title'>Skin Statistics</div>
            <p><strong>Total Skins:</strong> {skin_stats['total_skins']}</p>
            <p><strong>Unique Champions:</strong> {skin_stats['total_champions']}</p>
            <p><strong>Latest Skin:</strong> {skin_stats['latest_skin']}</p>
            <p><strong>Champion with Most Skins:</strong> {skin_stats['most_skins']} ({skin_stats['most_skins_count']})</p>
        </div>
        """, 
        unsafe_allow_html=True
    )

# Display skin timeline
st.markdown("## Skin Release Timeline")

# Create timeline chart
if not filtered_data.empty:
    # Sort by release date (most recent first)
    sorted_data = filtered_data.sort_values('Release Date', ascending=False)
    
    # Display timeline visualization
    tab1, tab2 = st.tabs(["Monthly Releases", "Champion Skin Timeline"])
    
    with tab1:
        fig = utils.create_monthly_skin_releases_chart(sorted_data)
        if fig:
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No data available for monthly releases visualization")
    
    with tab2:
        if champion_filter != 'All':
            # Single champion timeline
            champion_skins = sorted_data[sorted_data['Champion'] == champion_filter].sort_values('Release Date')
            
            if not champion_skins.empty:
                fig = px.scatter(
                    champion_skins,
                    x='Release Date',
                    y='Champion',
                    hover_data=['Changes'],
                    title=f'Skin Timeline for {champion_filter}',
                    labels={'Release Date': 'Release Date'},
                    height=300
                )
                
                fig.update_traces(marker=dict(size=12, line=dict(width=1, color='DarkSlateGrey')))
                
                fig.update_layout(
                    xaxis=dict(title='Release Date'),
                    yaxis=dict(title=''),
                    hovermode='closest',
                    margin=dict(l=20, r=20, t=40, b=20),
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)",
                    font=dict(color="white"),
                    showlegend=False
                )
                
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info(f"No skin timeline data available for {champion_filter}")
        else:
            # Multiple champion timeline
            fig = utils.create_skin_timeline_chart(sorted_data)
            if fig:
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("No data available for skin timeline visualization")
    
    # Separate skins with and without release dates
    skins_with_dates = sorted_data[~pd.isna(sorted_data['Release Date'])].copy()
    skins_without_dates = sorted_data[pd.isna(sorted_data['Release Date'])].copy()
    
    # Group by year and month for display (for skins with dates)
    if not skins_with_dates.empty:
        skins_with_dates['Year-Month'] = pd.to_datetime(skins_with_dates['Release Date']).dt.strftime('%Y-%m')
        year_months = sorted(skins_with_dates['Year-Month'].unique(), reverse=True)
    else:
        year_months = []
    
    st.markdown("## Skin Release History")
    
    # Helper function to display skins for a specific month
    def display_month_skins(month_data, year_month):
        # Get month and year
        first_date = pd.to_datetime(month_data['Release Date'].iloc[0])
        month_year_str = first_date.strftime('%B %Y')
        
        # Group data by release date
        release_dates = sorted(month_data['Release Date'].unique(), reverse=True)
        
        # Build content for each date
        for date in release_dates:
            date_data = month_data[month_data['Release Date'] == date]
            date_str = pd.to_datetime(date).strftime('%B %d, %Y')
            
            st.markdown(f"### {date_str}")
            
            # Batch display of skins using a single HTML block
            html_content = "<div class='skin-grid'>"
            
            # Create an HTML grid layout manually instead of using Streamlit columns
            # This reduces the number of Streamlit component renders
            for i, (_, row) in enumerate(date_data.iterrows()):
                champion = row['Champion']
                skin_name = row['Changes']
                skin_name = skin_name.replace('�', ' → ') if isinstance(skin_name, str) else skin_name
                            html_content += f"<div class='skin-card'><strong>{champion}</strong> - {skin_name}</div>"
            
            html_content += "</div>"
            
            # Display all skins for this date in a single markdown call
            st.markdown(html_content, unsafe_allow_html=True)
            st.markdown("---")
    
    # Create month expanders all at once first
    month_expanders = {}
    for year_month in year_months:
        month_data = skins_with_dates[skins_with_dates['Year-Month'] == year_month]
        
        # Get month and year
        first_date = pd.to_datetime(month_data['Release Date'].iloc[0])
        month_year_str = first_date.strftime('%B %Y')
        
        # Create expandable section for each month
        month_expanders[year_month] = st.expander(
            f"{month_year_str} ({len(month_data)} skins)", 
            expanded=(len(year_months) == 1)
        )
    
    # Then, populate the expanded ones with content
    for year_month, expander in month_expanders.items():
        with expander:
            month_data = skins_with_dates[skins_with_dates['Year-Month'] == year_month]
            display_month_skins(month_data, year_month)
    
    # Display skins with no release dates in a separate section
    if not skins_without_dates.empty:
        st.markdown("### Upcoming/Unknown Release Date Skins")
        st.markdown(f"*{len(skins_without_dates)} skins with no release date information*")
        
        # Batch display skins using a single HTML block for better performance
        html_content = "<div class='skin-grid'>"
        
        # Create an HTML grid layout manually
        for i, (_, row) in enumerate(skins_without_dates.iterrows()):
            champion = row['Champion']
            skin_name = row['Changes']
            html_content += f"<div class='skin-card upcoming-skin'><strong>{champion}</strong> - {skin_name}<p><em>Release date not available</em></p></div>"
        
        html_content += "</div>"
        
        # Display all upcoming skins in a single markdown call
        st.markdown(html_content, unsafe_allow_html=True)
else:
    st.info("No skins found with the current filters. Try adjusting your filters to see more results.")

# Footer
st.markdown(
    """
    <div class='footer'>
        <p>League of Legends Tracker | Data last updated: 2025-03-05</p>
        <p>Disclaimer: This is an unofficial fan project. League of Legends is a registered trademark of Riot Games, Inc.</p>
    </div>
    """,
    unsafe_allow_html=True
)
