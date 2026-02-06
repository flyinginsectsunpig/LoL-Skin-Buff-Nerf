# Scrapers Module

This directory contains all the scraper modules and utilities that were previously distributed across multiple folders. The modules have been consolidated here for better organization and maintainability.

## Structure

### Scrapers

- **champion_data_scraper.py**: Scrapes champion skins and patch history data from the League of Legends wiki
  - `LeagueScraper` class: Main scraper for champion skins and patch history

- **patch_history_scraper.py**: Scrapes detailed patch history for individual champions
  - `scrape_champion_patch_history()`: Function to scrape patch history for a specific champion
  - `determine_change_type()`: Helper function to categorize changes (Buff, Nerf, Bug Fix, etc.)

- **patch_chronology_scraper.py**: Scrapes patch version and date information
  - `LOLPatchScraper` class: Scraper for patch chronology data

### Utilities

- **data_processor.py**: Processes and combines skin and patch data
  - `DataProcessor` class: Handles data processing and CSV export

- **data_handler.py**: Handles CSV file operations and champion list retrieval
  - `save_data_to_csv()`: Save DataFrame to CSV
  - `read_data_from_csv()`: Read CSV into DataFrame
  - `get_champions_list()`: Get list of champions from wiki
  - `merge_data()`: Merge existing and new data

- **patch_tracker_utils.py**: Utility functions for patch tracking
  - `get_champion_names_from_csv()`: Extract champion names from CSV
  - `format_version_number()`: Format version strings
  - `sanitize_text()`: Clean text for CSV export
  - `categorize_change()`: Categorize changes by type

- **patch_date_linker_utils.py**: Utilities for linking patch versions with dates
  - `clean_version()`: Normalize version strings
  - `find_closest_version_match()`: Match versions between datasets
  - `process_csv_files()`: Process and link CSV files
  - `get_csv_download_link()`: Generate CSV download data

- **visualization.py**: Data visualization utilities
  - `DataVisualizer` class: Create visualizations for champion and patch data

## Usage

Import scrapers and utilities as needed:

```python
from scrapers import LeagueScraper, scrape_champion_patch_history, LOLPatchScraper
from scrapers.data_processor import DataProcessor
from scrapers.data_handler import save_data_to_csv, get_champions_list
from scrapers.patch_date_linker_utils import process_csv_files
```

## Migration Notes

This module consolidates functionality from:
- **ChampionDataScraper**: champion_data_scraper.py, data_processor.py, visualization.py
- **LeaguePatchTracker**: patch_history_scraper.py, data_handler.py, patch_tracker_utils.py
- **PatchChronology**: patch_chronology_scraper.py
- **PatchDateLinker**: patch_date_linker_utils.py

All imports have been updated to use the new `scrapers` module structure.
