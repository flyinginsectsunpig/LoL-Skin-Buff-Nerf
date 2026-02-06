import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import altair as alt
import numpy as np
import os
from datetime import datetime
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import Pipeline
from sklearn.model_selection import train_test_split

def _data_path(filename):
    """Get path to data file, preferring data/ folder."""
    base = os.path.dirname(os.path.abspath(__file__))
    data_path = os.path.join(base, 'data', filename)
    legacy_path = os.path.join(base, 'attached_assets', filename)
    return data_path if os.path.exists(data_path) else legacy_path

# Cache the data loading functions to improve performance
@st.cache_data
def load_patch_data():
    """
    Load and preprocess the patch history data
    """
    try:
        path = _data_path('processed_lol_patch_history.csv')
        df = pd.read_csv(path)

        # Handle potential missing values
        df = df.fillna('')

        # Replace special characters
        if 'Details' in df.columns:
            df['Details'] = df['Details'].replace('�', ' → ', regex=True)
        if 'Changes' in df.columns:
            df['Changes'] = df['Changes'].replace('�', ' → ', regex=True)

        # Convert date to datetime format where possible
        df['date'] = pd.to_datetime(df['date'], errors='coerce')

        # Create type of change category with default "Other"
        df['Type of Change'] = df['Type of Change'].fillna('Other')

        # Extract numeric version for proper sorting
        def extract_version_num(version_str):
            if not isinstance(version_str, str):
                return 0
            # Remove the 'V' prefix
            version_str = version_str.lstrip('V')
            # Split by periods
            parts = version_str.split('.')
            # Convert to numeric values
            try:
                if len(parts) == 1:
                    return float(parts[0])
                elif len(parts) == 2:
                    return float(parts[0]) + float(parts[1]) / 100
                elif len(parts) >= 3:
                    return float(parts[0]) + float(parts[1]) / 100 + float(parts[2]) / 10000
                else:
                    return 0
            except ValueError:
                return 0

        # Add numeric version column for sorting
        df['version_num'] = df['version'].apply(extract_version_num)

        return df
    except Exception as e:
        st.error(f"Error loading patch data: {e}")
        return pd.DataFrame()

@st.cache_data
def load_skin_data():
    """
    Load and preprocess the skin history data
    """
    try:
        path = _data_path('league_data.csv')
        df = pd.read_csv(path)

        # Handle potential missing values
        df = df.fillna('')

        # Convert release date to datetime format
        df['Release Date'] = pd.to_datetime(df['Release Date'], errors='coerce')

        return df
    except Exception as e:
        st.error(f"Error loading skin data: {e}")
        return pd.DataFrame()

@st.cache_data
def load_champion_roles():
    """
    Load champion role data from CSV
    """
    try:
        path = _data_path('champion_roles.csv')
        df = pd.read_csv(path)

        # Handle potential missing values
        df = df.fillna('')

        return df
    except Exception as e:
        st.error(f"Error loading champion roles data: {e}")
        return pd.DataFrame()

@st.cache_data
def load_champion_pickrates():
    """
    Load champion pick rate data from CSV
    """
    try:
        path = _data_path('champion_pickrates.csv')
        df = pd.read_csv(path)

        # Handle potential missing values
        df = df.fillna(0)

        return df
    except Exception as e:
        st.error(f"Error loading champion pick rate data: {e}")
        return pd.DataFrame()

def update_champion_pickrates():
    """
    Update champion pick rates by scraping u.gg
    """
    try:
        # Import here to avoid circular imports
        import importlib.util
        spec = importlib.util.spec_from_file_location("scrape_pickrates", "scrape_pickrates.py")
        scraper_module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(scraper_module)

        success = scraper_module.scrape_champion_pickrates()
        return success
    except Exception as e:
        print(f"Error updating champion pick rates: {e}")
        return False

def get_champion_list(df):
    """
    Get a sorted list of all champions from the dataframe
    """
    return sorted(df['Champion'].unique())

def filter_patches_by_champion(df, champion):
    """
    Filter patch data for a specific champion
    """
    return df[df['Champion'] == champion]

def filter_patches_by_type(df, change_type):
    """
    Filter patch data by change type
    """
    if change_type == 'All':
        return df
    return df[df['Type of Change'] == change_type]

def filter_patches_by_version(df, version):
    """
    Filter patch data by version
    """
    if version == 'All':
        return df
    return df[df['version'] == version]

def filter_patches_by_date_range(df, start_date, end_date):
    """
    Filter patch data by date range
    """
    if pd.isna(df['date']).all():
        return df

    mask = (df['date'] >= start_date) & (df['date'] <= end_date)
    return df.loc[mask]

def group_patches_by_version(df):
    """
    Group patch data by version and count different types of changes
    """
    if df.empty:
        return pd.DataFrame()

    # Create copy of the dataframe for grouping
    df_copy = df.copy()

    # Group by version and count change types
    grouped = df_copy.groupby('version')['Type of Change'].value_counts().unstack().fillna(0)

    # Ensure all columns exist
    for col in ['Buff', 'Nerf', 'Bug Fix', 'Update', 'Other']:
        if col not in grouped.columns:
            grouped[col] = 0

    # Calculate total changes per version
    grouped['Total'] = grouped.sum(axis=1)

    # Add version_num for proper sorting
    version_nums = {}
    for version in grouped.index:
        version_rows = df_copy[df_copy['version'] == version]
        if not version_rows.empty:
            version_nums[version] = version_rows['version_num'].iloc[0]
        else:
            version_nums[version] = 0

    grouped['version_num'] = pd.Series(version_nums)

    return grouped

def prepare_changes_table(df, champion=None):
    """
    Prepare a formatted table of changes for display
    """
    if champion:
        filtered_df = df[df['Champion'] == champion].copy()
    else:
        filtered_df = df.copy()

    # Group changes by version and type
    grouped = filtered_df.groupby(['version', 'Type of Change']).agg(
        count=('Changes', 'count'),
        details=('Details', lambda x: '<br>'.join(x.dropna()))
    ).reset_index()

    return grouped

def get_patch_stats(df):
    """
    Calculate statistics for patch data
    """
    stats = {
        'total_patches': len(df['version'].unique()),
        'total_champions': len(df['Champion'].unique()),
        'total_changes': len(df),
        'buffs': len(df[df['Type of Change'] == 'Buff']),
        'nerfs': len(df[df['Type of Change'] == 'Nerf']),
        'bug_fixes': len(df[df['Type of Change'] == 'Bug Fix']),
        'updates': len(df[df['Type of Change'] == 'Update']),
        'latest_patch': df['version'].max() if not df.empty else 'N/A',
        'earliest_patch': df['version'].min() if not df.empty else 'N/A'
    }
    return stats

def get_skin_stats(df):
    """
    Calculate statistics for skin data
    """
    stats = {
        'total_skins': len(df),
        'total_champions': len(df['Champion'].unique()),
        'latest_skin': df.loc[df['Release Date'].idxmax()]['Champion'] if not df.empty else 'N/A',
        'most_skins': df['Champion'].value_counts().idxmax() if not df.empty else 'N/A',
        'most_skins_count': df['Champion'].value_counts().max() if not df.empty else 0,
        'latest_release': df['Release Date'].max() if not df.empty else 'N/A'
    }
    return stats

def create_changes_by_type_chart(df):
    """
    Create a chart showing changes by type
    """
    if df.empty:
        return None

    change_counts = df['Type of Change'].value_counts().reset_index()
    change_counts.columns = ['Type', 'Count']

    fig = px.pie(
        change_counts, 
        values='Count', 
        names='Type',
        title="Distribution of Change Types",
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

    return fig

def create_changes_over_time_chart(df):
    """
    Create a chart showing changes over time
    """
    if df.empty or pd.isna(df['date']).all():
        return None

    # Group by date and type of change
    df_date = df.copy()
    df_date['date'] = pd.to_datetime(df_date['date'])
    df_date['month_year'] = df_date['date'].dt.strftime('%Y-%m')

    changes_by_date = df_date.groupby(['month_year', 'Type of Change']).size().reset_index(name='count')

    # Create line chart
    fig = px.line(
        changes_by_date,
        x='month_year',
        y='count',
        color='Type of Change',
        title='Changes Over Time',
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

    return fig

def create_most_changed_champions_chart(df, top_n=10):
    """
    Create a chart showing champions with most changes
    """
    if df.empty:
        return None

    champion_counts = df['Champion'].value_counts().reset_index()
    champion_counts.columns = ['Champion', 'Count']
    top_champions = champion_counts.head(top_n)

    fig = px.bar(
        top_champions,
        x='Champion',
        y='Count',
        title=f'Top {top_n} Most Changed Champions',
        color='Count',
        color_continuous_scale=['#0A1428', '#C89B3C']
    )

    fig.update_layout(
        xaxis=dict(title='Champion', tickangle=45),
        yaxis=dict(title='Number of Changes'),
        margin=dict(l=20, r=20, t=40, b=80),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="white")
    )

    return fig

def create_skin_timeline_chart(df, top_n=10):
    """
    Create a timeline chart for skin releases
    """
    if df.empty:
        return None

    # Count skins by champion
    champion_skin_counts = df['Champion'].value_counts().reset_index()
    champion_skin_counts.columns = ['Champion', 'Count']
    top_champions = champion_skin_counts.head(top_n)['Champion'].tolist()

    # Filter for top champions
    top_skins_df = df[df['Champion'].isin(top_champions)]

    # Convert to datetime
    top_skins_df['Release Date'] = pd.to_datetime(top_skins_df['Release Date'])

    # Sort by date
    top_skins_df = top_skins_df.sort_values('Release Date')

    # Create the timeline
    fig = px.scatter(
        top_skins_df,
        x='Release Date',
        y='Champion',
        color='Champion',
        hover_data=['Changes'],
        title=f'Skin Release Timeline for Top {top_n} Champions',
        labels={'Release Date': 'Release Date', 'Champion': 'Champion'},
        height=600
    )

    fig.update_traces(marker=dict(size=12, line=dict(width=1, color='DarkSlateGrey')))

    fig.update_layout(
        xaxis=dict(title='Release Date'),
        yaxis=dict(title='Champion'),
        legend_title='Champion',
        hovermode='closest',
        margin=dict(l=20, r=20, t=40, b=20),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="white")
    )

    return fig

def create_monthly_skin_releases_chart(df):
    """
    Create a chart showing monthly skin release counts
    """
    if df.empty:
        return None

    # Ensure Release Date is datetime
    df['Release Date'] = pd.to_datetime(df['Release Date'], errors='coerce')

    # Extract year and month
    df['Year-Month'] = df['Release Date'].dt.strftime('%Y-%m')

    # Count skins by month
    monthly_counts = df.groupby('Year-Month').size().reset_index(name='Count')
    monthly_counts = monthly_counts.sort_values('Year-Month')

    # Create bar chart
    fig = px.bar(
        monthly_counts,
        x='Year-Month',
        y='Count',
        title='Monthly Skin Releases',
        labels={'Year-Month': 'Month', 'Count': 'Number of Skins'},
        color='Count',
        color_continuous_scale=['#0A1428', '#C89B3C']
    )

    fig.update_layout(
        xaxis=dict(
            title='Month',
            tickangle=45,
            type='category'
        ),
        yaxis=dict(title='Number of Skins'),
        margin=dict(l=20, r=20, t=40, b=80),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="white")
    )

    return fig

def apply_custom_css():
    """
    Apply custom CSS to the app
    """
    try:
        with open('assets/style.css', 'r') as f:
            st.markdown(f'<style>{f.read()}</style>', unsafe_allow_html=True)
    except:
        st.warning("Custom CSS file not found. Using default styling.")

@st.cache_resource
def create_change_classifier_model():
    """
    Create and train an AI model to classify patch changes as buffs, nerfs, or bug fixes
    """
    # Load the patch data
    df = load_patch_data()
    if df.empty:
        return None

    # Filter for rows with a valid type of change and details
    training_data = df[(df['Type of Change'].isin(['Buff', 'Nerf', 'Bug Fix'])) & 
                        (df['Details'].str.len() > 0)].copy()

    if len(training_data) < 50:  # Need enough samples to train
        return None

    # Prepare data
    X = training_data['Details'].fillna('')
    y = training_data['Type of Change']

    # Split into training and test sets
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )

    # Create a pipeline with TF-IDF and Multinomial Naive Bayes
    model = Pipeline([
        ('tfidf', TfidfVectorizer(
            max_features=5000, 
            ngram_range=(1, 2),
            stop_words='english'
        )),
        ('clf', MultinomialNB())
    ])

    # Train the model
    model.fit(X_train, y_train)

    # Evaluate on test set (for development purposes)
    accuracy = model.score(X_test, y_test)
    print(f"Model accuracy: {accuracy:.4f}")

    return model

def classify_change(model, text):
    """
    Classify a change description as buff, nerf, or bug fix

    Args:
        model: Trained classifier model
        text: Text to classify

    Returns:
        Classification as 'Buff', 'Nerf', or 'Bug Fix'
    """
    if model is None or not text or text.strip() == '':
        return 'Unknown'

    # Make prediction
    try:
        prediction = model.predict([text])[0]

        # Get probabilities
        proba = model.predict_proba([text])[0]
        max_proba = max(proba)

        # Only return prediction if confidence is high enough
        if max_proba > 0.6:
            return prediction
        else:
            return 'Unknown'
    except:
        return 'Unknown'

def analyze_patch_changes_with_ai(df):
    """
    Analyze patch changes using AI classification to identify buffs, nerfs, and bug fixes

    Args:
        df: Patch data DataFrame

    Returns:
        DataFrame with AI classifications added
    """
    # Load or create the model
    model = create_change_classifier_model()

    if model is None or df.empty:
        return df

    # Create a copy of the DataFrame to avoid modifying the original
    result_df = df.copy()

    # Add AI classification column
    result_df['AI Classification'] = 'Unknown'

    # For entries with existing classification, prioritize Nerfs and Buffs over Bug Fixes
    # First copy existing classifications
    result_df.loc[result_df['Type of Change'].isin(['Buff', 'Nerf']), 'AI Classification'] = result_df['Type of Change']

    # Only apply Bug Fix classification if not already a Buff or Nerf
    bug_fix_mask = (result_df['Type of Change'] == 'Bug Fix') & (result_df['AI Classification'] == 'Unknown')
    result_df.loc[bug_fix_mask, 'AI Classification'] = 'Bug Fix'

    # For each change with details but no classification, predict the type
    mask = (result_df['Type of Change'] == 'Other') & (result_df['Details'].str.len() > 0)
    for idx, row in result_df[mask].iterrows():
        result_df.at[idx, 'AI Classification'] = classify_change(model, row['Details'])

    return result_df