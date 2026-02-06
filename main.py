
import streamlit as st
import pandas as pd
import plotly.express as px
import os
import utils

# Set page config
st.set_page_config(
    page_title="LoL Tracker - Main",
    page_icon="🎮",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Apply custom CSS
utils.apply_custom_css()

# Page title
st.markdown("<div class='main-header'><h1 style='text-align: center; color: #C89B3C;'>League of Legends Tracker</h1></div>", unsafe_allow_html=True)
st.markdown("<p style='text-align: center; margin-bottom: 30px;'>Welcome to your comprehensive League of Legends data dashboard</p>", unsafe_allow_html=True)

# Create columns for a nice layout
col1, col2 = st.columns([1, 1])

with col1:
    st.markdown("### 📊 Dashboard Features")
    
    st.markdown("""
    - **Data Scraper**: Scrape skins, patch history, chronology, pick rates in one place
    - **Patch History**: Track champion buffs, nerfs, and changes across patches
    - **Skin History**: Explore the history of skin releases for champions
    - **Data Analytics**: Dive into trends and statistics from patch and skin data
    - **AI Change Classifier**: Predict the nature of champion changes using AI
    """)
    
    st.markdown("### 🎮 Getting Started")
    st.markdown("""
    Use the sidebar to navigate between different sections of the application.
    Each page provides unique insights into League of Legends data.
    """)

with col2:
    st.markdown("### 📈 Recent Statistics")
    
    # Load patch data
    patch_data = utils.load_patch_data()
    
    if not patch_data.empty:
        # Show some summary stats
        total_patches = patch_data['version'].nunique()
        total_changes = len(patch_data)
        total_champions = patch_data['Champion'].nunique()
        
        st.markdown(f"**Total Patches Analyzed:** {total_patches}")
        st.markdown(f"**Total Champion Changes:** {total_changes}")
        st.markdown(f"**Champions Affected:** {total_champions}")
        
        # Create a simple chart of most changed champions
        most_changed = patch_data['Champion'].value_counts().head(10).reset_index()
        most_changed.columns = ['Champion', 'Number of Changes']
        
        fig = px.bar(
            most_changed,
            x='Champion',
            y='Number of Changes',
            title='Most Changed Champions',
            color='Number of Changes',
            color_continuous_scale=['#0A1428', '#C89B3C']
        )
        
        fig.update_layout(
            xaxis=dict(title='Champion'),
            yaxis=dict(title='Number of Changes'),
            margin=dict(l=20, r=20, t=40, b=20),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color="white")
        )
        
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No patch data available. Please check the data files.")

st.markdown("---")
st.markdown("<p style='text-align: center;'>Navigate to different sections using the sidebar menu</p>", unsafe_allow_html=True)
