import pandas as pd
import streamlit as st
import re

def get_champion_names_from_csv(csv_file):
    """
    Extract unique champion names from the provided CSV file.
    
    Args:
        csv_file (str): Path to the CSV file
        
    Returns:
        list: List of unique champion names
    """
    try:
        # Read the CSV file
        df = pd.read_csv(csv_file)
        
        # Check if 'Champion' column exists
        if 'Champion' in df.columns:
            # Extract unique champion names
            champions = df['Champion'].unique().tolist()
            return sorted(champions)
        else:
            st.warning("CSV file does not contain a 'Champion' column")
            return []
    except Exception as e:
        st.error(f"Error reading champion names from CSV: {str(e)}")
        return []

def format_version_number(version_text):
    """
    Format version text to a standardized format.
    
    Args:
        version_text (str): Version text to format
        
    Returns:
        str: Formatted version text
    """
    # Extract version number using regex
    match = re.search(r'V?(\d+\.\d+)', version_text)
    if match:
        version_number = match.group(1)
        return f"V{version_number}"
    return version_text

def sanitize_text(text):
    """
    Sanitize text for CSV export.
    
    Args:
        text (str): Text to sanitize
        
    Returns:
        str: Sanitized text
    """
    if not text:
        return ""
    
    # Replace newlines with spaces
    text = text.replace('\n', ' ')
    
    # Replace multiple spaces with a single space
    text = re.sub(r'\s+', ' ', text)
    
    # Trim whitespace
    text = text.strip()
    
    return text

def categorize_change(change_text):
    """
    Categorize a change based on its text.
    
    Args:
        change_text (str): Text describing the change
        
    Returns:
        str: Category of the change (buff, nerf, bugfix, etc.)
    """
    change_text = change_text.lower()
    
    if 'bug fix' in change_text or 'fixed' in change_text:
        return 'Bug Fix'
    elif 'increase' in change_text or 'buff' in change_text:
        return 'Buff'
    elif 'decrease' in change_text or 'nerf' in change_text or 'reduced' in change_text:
        return 'Nerf'
    elif 'visual' in change_text or 'appearance' in change_text:
        return 'Visual Update'
    elif 'rework' in change_text:
        return 'Rework'
    else:
        return 'Other'
