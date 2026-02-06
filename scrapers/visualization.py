import streamlit as st
import pandas as pd
import plotly.express as px
from typing import Optional

class DataVisualizer:
    def __init__(self, df: Optional[pd.DataFrame] = None):
        self.df = df
        
    def set_data(self, df: pd.DataFrame):
        self.df = df
        
    def show_champion_stats(self):
        if self.df is None:
            st.error("No data available for visualization")
            return
            
        st.subheader("Champion Statistics")
        
        # Count of changes by champion
        champion_counts = self.df['Champion'].value_counts()
        fig = px.bar(x=champion_counts.index, 
                    y=champion_counts.values,
                    title="Number of Changes per Champion",
                    labels={'x': 'Champion', 'y': 'Number of Changes'})
        st.plotly_chart(fig)
        
    def show_change_timeline(self):
        if self.df is None:
            return
            
        st.subheader("Changes Timeline")
        
        # Filter out rows with invalid dates
        timeline_df = self.df.dropna(subset=['Release Date'])
        
        fig = px.scatter(timeline_df,
                        x='Release Date',
                        y='Champion',
                        color='Type of Change',
                        title="Changes Timeline",
                        hover_data=['Changes'])
        st.plotly_chart(fig)
        
    def show_change_types(self):
        if self.df is None:
            return
            
        st.subheader("Types of Changes")
        
        change_types = self.df['Type of Change'].value_counts()
        fig = px.pie(values=change_types.values,
                    names=change_types.index,
                    title="Distribution of Change Types")
        st.plotly_chart(fig)
