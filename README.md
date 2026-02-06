# League of Legends Tracker

Unified app for scraping and analyzing League of Legends data. All scraping and history in one place.

## Features

- **Data Scraper**: Scrape champion skins, patch history, patch chronology (version–date), pick rates, and process/link patch dates
- **Patch History**: Browse champion buffs, nerfs, and changes across patches
- **Skin History**: Explore skin releases for champions
- **Data Analytics**: Trends, statistics, and correlations from patch and skin data
- **AI Change Classifier**: Predict buff/nerf/bug fix from patch note text

## Run the App

```bash
cd MAIN-Page
pip install -r requirements.txt
streamlit run main.py
```

## Data Files

Data is stored in the `data/` folder (falls back to `attached_assets/`):

- `league_data.csv` – Champion skins
- `processed_lol_patch_history.csv` – Patch history with dates
- `lol_patch_history.csv` – Patch chronology (version → date)
- `champion_pickrates.csv` – Pick rates from u.gg
- `champion_roles.csv` – Champion roles

## Scraping Flow

1. **Patch Chronology** – Scrape patch versions and dates → `lol_patch_history.csv`
2. **Champion Patch History** – Scrape changes per champion → `raw_patch_history.csv`
3. **Process & Link** – Match versions with dates → `processed_lol_patch_history.csv`
