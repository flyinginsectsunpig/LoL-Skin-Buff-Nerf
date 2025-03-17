import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import sys
import os
import datetime
import numpy as np

# Add the root directory to the path so we can import utils
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
import utils

# Set page config
st.set_page_config(
    page_title="LoL Tracker - Data Analytics",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Apply custom CSS
utils.apply_custom_css()

# Page title
st.markdown("<div class='main-header'><h1 style='text-align: center; color: #C89B3C;'>Data Analytics</h1></div>", unsafe_allow_html=True)
st.markdown("<p style='text-align: center; margin-bottom: 30px;'>Explore trends and statistics from League of Legends patch and skin data</p>", unsafe_allow_html=True)

# Load data
with st.spinner("Loading data..."):
    patch_data = utils.load_patch_data()
    skin_data = utils.load_skin_data()

# Show error if data loading failed
if patch_data.empty or skin_data.empty:
    st.error("Failed to load data. Please check the data files and try again.")
    st.stop()

# Create tabs for different analysis views
tab1, tab2, tab3, tab4 = st.tabs([
    "Patch Analysis", 
    "Champion Analysis",
    "Skin Analysis",
    "Trends & Correlations"
])

with tab1:
    st.markdown("## Patch Analysis")
    
    # Get patch statistics
    patch_stats = utils.get_patch_stats(patch_data)
    
    # Display patch counts
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown(
            f"""
            <div class='stat-card'>
                <div class='card-title'>Patch Statistics</div>
                <p><strong>Total Patches:</strong> {patch_stats['total_patches']}</p>
                <p><strong>Total Changes:</strong> {patch_stats['total_changes']}</p>
                <p><strong>Latest Patch:</strong> {patch_stats['latest_patch']}</p>
                <p><strong>Earliest Patch:</strong> {patch_stats['earliest_patch']}</p>
            </div>
            """, 
            unsafe_allow_html=True
        )
    
    with col2:
        # Create a pie chart for change type distribution
        fig = utils.create_changes_by_type_chart(patch_data)
        if fig:
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No data available for visualization")
    
    with col3:
        # Get change type counts by patch version
        grouped_data = utils.group_patches_by_version(patch_data)
        
        if not grouped_data.empty:
            st.markdown(
                f"""
                <div class='stat-card'>
                    <div class='card-title'>Changes by Patch Version (Recent)</div>
                    <div class='card-grid'>
                """, 
                unsafe_allow_html=True
            )
            
            # Display recent 5 patches, sorted by version_num
            for version, row in grouped_data.sort_values('version_num', ascending=False).head(5).iterrows():
                buffs = int(row['Buff']) if 'Buff' in row else 0
                nerfs = int(row['Nerf']) if 'Nerf' in row else 0
                bug_fixes = int(row['Bug Fix']) if 'Bug Fix' in row else 0
                total = int(row['Total']) if 'Total' in row else 0
                
                st.markdown(
                    f"""
                    <div class='version-card'>
                        <div class='version-card-header'>
                            <span class='version-number'>Patch {version}</span>
                        </div>
                        <div class='version-card-content'>
                            <div class='version-stat'>
                                <span class='stat-label'>Buffs</span>
                                <span class='champion-buff stat-value'>{buffs}</span>
                            </div>
                            <div class='version-stat'>
                                <span class='stat-label'>Nerfs</span>
                                <span class='champion-nerf stat-value'>{nerfs}</span>
                            </div>
                            <div class='version-stat'>
                                <span class='stat-label'>Bug Fixes</span>
                                <span class='champion-bugfix stat-value'>{bug_fixes}</span>
                            </div>
                            <div class='version-stat'>
                                <span class='stat-label'>Total</span>
                                <span class='stat-value'>{total}</span>
                            </div>
                        </div>
                    </div>
                    """, 
                    unsafe_allow_html=True
                )
            
            st.markdown("</div></div>", unsafe_allow_html=True)
        else:
            st.info("No grouped patch data available")
    
    # Display changes over time
    st.markdown("### Patch Changes Over Time")
    
    # Create line chart for changes over time
    fig = utils.create_changes_over_time_chart(patch_data)
    if fig:
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No data available for timeline visualization")
    
    # Display buff to nerf ratio by patch
    st.markdown("### Buff to Nerf Ratio by Patch")
    
    # Calculate buff to nerf ratio
    if not grouped_data.empty and 'Buff' in grouped_data.columns and 'Nerf' in grouped_data.columns:
        ratio_data = grouped_data.copy()
        
        # Calculate ratio with handling for zero values
        ratio_data['Ratio'] = ratio_data.apply(
            lambda x: x['Buff'] / x['Nerf'] if x['Nerf'] > 0 else (
                float('inf') if x['Buff'] > 0 else 0
            ), 
            axis=1
        )
        
        # Replace infinity with a high value for display
        ratio_data['Ratio'] = ratio_data['Ratio'].replace(float('inf'), 10)
        
        # Sort by version (assuming version is index)
        ratio_data = ratio_data.sort_index()
        
        # Create bar chart for buff to nerf ratio
        fig = px.bar(
            ratio_data.reset_index(),
            x='version',
            y='Ratio',
            title='Buff to Nerf Ratio by Patch',
            labels={'version': 'Patch Version', 'Ratio': 'Buff/Nerf Ratio'},
            color='Ratio',
            color_continuous_scale=['#F03E3E', '#FFCA28', '#00CF91']
        )
        
        # Add a horizontal line at ratio = 1 (equal buffs and nerfs)
        fig.add_shape(
            type='line',
            x0=0,
            x1=1,
            y0=1,
            y1=1,
            xref='paper',
            yref='y',
            line=dict(color='white', width=2, dash='dash')
        )
        
        fig.update_layout(
            xaxis=dict(
                title='Patch Version',
                tickangle=45,
                type='category'
            ),
            yaxis=dict(title='Buff/Nerf Ratio'),
            margin=dict(l=20, r=20, t=40, b=80),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color="white")
        )
        
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No data available for buff to nerf ratio visualization")

with tab2:
    st.markdown("## Champion Analysis")
    
    # Champion filter
    champions = utils.get_champion_list(patch_data)
    col1, col2 = st.columns([1, 3])
    
    with col1:
        selected_champion = st.selectbox("Select Champion for Analysis", champions)
    
    with col2:
        # Get top changed champions
        champion_counts = patch_data['Champion'].value_counts().reset_index()
        champion_counts.columns = ['Champion', 'Count']
        champion_rank = champion_counts[champion_counts['Champion'] == selected_champion].index[0] + 1 if selected_champion in champion_counts['Champion'].values else 'N/A'
        
        st.markdown(
            f"""
            <div class='stat-card'>
                <div class='card-title'>{selected_champion} Overview</div>
                <p><strong>Total Changes:</strong> {len(patch_data[patch_data['Champion'] == selected_champion])}</p>
                <p><strong>Rank by Change Frequency:</strong> #{champion_rank} out of {len(champions)}</p>
                <p><strong>First Change:</strong> {patch_data[patch_data['Champion'] == selected_champion]['version'].min() if not patch_data[patch_data['Champion'] == selected_champion].empty else 'N/A'}</p>
                <p><strong>Latest Change:</strong> {patch_data[patch_data['Champion'] == selected_champion]['version'].max() if not patch_data[patch_data['Champion'] == selected_champion].empty else 'N/A'}</p>
            </div>
            """, 
            unsafe_allow_html=True
        )
    
    # Filter data for selected champion
    champion_data = patch_data[patch_data['Champion'] == selected_champion]
    
    # Display champion change history
    col1, col2 = st.columns(2)
    
    with col1:
        # Create pie chart for change type distribution
        if not champion_data.empty:
            change_counts = champion_data['Type of Change'].value_counts().reset_index()
            change_counts.columns = ['Type', 'Count']
            
            fig = px.pie(
                change_counts, 
                values='Count', 
                names='Type',
                title=f"Change Type Distribution for {selected_champion}",
                color='Type',
                color_discrete_map={
                    'Buff': '#00CF91',
                    'Nerf': '#F03E3E',
                    'Bug Fix': '#FFCA28',
                    'Update': '#3498DB',
                    'Other': '#95A5A6'
                }
            )
            fig.update_traces(textposition='inside', textinfo='percent+label')
            fig.update_layout(
                legend_title="Change Type",
                margin=dict(l=20, r=20, t=40, b=20),
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                font=dict(color="white")
            )
            
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info(f"No change data available for {selected_champion}")
    
    with col2:
        # Create bar chart for changes by ability
        if not champion_data.empty and 'Changes' in champion_data.columns:
            ability_counts = champion_data['Changes'].value_counts().reset_index()
            ability_counts.columns = ['Ability', 'Count']
            
            # Filter out empty abilities
            ability_counts = ability_counts[ability_counts['Ability'] != '']
            
            if not ability_counts.empty:
                fig = px.bar(
                    ability_counts,
                    x='Count',
                    y='Ability',
                    title=f"Most Changed Abilities for {selected_champion}",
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
                
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info(f"No ability data available for {selected_champion}")
        else:
            st.info(f"No ability data available for {selected_champion}")
    
    # Display changes over time
    st.markdown(f"### Change History for {selected_champion}")
    
    # Create line chart for changes over time
    if not champion_data.empty and not pd.isna(champion_data['date']).all():
        # Group by date and type of change
        champion_data_date = champion_data.copy()
        champion_data_date['date'] = pd.to_datetime(champion_data_date['date'])
        champion_data_date['month_year'] = champion_data_date['date'].dt.strftime('%Y-%m')
        
        changes_by_date = champion_data_date.groupby(['month_year', 'Type of Change']).size().reset_index(name='count')
        
        if not changes_by_date.empty:
            # Create line chart
            fig = px.line(
                changes_by_date,
                x='month_year',
                y='count',
                color='Type of Change',
                title=f'Changes Over Time for {selected_champion}',
                labels={'month_year': 'Date', 'count': 'Number of Changes'},
                color_discrete_map={
                    'Buff': '#00CF91',
                    'Nerf': '#F03E3E',
                    'Bug Fix': '#FFCA28',
                    'Update': '#3498DB',
                    'Other': '#95A5A6'
                }
            )
            
            fig.update_layout(
                xaxis=dict(
                    title='Date',
                    tickangle=45,
                    type='category'
                ),
                yaxis=dict(title='Number of Changes'),
                legend_title='Change Type',
                hovermode='x unified',
                margin=dict(l=20, r=20, t=40, b=80),
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                font=dict(color="white")
            )
            
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info(f"No timeline data available for {selected_champion}")
    else:
        st.info(f"No timeline data available for {selected_champion}")
    
    # Display detailed change history
    if not champion_data.empty:
        st.markdown(f"### Detailed Change History for {selected_champion}")
        
        # Sort by version and date (most recent first)
        sorted_data = champion_data.sort_values(['version', 'date'], ascending=[False, False])
        
        # Group by version for display
        versions = sorted_data['version'].unique()
        
        for version in versions:
            version_data = sorted_data[sorted_data['version'] == version]
            
            # Get version date
            version_date = version_data['date'].max()
            date_str = version_date.strftime('%Y-%m-%d') if not pd.isna(version_date) else 'N/A'
            
            # Create expandable section for each version
            with st.expander(f"Patch {version} ({date_str})", expanded=(len(versions) == 1)):
                # Group by type of change
                change_types = sorted(version_data['Type of Change'].unique())
                
                for change_type in change_types:
                    type_data = version_data[version_data['Type of Change'] == change_type]
                    
                    # Determine CSS class based on change type
                    # (Already prioritizes Buff and Nerf in the display order due to sorting)
                    css_class = 'champion-buff' if change_type == 'Buff' \
                          else 'champion-nerf' if change_type == 'Nerf' \
                          else 'champion-bugfix' if change_type == 'Bug Fix' \
                          else 'champion-update' if change_type == 'Update' \
                          else ''
                    
                    # Display change type header
                    st.markdown(f"<h4><span class='{css_class}'>{change_type}</span></h4>", unsafe_allow_html=True)
                    
                    # Display each change
                    for _, row in type_data.iterrows():
                        ability = row['Changes'] if not pd.isna(row['Changes']) else 'General'
                        details = row['Details'] if not pd.isna(row['Details']) else ''
                        
                        # Format details by replacing semicolons with line breaks
                        if details:
                            formatted_details = details.replace('; ', '.<br>')
                            formatted_details = formatted_details.replace('..<br>', '.<br>')  # Fix double periods
                            formatted_details = formatted_details.replace('�', ' → ')
                            # No extra line break for less vertical space
                        else:
                            formatted_details = ''
                        
                        st.markdown(
                            f"""
                            <div class='skin-card'>
                                <strong>{ability}</strong>
                                <p>{formatted_details}</p>
                            </div>
                            """,
                            unsafe_allow_html=True
                        )
    else:
        st.info(f"No detailed change history available for {selected_champion}")

with tab3:
    st.markdown("## Skin Analysis")
    
    # Get skin statistics
    skin_stats = utils.get_skin_stats(skin_data)
    
    # Display skin counts
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown(
            f"""
            <div class='stat-card'>
                <div class='card-title'>Skin Statistics</div>
                <p><strong>Total Skins:</strong> {skin_stats['total_skins']}</p>
                <p><strong>Total Champions:</strong> {skin_stats['total_champions']}</p>
                <p><strong>Latest Skin:</strong> {skin_stats['latest_skin']}</p>
                <p><strong>Latest Release:</strong> {skin_stats['latest_release'].strftime('%Y-%m-%d') if not pd.isna(skin_stats['latest_release']) else 'N/A'}</p>
            </div>
            """, 
            unsafe_allow_html=True
        )
    
    with col2:
        # Champions with most skins
        champions_by_skins = skin_data['Champion'].value_counts().reset_index()
        champions_by_skins.columns = ['Champion', 'Count']
        top_champions = champions_by_skins.head(10)
        
        if not top_champions.empty:
            fig = px.bar(
                top_champions,
                x='Champion',
                y='Count',
                title=f"Champions with Most Skins",
                color='Count',
                color_continuous_scale=['#0A1428', '#C89B3C']
            )
            
            fig.update_layout(
                xaxis=dict(title='Champion', tickangle=45),
                yaxis=dict(title='Number of Skins'),
                margin=dict(l=20, r=20, t=40, b=80),
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                font=dict(color="white")
            )
            
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No champion skin count data available")
    
    with col3:
        # Yearly skin releases
        yearly_skins = pd.DataFrame()
        if not skin_data.empty:
            yearly_skins = skin_data.copy()
            yearly_skins['Year'] = pd.to_datetime(yearly_skins['Release Date']).dt.year
            yearly_skins = yearly_skins.groupby('Year').size().reset_index(name='Count')
            yearly_skins = yearly_skins.sort_values('Year')
        
        if not yearly_skins.empty:
            fig = px.line(
                yearly_skins,
                x='Year',
                y='Count',
                title='Yearly Skin Releases',
                labels={'Year': 'Year', 'Count': 'Number of Skins'},
                markers=True
            )
            
            fig.update_layout(
                xaxis=dict(title='Year'),
                yaxis=dict(title='Number of Skins'),
                margin=dict(l=20, r=20, t=40, b=20),
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                font=dict(color="white")
            )
            
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No yearly skin release data available")
    
    # Display monthly skin releases
    st.markdown("### Monthly Skin Releases")
    
    fig = utils.create_monthly_skin_releases_chart(skin_data)
    if fig:
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No data available for monthly releases visualization")
    
    # Display skin types
    st.markdown("### Skin Type Analysis")
    
    # Get skin types
    skin_types = pd.DataFrame()
    if not skin_data.empty and 'Changes' in skin_data.columns:
        skin_types = skin_data['Changes'].value_counts().reset_index()
        skin_types.columns = ['Type', 'Count']
        skin_types = skin_types.head(20)  # Top 20 skin types
    
    if not skin_types.empty:
        fig = px.pie(
            skin_types,
            values='Count',
            names='Type',
            title='Distribution of Skin Types',
            height=500
        )
        
        fig.update_traces(textposition='inside', textinfo='percent+label')
        fig.update_layout(
            legend_title="Skin Type",
            margin=dict(l=20, r=20, t=40, b=20),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color="white")
        )
        
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No skin type data available")

with tab4:
    st.markdown("## Trends & Correlations")
    
    # Analysis options
    analysis_type = st.selectbox(
        "Select Analysis Type",
        [
            "Changes by Champion Role",
            "Patch to Skin Release Correlation",
            "Seasonal Patterns in Balance Changes",
            "Champion Popularity vs. Balance Changes"
        ]
    )
    
    if analysis_type == "Changes by Champion Role":
        st.markdown("### Changes by Champion Role (Primary Roles Only)")
        
        # Load champion roles from CSV
        champion_roles_df = utils.load_champion_roles()
        
        # Count changes by role
        role_changes = []
        
        # Create role mapping from dataframe - using only Primary Role
        if not champion_roles_df.empty:
            for _, row in champion_roles_df.iterrows():
                champion = row['Champion']
                primary_role = row['Primary Role']
                
                # Only include if champion has a primary role and exists in patch data
                if champion in patch_data['Champion'].values and primary_role:
                    changes = len(patch_data[patch_data['Champion'] == champion])
                    role_changes.append({"Role": primary_role, "Champion": champion, "Changes": changes})
        
        role_changes_df = pd.DataFrame(role_changes)
        
        if not role_changes_df.empty:
            # Group by role
            role_summary = role_changes_df.groupby('Role')['Changes'].sum().reset_index()
            
            # Create pie chart for role distribution
            fig1 = px.pie(
                role_summary,
                values='Changes',
                names='Role',
                title='Distribution of Changes by Champion Role',
                color='Role',
                color_discrete_map={
                    'Top': '#F03E3E',
                    'Jungle': '#00CF91',
                    'Mid': '#FFCA28',
                    'Bottom': '#3498DB',
                    'Support': '#9B59B6'
                }
            )
            
            fig1.update_traces(textposition='inside', textinfo='percent+label')
            fig1.update_layout(
                legend_title="Role",
                margin=dict(l=20, r=20, t=40, b=20),
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                font=dict(color="white")
            )
            
            # Create bar chart for average changes per role
            role_avg = role_changes_df.groupby('Role')['Changes'].mean().reset_index()
            role_avg.columns = ['Role', 'Average Changes']
            
            fig2 = px.bar(
                role_avg,
                x='Role',
                y='Average Changes',
                title='Average Changes per Champion by Role',
                color='Role',
                color_discrete_map={
                    'Top': '#F03E3E',
                    'Jungle': '#00CF91',
                    'Mid': '#FFCA28',
                    'Bottom': '#3498DB',
                    'Support': '#9B59B6'
                }
            )
            
            fig2.update_layout(
                xaxis=dict(title='Role'),
                yaxis=dict(title='Average Changes per Champion'),
                margin=dict(l=20, r=20, t=40, b=20),
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                font=dict(color="white")
            )
            
            # Display charts
            col1, col2 = st.columns(2)
            
            with col1:
                st.plotly_chart(fig1, use_container_width=True)
            
            with col2:
                st.plotly_chart(fig2, use_container_width=True)
        else:
            st.info("No role-based data available for analysis")
    
    elif analysis_type == "Patch to Skin Release Correlation":
        st.markdown("### Patch to Skin Release Correlation")
        
        # Prepare data
        if not patch_data.empty and not skin_data.empty:
            # Add info message explaining the new approach
            st.info("This analysis examines the correlation between patch versions and skin releases, measuring how skin releases align with patch timing rather than patch changes.")
            
            # Get patch version release dates
            # Group by version to get unique version dates
            patch_versions = patch_data.copy()
            patch_versions['date'] = pd.to_datetime(patch_versions['date'])
            
            # Get unique versions with their dates and version numbers
            patch_versions = patch_versions[['version', 'date', 'version_num']].drop_duplicates()
            
            # Count patches by month
            patch_versions['month_year'] = patch_versions['date'].dt.strftime('%Y-%m')
            version_counts = patch_versions.groupby('month_year').size().reset_index(name='patch_versions')
            
            # Also track average version number by month (to show progression)
            version_avg = patch_versions.groupby('month_year')['version_num'].mean().reset_index(name='avg_version')
            
            # Merge version counts with version averages
            version_data = pd.merge(version_counts, version_avg, on='month_year', how='inner')
            
            # Get monthly skin counts
            skin_monthly = skin_data.copy()
            skin_monthly['Release Date'] = pd.to_datetime(skin_monthly['Release Date'])
            skin_monthly['month_year'] = skin_monthly['Release Date'].dt.strftime('%Y-%m')
            skin_counts = skin_monthly.groupby('month_year').size().reset_index(name='skin_releases')
            
            # Merge data
            merged_data = pd.merge(version_data, skin_counts, on='month_year', how='outer').fillna(0)
            
            if not merged_data.empty:
                # Create two columns for different visualizations
                col1, col2 = st.columns(2)
                
                with col1:
                    # Create scatter plot for patch versions vs skin releases
                    fig1 = px.scatter(
                        merged_data,
                        x='patch_versions',
                        y='skin_releases',
                        size='skin_releases',
                        hover_name='month_year',
                        title='Patch Versions vs Skin Releases by Month',
                        labels={
                            'patch_versions': 'Number of Patch Versions',
                            'skin_releases': 'Number of Skin Releases'
                        },
                        size_max=30,
                        color='skin_releases',
                        color_continuous_scale=['#0A1428', '#C89B3C']
                    )
                    
                    fig1.update_layout(
                        xaxis=dict(title='Number of Patch Versions Released'),
                        yaxis=dict(title='Number of Skin Releases'),
                        margin=dict(l=20, r=20, t=40, b=20),
                        paper_bgcolor="rgba(0,0,0,0)",
                        plot_bgcolor="rgba(0,0,0,0)",
                        font=dict(color="white")
                    )
                    
                    st.plotly_chart(fig1, use_container_width=True)
                
                with col2:
                    # Create scatter plot for average version number vs skin releases
                    fig2 = px.scatter(
                        merged_data,
                        x='avg_version',
                        y='skin_releases',
                        size='skin_releases',
                        hover_name='month_year',
                        title='Patch Version Number vs Skin Releases',
                        labels={
                            'avg_version': 'Average Patch Version Number',
                            'skin_releases': 'Number of Skin Releases'
                        },
                        size_max=30,
                        color='skin_releases',
                        color_continuous_scale=['#0A1428', '#C89B3C']
                    )
                    
                    fig2.update_layout(
                        xaxis=dict(title='Average Patch Version Number'),
                        yaxis=dict(title='Number of Skin Releases'),
                        margin=dict(l=20, r=20, t=40, b=20),
                        paper_bgcolor="rgba(0,0,0,0)",
                        plot_bgcolor="rgba(0,0,0,0)",
                        font=dict(color="white")
                    )
                    
                    st.plotly_chart(fig2, use_container_width=True)
                
                # Calculate correlations
                corr_versions = merged_data['patch_versions'].corr(merged_data['skin_releases'])
                corr_version_num = merged_data['avg_version'].corr(merged_data['skin_releases'])
                
                # Create timeline chart showing both skin releases and patch versions over time
                st.markdown("### Timeline of Patch Versions and Skin Releases")
                
                # Convert month_year to datetime for proper timeline sorting
                merged_data['date'] = pd.to_datetime(merged_data['month_year'] + '-01')
                merged_data = merged_data.sort_values('date')
                
                # Create dual-axis chart with plotly
                fig3 = go.Figure()
                
                # Add trace for patch versions
                fig3.add_trace(
                    go.Scatter(
                        x=merged_data['date'],
                        y=merged_data['patch_versions'],
                        name='Patch Versions',
                        line=dict(color='#3498DB', width=2)
                    )
                )
                
                # Add trace for skin releases
                fig3.add_trace(
                    go.Scatter(
                        x=merged_data['date'],
                        y=merged_data['skin_releases'],
                        name='Skin Releases',
                        line=dict(color='#C89B3C', width=2)
                    )
                )
                
                fig3.update_layout(
                    title='Timeline of Patch Versions and Skin Releases',
                    xaxis=dict(
                        title='Date',
                        tickformat='%b %Y',
                        tickangle=45
                    ),
                    yaxis=dict(title='Count'),
                    legend=dict(
                        orientation='h',
                        yanchor='bottom',
                        y=1.02,
                        xanchor='right',
                        x=1
                    ),
                    margin=dict(l=20, r=20, t=60, b=80),
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)",
                    font=dict(color="white"),
                    hovermode='x unified'
                )
                
                st.plotly_chart(fig3, use_container_width=True)
                
                # Display correlation analysis
                st.markdown(
                    f"""
                    <div class='stat-card'>
                        <div class='card-title'>Correlation Analysis</div>
                        <p><strong>Correlation between monthly patch versions and skin releases:</strong> {corr_versions:.4f}</p>
                        <p><strong>Correlation between patch version number and skin releases:</strong> {corr_version_num:.4f}</p>
                        <p>
                            <strong>Interpretation:</strong><br>
                            <span style="margin-left: 20px">Patch Versions to Skin Releases: 
                            {
                                "Strong positive correlation (more patches coincide with more skins)" if corr_versions > 0.7
                                else "Moderate positive correlation" if corr_versions > 0.3
                                else "Weak positive correlation" if corr_versions > 0
                                else "Strong negative correlation (more patches coincide with fewer skins)" if corr_versions < -0.7
                                else "Moderate negative correlation" if corr_versions < -0.3
                                else "Weak negative correlation" if corr_versions < 0
                                else "No correlation"
                            }</span><br>
                            <span style="margin-left: 20px">Version Number to Skin Releases: 
                            {
                                "Strong trend of more skin releases with higher version numbers" if corr_version_num > 0.7
                                else "Moderate trend of more skins with higher version numbers" if corr_version_num > 0.3
                                else "Weak trend of more skins with higher version numbers" if corr_version_num > 0
                                else "Strong trend of fewer skins with higher version numbers" if corr_version_num < -0.7
                                else "Moderate trend of fewer skins with higher version numbers" if corr_version_num < -0.3
                                else "Weak trend of fewer skins with higher version numbers" if corr_version_num < 0
                                else "No correlation between version numbers and skin releases"
                            }</span>
                        </p>
                    </div>
                    """, 
                    unsafe_allow_html=True
                )
            else:
                st.info("No combined monthly data available for correlation analysis")
        else:
            st.info("Insufficient data for correlation analysis")
    
    elif analysis_type == "Seasonal Patterns in Balance Changes":
        st.markdown("### Seasonal Patterns in Balance Changes")
        
        # Prepare data
        if not patch_data.empty and not pd.isna(patch_data['date']).all():
            # Extract month from date
            seasonal_data = patch_data.copy()
            seasonal_data['date'] = pd.to_datetime(seasonal_data['date'])
            seasonal_data['month'] = seasonal_data['date'].dt.month
            
            # Group by month and change type
            monthly_changes = seasonal_data.groupby(['month', 'Type of Change']).size().reset_index(name='count')
            
            if not monthly_changes.empty:
                # Create heatmap
                pivot_data = monthly_changes.pivot(index='month', columns='Type of Change', values='count').fillna(0)
                
                # Ensure all months are represented
                for month in range(1, 13):
                    if month not in pivot_data.index:
                        pivot_data.loc[month] = 0
                
                pivot_data = pivot_data.sort_index()
                
                # Map month numbers to names
                month_names = {
                    1: 'January', 2: 'February', 3: 'March', 4: 'April',
                    5: 'May', 6: 'June', 7: 'July', 8: 'August',
                    9: 'September', 10: 'October', 11: 'November', 12: 'December'
                }
                
                pivot_data.index = pivot_data.index.map(month_names)
                
                # Create heatmap
                fig = px.imshow(
                    pivot_data,
                    labels=dict(x="Change Type", y="Month", color="Count"),
                    x=pivot_data.columns,
                    y=pivot_data.index,
                    color_continuous_scale=['#0A1428', '#C89B3C'],
                    title="Seasonal Distribution of Balance Changes",
                    aspect="auto"
                )
                
                fig.update_layout(
                    margin=dict(l=20, r=20, t=40, b=20),
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)",
                    font=dict(color="white")
                )
                
                st.plotly_chart(fig, use_container_width=True)
                
                # Create line chart for change types by month
                fig2 = px.line(
                    monthly_changes,
                    x='month',
                    y='count',
                    color='Type of Change',
                    labels={
                        'month': 'Month',
                        'count': 'Number of Changes',
                        'Type of Change': 'Change Type'
                    },
                    title="Seasonal Trends in Change Types",
                    color_discrete_map={
                        'Buff': '#00CF91',
                        'Nerf': '#F03E3E',
                        'Bug Fix': '#FFCA28',
                        'Update': '#3498DB',
                        'Other': '#95A5A6'
                    }
                )
                
                # Customize x-axis to show month names
                fig2.update_xaxes(
                    tickvals=list(range(1, 13)),
                    ticktext=list(month_names.values())
                )
                
                fig2.update_layout(
                    xaxis=dict(title='Month'),
                    yaxis=dict(title='Number of Changes'),
                    margin=dict(l=20, r=20, t=40, b=20),
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)",
                    font=dict(color="white")
                )
                
                st.plotly_chart(fig2, use_container_width=True)
            else:
                st.info("No monthly data available for seasonal analysis")
        else:
            st.info("Insufficient date data for seasonal analysis")
    
    elif analysis_type == "Champion Popularity vs. Balance Changes":
        st.markdown("### Champion Popularity vs. Balance Changes")
        
        # Load real champion pick rate data for Patch 15.5
        pickrates_df = utils.load_champion_pickrates()
        champion_popularity = {}
        
        if not pickrates_df.empty:
            # Convert pick rate data to dictionary
            champion_popularity = dict(zip(pickrates_df['Champion'], pickrates_df['PickRate']))
        
        # Count changes per champion
        champion_changes = patch_data['Champion'].value_counts().reset_index()
        champion_changes.columns = ['Champion', 'Changes']
        
        # Add popularity data
        champion_changes['Popularity'] = champion_changes['Champion'].map(champion_popularity)
        
        if not champion_changes.empty:
            # Create scatter plot
            fig = px.scatter(
                champion_changes,
                x='Popularity',
                y='Changes',
                hover_name='Champion',
                size='Changes',
                title='Champion Popularity vs. Balance Changes',
                labels={
                    'Popularity': 'Champion Popularity Score',
                    'Changes': 'Number of Balance Changes'
                },
                size_max=30,
                color='Changes',
                color_continuous_scale=['#0A1428', '#C89B3C']
            )
            
            # Add trend line
            fig.update_layout(
                xaxis=dict(title='Champion Popularity Score'),
                yaxis=dict(title='Number of Balance Changes'),
                margin=dict(l=20, r=20, t=40, b=20),
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                font=dict(color="white")
            )
            
            # Add annotation about data source
            fig.add_annotation(
                text="Note: Popularity data based on Patch 15.5 pick rates",
                xref="paper", yref="paper",
                x=0.5, y=-0.15,
                showarrow=False,
                font=dict(color="#888888")
            )
            
            st.plotly_chart(fig, use_container_width=True)
            
            # Calculate correlation
            correlation = champion_changes['Popularity'].corr(champion_changes['Changes'])
            
            st.markdown(
                f"""
                <div class='stat-card'>
                    <div class='card-title'>Correlation Analysis</div>
                    <p>Correlation coefficient between champion popularity and balance changes: <strong>{correlation:.4f}</strong></p>
                    <p>
                        <strong>Interpretation:</strong> 
                        {
                            "Strong positive correlation (more popular champions tend to receive more changes)" if correlation > 0.7
                            else "Moderate positive correlation" if correlation > 0.3
                            else "Weak positive correlation" if correlation > 0
                            else "Strong negative correlation (more popular champions tend to receive fewer changes)" if correlation < -0.7
                            else "Moderate negative correlation" if correlation < -0.3
                            else "Weak negative correlation" if correlation < 0
                            else "No correlation"
                        }
                    </p>
                    <p><em>Note: Popularity data based on Patch 15.5 pick rates</em></p>
                </div>
                """, 
                unsafe_allow_html=True
            )
        else:
            st.info("No champion data available for popularity analysis")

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
