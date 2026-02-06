import requests
from bs4 import BeautifulSoup
import re
import time
import streamlit as st

def scrape_champion_patch_history(champion_name):
    """
    Scrape patch history for a given champion from the League of Legends wiki.
    
    Args:
        champion_name (str): The name of the champion to scrape
        
    Returns:
        list: A list of dictionaries containing patch history data
    """
    # Use the official wiki URL format with proper formatting for special characters
    # Handle special cases for champion names
    
    # Step 1: Format champion name based on common patterns
    if champion_name.startswith("Dr."):  # Handle Dr. Mundo
        formatted_champion_name = champion_name.replace(" ", "_")
    elif "&" in champion_name:  # Handle Nunu & Willump
        formatted_champion_name = champion_name.replace("&", "%26").replace(" ", "_")
    elif "'" in champion_name:  # Handle Kai'Sa, K'Sante, etc.
        formatted_champion_name = champion_name.replace("'", "%27")
    elif " " in champion_name:  # Handle spaces (Miss Fortune, Twisted Fate, etc.)
        formatted_champion_name = champion_name.replace(" ", "_")
    else:  # Handle champions with no special characters
        formatted_champion_name = champion_name
    
    # Step 2: Some champions need exact case (LeBlanc, MissFortune)
    if champion_name.lower() not in ["aurelion sol", "dr. mundo", "lee sin", "master yi", 
                                     "miss fortune", "twisted fate", "xin zhao"]:
        # For most champions, preserve original case
        pass  # formatted_champion_name already has the correct case
    
    url = f"https://wiki.leagueoflegends.com/en-us/{formatted_champion_name}/Patch_history"
    
    # Alternative URLs to try if the first one fails
    alternate_url_1 = f"https://wiki.leagueoflegends.com/en-us/wiki/{formatted_champion_name}/patch_history"
    alternate_url_2 = f"https://wiki.leagueoflegends.com/en-us/wiki/{formatted_champion_name}/Patch_history"
    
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
        
        # Print debug info in development only
        if champion_name in ['Aatrox', 'Ahri']:  # Only show for first few champions
            st.info(f"Debug: Using URL: {url}")
        
        # Try multiple alternate URL formats if the first one fails
        if response.status_code != 200:
            # Try first alternate URL
            if champion_name in ['Aatrox', 'Ahri']:  # Only show for first few champions
                st.info(f"First URL failed, trying alternate URL: {alternate_url_1}")
            
            response = session.get(alternate_url_1, headers=headers)
            
            # Try second alternate URL if first also fails
            if response.status_code != 200:
                if champion_name in ['Aatrox', 'Ahri']:  # Only show for first few champions
                    st.info(f"Second URL failed, trying alternate URL: {alternate_url_2}")
                
                response = session.get(alternate_url_2, headers=headers)
                
                # Try lowercase version as a last resort
                if response.status_code != 200:
                    lowercase_url = f"https://wiki.leagueoflegends.com/en-us/{formatted_champion_name.lower()}/Patch_history"
                    
                    if champion_name in ['Aatrox', 'Ahri']:  # Only show for first few champions
                        st.info(f"Third URL failed, trying lowercase URL: {lowercase_url}")
                    
                    response = session.get(lowercase_url, headers=headers)
                    
                    # Special case for Nunu & Willump - try just "Nunu"
                    if response.status_code != 200 and "Nunu" in champion_name:
                        nunu_url = "https://wiki.leagueoflegends.com/en-us/Nunu/Patch_history"
                        
                        if champion_name in ['Aatrox', 'Ahri'] or champion_name == "Nunu & Willump":
                            st.info(f"Fourth URL failed, trying Nunu fallback URL: {nunu_url}")
                        
                        response = session.get(nunu_url, headers=headers)
                    
                    if response.status_code != 200:
                        st.warning(f"Failed to retrieve data for {champion_name}: HTTP {response.status_code}")
                        return []
        
        # Parse the HTML content
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Find all version sections
        patch_history_data = []
        
        # Get all DL elements - each represents a patch version
        patch_blocks = soup.find_all('dl')
        
        for patch_block in patch_blocks:
            # Extract version from the first dt > a element
            version_header = patch_block.find('dt')
            if not version_header:
                continue
                
            version_link = version_header.find('a')
            if not version_link:
                continue
            
            # Extract version from the title attribute, HTML content, or link text
            version = None
            
            # Check if title attribute exists
            if hasattr(version_link, 'attrs') and 'title' in version_link.attrs:
                version = version_link.attrs.get('title')
            
            # Look for the version in the link text
            if not version:
                version_text = version_link.text.strip()
                # Use regex to extract just the version number
                version_match = re.search(r'V\d+\.\d+', version_text)
                if version_match:
                    version = version_match.group(0)
                else:
                    version = version_text
            
            # If we still don't have a version, try to extract it from the HTML
            if not version:
                # Extract from the HTML directly based on the specific format
                version_html = str(version_link)
                version_match = re.search(r'>V\d+\.\d+<', version_html)
                if version_match:
                    version = version_match.group(0).strip('><')
                else:
                    # If all else fails, use the link text as-is
                    version = version_link.text.strip()
                
            # The changes for this version are in the ul element that follows this dl
            content_section = patch_block.find_next_sibling('ul')
            if not content_section:
                # If no changes found, add a placeholder entry
                patch_entry = {
                    'Champion': champion_name,
                    'Changes': 'Mentioned in patch notes without specific details',
                    'Release Date': '',
                    'Type of Change': 'Update',
                    'Version': version,
                    'Ability': 'General',
                    'Details': ''
                }
                patch_history_data.append(patch_entry)
                continue
                
            # Extract all bullet points and their sub-bullets
            changes = []
            
            # First level bullets
            for bullet in content_section.find_all('li', recursive=False):  # Only direct children
                # Extract the text for this bullet point, but remove sub-bullet text
                bullet_content = bullet.get_text(strip=True)
                
                # Check if it contains an ability name
                try:
                    ability_span = bullet.select_one('.ability-icon, .inline-image')
                    ability_name = None
                    
                    if ability_span:
                        # Find the ability name
                        ability_text_span = ability_span.select_one('span[style="white-space:normal;"]')
                        if ability_text_span and ability_text_span.find('a'):
                            ability_name = ability_text_span.find('a').get_text(strip=True)
                        elif ability_text_span:
                            ability_name = ability_text_span.get_text(strip=True)
                except Exception as e:
                    # In case of any errors in parsing ability, just continue
                    ability_name = None
                
                # Find all sub-bullets - they are within nested ul > li elements
                sub_bullets = []
                sub_ul = bullet.find('ul')
                if sub_ul:
                    for sub_bullet in sub_ul.find_all('li'):
                        sub_text = sub_bullet.get_text(strip=True)
                        if sub_text:
                            sub_bullets.append(sub_text)
                
                # Extract the main text, removing sub-bullet text if possible
                main_text = bullet_content
                for sub_text in sub_bullets:
                    main_text = main_text.replace(sub_text, '').strip()
                
                # Add to changes list
                change_item = {
                    'ability': ability_name,
                    'text': main_text,
                    'details': sub_bullets
                }
                changes.append(change_item)
            
            # Determine the type of change based on content
            change_type = determine_change_type(changes)
            
            # Add to patch history data
            for change in changes:
                patch_entry = {
                    'Champion': champion_name,
                    'Changes': change.get('text', ''),
                    'Release Date': '',  # This field exists in the CSV but we don't have this data from scraping
                    'Type of Change': change_type,
                    'Version': version,
                    'Ability': change.get('ability', 'General'),
                    'Details': '; '.join(change.get('details', []))
                }
                patch_history_data.append(patch_entry)
            
            # If no specific changes were found, add a general entry
            if not changes:
                patch_entry = {
                    'Champion': champion_name,
                    'Changes': 'Mentioned in patch notes without specific details',
                    'Release Date': '',
                    'Type of Change': 'Update',
                    'Version': version,
                    'Ability': 'General',
                    'Details': ''
                }
                patch_history_data.append(patch_entry)
        
        # Small delay to be nice to the server
        time.sleep(0.5)
        
        return patch_history_data
    
    except Exception as e:
        st.error(f"Error scraping data for {champion_name}: {str(e)}")
        return []

def determine_change_type(changes):
    """
    Determine the type of change based on the content of the changes.
    
    Args:
        changes (list): List of change dictionaries
        
    Returns:
        str: Type of change (Buff, Nerf, Rework, Bugfix, etc.)
    """
    change_text = ' '.join([c.get('text', '').lower() for c in changes])
    details_text = ' '.join(['; '.join(c.get('details', [])).lower() for c in changes])
    
    combined_text = change_text + ' ' + details_text
    
    # Bug Fix indicators
    if any(term in combined_text for term in ['bug fix', 'fixed', 'bugfix', 'resolved an issue', 'fix a bug']):
        return 'Bug Fix'
    
    # Rework indicators
    elif any(term in combined_text for term in ['rework', 'redesign', 'overhaul', 'revamp']):
        return 'Rework'
    
    # Buff indicators
    elif any(term in combined_text for term in [
        'buff', 'increased', 'improved', 'enhanced', 'strengthened', 
        'boosted', 'raised', 'amplified', 'better', 'higher'
    ]):
        return 'Buff'
    
    # Nerf indicators
    elif any(term in combined_text for term in [
        'nerf', 'reduced', 'decreased', 'weakened', 'lowered', 
        'diminished', 'lessened', 'worse', 'lower'
    ]):
        return 'Nerf'
    
    # Visual Update indicators
    elif any(term in combined_text for term in [
        'visual', 'appearance', 'model', 'texture', 'graphics', 
        'animation', 'effects', 'vfx', 'sfx', 'sound'
    ]):
        return 'Visual Update'
    
    # New Feature indicators
    elif any(term in combined_text for term in ['new', 'added', 'introduced', 'created']):
        return 'New Feature'
    
    # Skin Release indicators
    elif any(term in combined_text for term in ['skin', 'release', 'cosmetic', 'chroma']):
        return 'Skin Release'
    
    # Check for specific stat changes that might indicate buffs/nerfs
    elif re.search(r'(\d+)% to (\d+)%', combined_text):
        # Compare numbers to determine if buff or nerf
        matches = re.findall(r'(\d+)% to (\d+)%', combined_text)
        for match in matches:
            if int(match[0]) < int(match[1]):
                return 'Buff'
            elif int(match[0]) > int(match[1]):
                return 'Nerf'
    
    # Default case
    else:
        return 'Update'
