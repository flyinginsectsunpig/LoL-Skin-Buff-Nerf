import pandas as pd
import requests
from bs4 import BeautifulSoup
import streamlit as st

def save_data_to_csv(data, filename):
    """
    Save the pandas DataFrame to a CSV file.
    
    Args:
        data (DataFrame): The data to save
        filename (str): The name of the file to save to
        
    Returns:
        bool: True if successful, False otherwise
    """
    try:
        data.to_csv(filename, index=False)
        return True
    except Exception as e:
        st.error(f"Error saving data: {str(e)}")
        return False

def read_data_from_csv(filename):
    """
    Read data from a CSV file into a pandas DataFrame.
    
    Args:
        filename (str): The name of the file to read from
        
    Returns:
        DataFrame: The data from the CSV file
    """
    try:
        data = pd.read_csv(filename)
        return data
    except Exception as e:
        st.error(f"Error reading data: {str(e)}")
        return pd.DataFrame()

def get_champions_list():
    """
    Get the list of champions from the League of Legends wiki.
    
    Returns:
        list: A list of champion names
    """
    url = "https://wiki.leagueoflegends.com/en-us/League_of_Legends_Wiki"
    
    try:
        # Use a minimal approach similar to curl's default behavior
        headers = {
            'User-Agent': 'curl/8.11.1',
            'Accept': '*/*',
            'Host': 'wiki.leagueoflegends.com'
        }
        
        # Use a session object to handle cookies and other state
        session = requests.Session()
        response = session.get(url, headers=headers)
        
        if response.status_code != 200:
            st.warning(f"Failed to retrieve champions list: HTTP {response.status_code}")
            return []
        
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Look for champion links
        champions = []
        
        # Find all links that may be champions
        champion_links = soup.select('a[href*="/en-us/"]')
        
        for link in champion_links:
            # Get the href to extract champion name
            href = link.get('href', '')
            if '/en-us/' in href and href != '/en-us/' and not href.endswith('/en-us/'):
                # Extract champion name from the link
                champion_name = href.split('/en-us/')[-1]
                
                # Skip certain non-champion pages
                if any(x in champion_name.lower() for x in [
                    'wiki', 'patch', 'summoner', 'items', 'runes', 'game_modes',
                    'currency', 'champions', 'categories', 'skins', 'missions',
                    'special', 'main_page', 'module', 'file', 'talk', 'template',
                    'index', 'help', 'media', 'special', 'user', 'game', 'quest',
                    'icon', 'role', 'lane', 'classes', 'region', 'realm'
                ]):
                    continue
                
                # Champion names typically don't contain these characters
                if any(x in champion_name for x in [':', '?', '&', '=', '#', '%']):
                    continue
            else:
                continue
            
            # Skip if champion name is empty
            if not champion_name:
                continue
            
            champions.append(champion_name)
        
        # Remove duplicates and sort
        champions = sorted(list(set(champions)))
        
        return champions
    
    except Exception as e:
        st.error(f"Error getting champions list: {str(e)}")
        return []

def merge_data(existing_data, new_data):
    """
    Merge existing data with new data, avoiding duplicates.
    
    Args:
        existing_data (DataFrame): Existing data
        new_data (DataFrame): New data to merge
        
    Returns:
        DataFrame: Merged data
    """
    try:
        # Ensure column order in new_data matches existing_data
        if set(existing_data.columns) != set(new_data.columns):
            # If column names are different, try to align them
            for col in existing_data.columns:
                if col not in new_data.columns:
                    new_data[col] = ''  # Add missing columns with empty values
            
            # Reorder columns to match existing_data
            new_data = new_data[existing_data.columns]
        
        # Concatenate and remove duplicates
        merged_data = pd.concat([existing_data, new_data])
        merged_data = merged_data.drop_duplicates().reset_index(drop=True)
        return merged_data
    except Exception as e:
        st.error(f"Error merging data: {str(e)}")
        return existing_data
