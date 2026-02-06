import requests
from bs4 import BeautifulSoup
import pandas as pd
from typing import List, Dict
import time
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class LeagueScraper:
    BASE_URL = "https://wiki.leagueoflegends.com/en-us"

    def __init__(self):
        self.session = requests.Session()

    def get_soup(self, url: str) -> BeautifulSoup:
        try:
            response = self.session.get(url)
            response.raise_for_status()
            return BeautifulSoup(response.text, 'html.parser')
        except requests.RequestException as e:
            logger.error(f"Error fetching {url}: {str(e)}")
            raise

    def get_champion_skins(self) -> List[Dict]:
        skins_data = []
        try:
            soup = self.get_soup(f"{self.BASE_URL}/List_of_champion_skins")
            skin_table = soup.find('table', class_='sortable')

            if not skin_table:
                logger.error("Skin table not found")
                return skins_data

            for row in skin_table.find_all('tr')[1:]:  # Skip header
                cells = row.find_all('td')
                if len(cells) >= 4:
                    champion_cell = cells[0]
                    skin_cell = cells[1]
                    date_cell = cells[3]

                    # Extract champion name
                    champion = champion_cell.get('data-champion', '')
                    if not champion:
                        champion = champion_cell.text.strip()

                    # Extract skin name
                    skin_name = skin_cell.get('data-skin', '')
                    if not skin_name:
                        skin_name = skin_cell.text.strip()

                    # Extract release date - try multiple approaches
                    release_date = date_cell.text.strip()
                    if release_date == 'N/A':
                        # Try to get it from the data attribute
                        release_date = date_cell.get('data-sort-value', 'N/A')

                    # Log the extracted data for debugging
                    logger.info(f"Extracted skin data - Champion: {champion}, Skin: {skin_name}, Date: {release_date}")

                    skins_data.append({
                        'Champion': champion,
                        'Changes': skin_name,
                        'Release Date': release_date,
                        'Type of Change': 'Skin Release'
                    })

        except Exception as e:
            logger.error(f"Error scraping skins: {str(e)}")

        return skins_data

    def get_patch_history(self, champion: str) -> List[Dict]:
        patch_data = []
        try:
            soup = self.get_soup(f"{self.BASE_URL}/{champion}/Patch_history")
            history_content = soup.find('div', class_='mw-parser-output')

            if not history_content:
                logger.error(f"No patch history found for {champion}")
                return patch_data

            current_version = None
            for element in history_content.children:
                if element.name == 'h3':
                    version_text = element.text.strip()
                    if version_text.startswith('V'):
                        current_version = version_text
                elif element.name == 'ul' and current_version:
                    for change in element.find_all('li'):
                        patch_data.append({
                            'Champion': champion,
                            'Changes': change.text.strip(),
                            'Release Date': current_version,
                            'Type of Change': 'Patch Change'
                        })

        except Exception as e:
            logger.error(f"Error scraping patch history for {champion}: {str(e)}")

        return patch_data
