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
    page_title="LoL Tracker - Patch History",
    page_icon="📜",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Apply custom CSS
utils.apply_custom_css()

# Page title
st.markdown("<div class='main-header'><h1 style='text-align: center; color: #C89B3C;'>Champion Patch History</h1></div>", unsafe_allow_html=True)
st.markdown("<p style='text-align: center; margin-bottom: 30px;'>Track buffs, nerfs, bug fixes, and other changes for League of Legends champions</p>", unsafe_allow_html=True)

# Load data
with st.spinner("Loading data..."):
    patch_data = utils.load_patch_data()

# Show error if data loading failed
if patch_data.empty:
    st.error("Failed to load patch data. Please check the data file and try again.")
    st.stop()

# Sidebar filters
st.sidebar.markdown("## Filters")

# Champion filter
champions = utils.get_champion_list(patch_data)
champion_filter = st.sidebar.selectbox("Select Champion", ['All'] + champions)

# Change type filter
change_types = ['All', 'Buff', 'Nerf', 'Bug Fix', 'Update', 'Other']
change_type_filter = st.sidebar.selectbox("Change Type", change_types)

# Version filter
# Sort versions by numeric values for correct ordering
versions = patch_data.sort_values('version_num', ascending=False)['version'].unique()
version_filter = st.sidebar.selectbox("Patch Version", ['All'] + list(versions))

# Date range filter - allow up to today for latest patches
min_date = pd.to_datetime(patch_data['date']).min().date() if not pd.isna(patch_data['date']).all() else datetime.date(2020, 1, 1)
max_date_in_data = pd.to_datetime(patch_data['date']).max().date() if not pd.isna(patch_data['date']).all() else datetime.date.today()
max_date = max(max_date_in_data, datetime.date.today())  # Allow selecting up to today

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
filtered_data = patch_data

# Apply champion filter
if champion_filter != 'All':
    filtered_data = utils.filter_patches_by_champion(filtered_data, champion_filter)

# Apply change type filter
if change_type_filter != 'All':
    filtered_data = utils.filter_patches_by_type(filtered_data, change_type_filter)

# Apply version filter
if version_filter != 'All':
    filtered_data = utils.filter_patches_by_version(filtered_data, version_filter)

# Apply date range filter
filtered_data = utils.filter_patches_by_date_range(
    filtered_data, 
    pd.Timestamp(date_range[0]), 
    pd.Timestamp(date_range[1])
)

# Display filter summary
st.markdown(
    f"""
    <div class='filter-section'>
        <h3>Applied Filters</h3>
        <p><strong>Champion:</strong> {champion_filter}</p>
        <p><strong>Change Type:</strong> {change_type_filter}</p>
        <p><strong>Version:</strong> {version_filter}</p>
        <p><strong>Date Range:</strong> {date_range[0]} to {date_range[1]}</p>
        <p><strong>Results:</strong> {len(filtered_data)} changes found</p>
    </div>
    """,
    unsafe_allow_html=True
)

# Display statistics
change_stats = {
    'total': len(filtered_data),
    'buffs': len(filtered_data[filtered_data['Type of Change'] == 'Buff']),
    'nerfs': len(filtered_data[filtered_data['Type of Change'] == 'Nerf']),
    'bug_fixes': len(filtered_data[filtered_data['Type of Change'] == 'Bug Fix']),
    'updates': len(filtered_data[filtered_data['Type of Change'] == 'Update']),
    'others': len(filtered_data[filtered_data['Type of Change'].isin(['Other', ''])])
}

col1, col2, col3, col4, col5 = st.columns(5)

with col1:
    st.markdown(
        f"""
        <div class='stat-card'>
            <div class='card-title'>Total Changes</div>
            <h2>{change_stats['total']}</h2>
        </div>
        """, 
        unsafe_allow_html=True
    )

with col2:
    st.markdown(
        f"""
        <div class='stat-card'>
            <div class='card-title'>Buffs</div>
            <h2 class='champion-buff'>{change_stats['buffs']}</h2>
        </div>
        """, 
        unsafe_allow_html=True
    )

with col3:
    st.markdown(
        f"""
        <div class='stat-card'>
            <div class='card-title'>Nerfs</div>
            <h2 class='champion-nerf'>{change_stats['nerfs']}</h2>
        </div>
        """, 
        unsafe_allow_html=True
    )

with col4:
    st.markdown(
        f"""
        <div class='stat-card'>
            <div class='card-title'>Bug Fixes</div>
            <h2 class='champion-bugfix'>{change_stats['bug_fixes']}</h2>
        </div>
        """, 
        unsafe_allow_html=True
    )

with col5:
    st.markdown(
        f"""
        <div class='stat-card'>
            <div class='card-title'>Updates</div>
            <h2 class='champion-update'>{change_stats['updates']}</h2>
        </div>
        """, 
        unsafe_allow_html=True
    )

# Create a function to show version content - this will improve performance by lazy loading
def show_version_content(version_data):
    # Group by champion and change type
    champions_in_version = sorted(version_data['Champion'].unique())

    # Group data by champion first
    champion_groups = {}
    for champion in champions_in_version:
        champion_groups[champion] = version_data[version_data['Champion'] == champion]

    # For each champion, create a dictionary of change types
    for champion, champ_data in champion_groups.items():
        # Display champion changes
        st.markdown(f"### {champion}")

        # Group the champion data by change type
        change_type_groups = {}

        # Custom sorting to prioritize Nerfs and Buffs over Bug Fixes
        def prioritize_changes(change_type):
            if change_type == 'Nerf':
                return 0
            elif change_type == 'Buff':
                return 1
            elif change_type == 'Bug Fix':
                return 2
            else:
                return 3

        change_types = sorted(champ_data['Type of Change'].unique(), key=prioritize_changes)

        for change_type in change_types:
            change_type_groups[change_type] = champ_data[champ_data['Type of Change'] == change_type]

            # Determine CSS class based on change type
            css_class = 'champion-buff' if change_type == 'Buff' \
                  else 'champion-nerf' if change_type == 'Nerf' \
                  else 'champion-bugfix' if change_type == 'Bug Fix' \
                  else 'champion-update' if change_type == 'Update' \
                  else ''

            # Display change type header
            st.markdown(f"<h4><span class='{css_class}'>{change_type}</span></h4>", unsafe_allow_html=True)

            # Build a single HTML string for all changes of this type
            html_content = ""

            for _, row in change_type_groups[change_type].iterrows():
                ability = row['Changes'] if not pd.isna(row['Changes']) else 'General'
                details = row['Details'] if not pd.isna(row['Details']) else ''

                # Format details by replacing semicolons with line breaks
                if details:
                    formatted_details = details.replace('; ', '.<br>')
                    formatted_details = formatted_details.replace('..<br>', '.<br>')  # Fix double periods
                    formatted_details = formatted_details.replace('�', ' → ')
                else:
                    formatted_details = ''

                html_content += f"""
                <div class='patch-card'>
                    <strong>{ability}</strong>
                    <p>{formatted_details}</p>
                </div>
                """

            # Display all changes of this type in a single markdown call
            st.markdown(html_content, unsafe_allow_html=True)

        st.markdown("---")

# Group changes by version
if not filtered_data.empty:
    # Sort by numeric version and date (most recent first)
    sorted_data = filtered_data.sort_values(['version_num', 'date'], ascending=[False, False])

    # Group by version for display, with correct ordering
    versions = sorted_data['version'].unique()

    # Only load the first 2 patches initially
    initial_load_count = min(2, len(versions))
    remaining_versions = []

    st.markdown("### Latest Patches")
    # Create expanders for the first 2 patches
    for i, version in enumerate(versions[:initial_load_count]):
        version_data = sorted_data[sorted_data['version'] == version]

        # Get version date
        version_date = version_data['date'].max()
        date_str = version_date.strftime('%Y-%m-%d') if not pd.isna(version_date) else 'N/A'

        # Create expandable section for each version, expanded if only one result
        with st.expander(f"Patch {version} ({date_str}) - {len(version_data)} changes", expanded=(len(versions) == 1)):
            show_version_content(version_data)

    # Add a section for more patches
    if len(versions) > initial_load_count:
        remaining_versions = versions[initial_load_count:]

        # Create a toggle for loading more patches
        show_more = st.checkbox("Show Older Patches", False)

        if show_more:
            st.markdown("### Older Patches")
            for version in remaining_versions:
                version_data = sorted_data[sorted_data['version'] == version]

                # Get version date
                version_date = version_data['date'].max()
                date_str = version_date.strftime('%Y-%m-%d') if not pd.isna(version_date) else 'N/A'

                # Create expandable section for each older version
                with st.expander(f"Patch {version} ({date_str}) - {len(version_data)} changes", expanded=False):
                    show_version_content(version_data)
else:
    st.info("No changes found with the current filters. Try adjusting your filters to see more results.")

# Show visualization of changes over time
if not filtered_data.empty:
    st.markdown("## Change History Visualization")

    # Create tabs but only load content when the tab is selected
    tab1, tab2, tab3 = st.tabs(["Changes by Type", "Changes Over Time", "Changes by Ability"])

    with tab1:
        # Create pie chart for change types - defer creation until tab is viewed
        with st.spinner("Generating chart..."):
            fig = utils.create_changes_by_type_chart(filtered_data)
            if fig:
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("No data available for visualization")

    with tab2:
        # Create line chart for changes over time - defer creation until tab is viewed
        with st.spinner("Generating chart..."):
            fig = utils.create_changes_over_time_chart(filtered_data)
            if fig:
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("No data available for timeline visualization")

    with tab3:
        # Create bar chart for changes by ability - defer creation until tab is viewed
        with st.spinner("Generating chart..."):
            # Create function for ability chart to reduce code complexity and improve performance
            def create_ability_chart(data):
                if 'Changes' not in data.columns or data.empty:
                    return None

                ability_counts = data['Changes'].value_counts().reset_index()
                ability_counts.columns = ['Ability', 'Count']

                # Filter out empty abilities
                ability_counts = ability_counts[ability_counts['Ability'] != '']

                # Take top 10
                top_abilities = ability_counts.head(10)

                if top_abilities.empty:
                    return None

                fig = px.bar(
                    top_abilities,
                    x='Count',
                    y='Ability',
                    title="Most Changed Abilities",
                    orientation='h',
                    color='Count',
                    color_continuous_scale=['#0A1428', '#C89B3C']
                )

                fig.update_layout(
                    xaxis=dict(title='Number of Changes'),
                    yaxis=dict(title='Ability'),
                    margin=dict(l=20, r=20, t=40, b=20),
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)",
                    font=dict(color="white")
                )

                return fig

            # Generate and display chart
            fig = create_ability_chart(filtered_data)
            if fig:
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("No ability data available for visualization")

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