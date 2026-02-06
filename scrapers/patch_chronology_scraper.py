import trafilatura
from bs4 import BeautifulSoup
from datetime import datetime
import pandas as pd
from typing import List, Dict
import re
import time
import os

class LOLPatchScraper:
    def __init__(self):
        self.base_urls = [
            "https://wiki.leagueoflegends.com/en-us/Patch/2026_Annual_Cycle",
            "https://wiki.leagueoflegends.com/en-us/Patch/2025_Annual_Cycle",
            "https://wiki.leagueoflegends.com/en-us/Patch/Season_2024",
            "https://wiki.leagueoflegends.com/en-us/Patch/Season_2023",
            "https://wiki.leagueoflegends.com/en-us/Patch/Season_2022",
            "https://wiki.leagueoflegends.com/en-us/Patch/Season_2021",
            "https://wiki.leagueoflegends.com/en-us/Patch/Season_2020",
            "https://wiki.leagueoflegends.com/en-us/Patch/Season_2019",
            "https://wiki.leagueoflegends.com/en-us/Patch/Season_2018",
            "https://wiki.leagueoflegends.com/en-us/Patch/Season_2017",
            "https://wiki.leagueoflegends.com/en-us/Patch/Season_2016",
            "https://wiki.leagueoflegends.com/en-us/Patch/Season_2015",
            "https://wiki.leagueoflegends.com/en-us/Patch/Season_2014",
            "https://wiki.leagueoflegends.com/en-us/Patch/Season_Three",
            "https://wiki.leagueoflegends.com/en-us/Patch/Season_Two",
            "https://wiki.leagueoflegends.com/en-us/Patch/Season_One",
            "https://wiki.leagueoflegends.com/en-us/Patch/Closed_Beta",
            "https://wiki.leagueoflegends.com/en-us/Patch/Alpha_Stage"
        ]

    def _extract_year_from_url(self, url: str) -> int:
        """Extract year from URL for validation."""
        # First check for direct year mentions
        year_matches = re.findall(r'(20\d{2}|Season_20\d{2})', url)
        if year_matches:
            year_str = year_matches[0].replace('Season_', '')
            return int(year_str)
            
        # Handle season naming conventions
        if 'Season_Three' in url:
            return 2013
        elif 'Season_Two' in url:
            return 2012
        elif 'Season_One' in url:
            return 2011
        elif 'Closed_Beta' in url:
            return 2009
        elif 'Alpha_Stage' in url:
            return 2009
            
        # If we're looking at the annual cycle pages
        if '2026_Annual_Cycle' in url:
            return 2026
        if '2025_Annual_Cycle' in url:
            return 2025
            
        return datetime.now().year  # Default to current year as last resort

    def _parse_date(self, date_str: str, url: str) -> str:
        """Standardize date format."""
        try:
            # Clean the date string
            date_str = re.sub(r'<[^>]+>', '', date_str)  # Remove HTML tags
            date_str = re.sub(r'\[\d+\]', '', date_str)  # Remove footnotes
            date_str = re.sub(r'\s+', ' ', date_str).strip()  # Clean whitespace
            
            # Special case for formats like "April2009(Notes)" or "June 6, 2009 Patch"
            special_format = re.search(r'(January|February|March|April|May|June|July|August|September|October|November|December)(\d{4})\(Notes\)', date_str)
            if special_format:
                month = special_format.group(1)
                year = special_format.group(2)
                # Default to first day of month
                return f"{year}-{datetime.strptime(month, '%B').month:02d}-01"
                
            # Handle formats like "May 1, 2009 Patch"
            date_with_year = re.search(r'(January|February|March|April|May|June|July|August|September|October|November|December)\s+(\d{1,2}),\s+(\d{4})', date_str)
            if date_with_year:
                month = date_with_year.group(1)
                day = date_with_year.group(2)
                year = date_with_year.group(3)
                return f"{year}-{datetime.strptime(month, '%B').month:02d}-{int(day):02d}"
                
            # For entries that have the latest date from 2025
            if '2025' in url and 'March 5' in date_str:
                return "2025-03-05"
            
            # Extract month and day first
            month_pattern = r'(January|February|March|April|May|June|July|August|September|October|November|December)'
            day_pattern = r'(\d{1,2})'
            year_pattern = r'20\d{2}'  # Only accept valid years starting with 20

            # Match the date components
            date_match = re.search(rf"{month_pattern}\s+{day_pattern}(?:\s*,?\s*({year_pattern}))?", date_str, re.IGNORECASE)

            if not date_match:
                print(f"Could not parse date components from: {date_str}")
                # For unparseable dates, try to extract just month and year
                month_year_match = re.search(rf"{month_pattern}[,\s]*({year_pattern})", date_str, re.IGNORECASE)
                if month_year_match:
                    month = month_year_match.group(1)
                    year = month_year_match.group(2)
                    return f"{year}-{datetime.strptime(month, '%B').month:02d}-01"
                
                # Fall back to year from URL
                year = self._extract_year_from_url(url)
                return f"{year}-01-01"  # Default to January 1st

            month, day_str = date_match.group(1), date_match.group(2)
            
            # Validate day based on month
            try:
                day_int = int(day_str)
                # Simple validation of day values based on month
                days_in_month = {
                    'January': 31, 'February': 29, 'March': 31, 'April': 30,
                    'May': 31, 'June': 30, 'July': 31, 'August': 31,
                    'September': 30, 'October': 31, 'November': 30, 'December': 31
                }
                if day_int < 1 or day_int > days_in_month.get(month, 31):
                    print(f"Invalid day {day_int} for {month}, using 1 instead")
                    day_str = "1"
            except ValueError:
                print(f"Invalid day format {day_str}, using 1 instead")
                day_str = "1"

            # Get year from URL if not in date string
            year = date_match.group(3) if date_match.group(3) else str(self._extract_year_from_url(url))

            # Validate year
            try:
                year_int = int(year)
                # League of Legends started in 2009, so any year before that is likely incorrect
                if year_int < 2009 or year_int > datetime.now().year + 1:
                    print(f"Invalid year {year_int}, using year from URL")
                    year = str(self._extract_year_from_url(url))
            except ValueError:
                print(f"Invalid year format {year}, using year from URL")
                year = str(self._extract_year_from_url(url))

            try:
                parsed_date = datetime.strptime(f"{month} {day_str} {year}", "%B %d %Y")
                return parsed_date.strftime("%Y-%m-%d")
            except ValueError as e:
                print(f"Failed to parse date '{month} {day_str} {year}': {str(e)}")
                # Fallback to a safe date in the specified year and month
                try:
                    return f"{year}-{datetime.strptime(month, '%B').month:02d}-01"
                except ValueError:
                    print(f"Invalid month '{month}', using January")
                    return f"{year}-01-01"

        except Exception as e:
            print(f"Error parsing date '{date_str}': {str(e)}")
            # Extract year from URL as a last resort
            try:
                year = self._extract_year_from_url(url)
                return f"{year}-01-01"  # Return January 1st of the extracted year
            except:
                print(f"Could not determine year for '{date_str}', using current year")
                return f"{datetime.now().year}-01-01"  # Use current year as last resort

    def _clean_version(self, version: str) -> str:
        """Clean version string."""
        version = re.sub(r'<[^>]+>', '', version)  # Remove HTML tags
        version = re.sub(r'^[Vv]', '', version.strip())  # Remove V/v prefix
        return version.strip()

    def _parse_table_html(self, html_content: str, url: str) -> List[Dict[str, str]]:
        """Parse HTML table content."""
        patches = []
        soup = BeautifulSoup(html_content, 'html.parser')

        try:
            # Find all tables in the content
            tables = soup.find_all('table')
            print(f"Found {len(tables)} tables on the page")

            for table in tables:
                rows = table.find_all('tr')
                print(f"Processing table with {len(rows)} rows")

                for row in rows[1:]:  # Skip header row
                    cells = row.find_all(['td', 'th'])
                    if len(cells) >= 2:
                        date = cells[0].get_text(" ", strip=True)
                        version = cells[1].get_text(" ", strip=True)

                        if date and version:
                            patches.append({
                                'date': self._parse_date(date, url),
                                'version': self._clean_version(version)
                            })

            return patches
        except Exception as e:
            print(f"Error parsing table HTML: {str(e)}")
            return []

    def scrape_page(self, url: str) -> List[Dict[str, str]]:
        """Scrape a single page."""
        try:
            print(f"Scraping {url}")

            # Download the content using trafilatura
            downloaded = trafilatura.fetch_url(url)
            if not downloaded:
                print(f"Failed to download content from {url}")
                return []

            # Parse the HTML content
            patches = self._parse_table_html(downloaded, url)
            if patches:
                print(f"Successfully scraped {len(patches)} patches from {url}")
                return patches
            else:
                print(f"No patch data found in {url}")
                return []

        except Exception as e:
            print(f"Error scraping {url}: {str(e)}")
            return []

    def scrape_all_patches(self) -> pd.DataFrame:
        """Scrape patch data from all URLs."""
        all_patches = []
        successful_scrapes = 0

        for url in self.base_urls:
            try:
                patches = self.scrape_page(url)
                if patches:
                    all_patches.extend(patches)
                    successful_scrapes += 1
                    print(f"Successfully scraped {len(patches)} patches from {url}")
                time.sleep(1)  # Be nice to the server
            except Exception as e:
                print(f"Failed to scrape {url}: {str(e)}")

        print(f"Completed scraping with {successful_scrapes} successful URLs out of {len(self.base_urls)}")

        # Convert to DataFrame and sort by date
        df = pd.DataFrame(all_patches)
        if not df.empty:
            df = df.drop_duplicates()
            df['date'] = pd.to_datetime(df['date'])
            df = df.sort_values('date', ascending=False)
            df['date'] = df['date'].dt.strftime('%Y-%m-%d')
            print(f"Final dataset contains {len(df)} unique patches")
        else:
            print("No patch data was collected")

        return df
