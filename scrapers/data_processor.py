import pandas as pd
from typing import List, Dict
import logging

logger = logging.getLogger(__name__)

class DataProcessor:
    def __init__(self):
        self.df = None

    def process_data(self, skins_data: List[Dict], patch_data: List[Dict]) -> pd.DataFrame:
        """Combines and processes skin and patch data"""
        try:
            # Combine both datasets
            all_data = skins_data + patch_data

            # Create DataFrame
            self.df = pd.DataFrame(all_data)

            # Clean release dates - handle multiple date formats
            def clean_date(date_str):
                if pd.isna(date_str) or date_str == 'N/A':
                    return pd.NaT
                try:
                    # Try the standard format first (05-Mar-2025)
                    return pd.to_datetime(date_str, format='%d-%b-%Y')
                except:
                    try:
                        # Try parsing as a version number (for patch data)
                        if isinstance(date_str, str) and date_str.startswith('V'):
                            return date_str
                        return pd.to_datetime(date_str)
                    except:
                        logger.warning(f"Could not parse date: {date_str}")
                        return pd.NaT

            self.df['Release Date'] = self.df['Release Date'].apply(clean_date)

            # Sort by release date for entries that have valid dates
            date_mask = pd.notna(self.df['Release Date'])
            self.df = pd.concat([
                self.df[date_mask].sort_values('Release Date', ascending=False),
                self.df[~date_mask]
            ])

            return self.df

        except Exception as e:
            logger.error(f"Error processing data: {str(e)}")
            raise

    def save_to_csv(self, filename: str = 'league_data.csv'):
        """Saves the processed data to CSV"""
        try:
            if self.df is not None:
                self.df.to_csv(filename, index=False)
                logger.info(f"Data saved to {filename}")
            else:
                logger.error("No data to save")

        except Exception as e:
            logger.error(f"Error saving CSV: {str(e)}")
            raise
