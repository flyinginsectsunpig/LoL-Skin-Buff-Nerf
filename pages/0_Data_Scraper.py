"""
Data Scraper - Unified scraping for all League of Legends data.
Scrape skins, patch history, patch chronology, pick rates, and process/link patch dates.
"""
import streamlit as st
import pandas as pd
import sys
import os
import time

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
import utils

utils.apply_custom_css()

# Data folder - use data/ if exists, else attached_assets
BASE_DIR = os.path.dirname(os.path.dirname(__file__))
DATA_DIR = os.path.join(BASE_DIR, 'data')
ASSETS_DIR = os.path.join(BASE_DIR, 'attached_assets')
os.makedirs(DATA_DIR, exist_ok=True)

def get_data_path(filename):
    """Get path to data file, preferring data/ folder."""
    data_path = os.path.join(DATA_DIR, filename)
    legacy_path = os.path.join(ASSETS_DIR, filename)
    return data_path if os.path.exists(data_path) else legacy_path

st.set_page_config(
    page_title="LoL Tracker - Data Scraper",
    page_icon="🔄",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("<div class='main-header'><h1 style='text-align: center; color: #C89B3C;'>Data Scraper</h1></div>", unsafe_allow_html=True)
st.markdown("<p style='text-align: center; margin-bottom: 30px;'>Scrape and update all League of Legends data in one place</p>", unsafe_allow_html=True)

# Scraping options
st.sidebar.markdown("## Scraping Options")

if st.sidebar.button("Run All Scrapers"):
    st.markdown("### Run All Scrapers")
    st.markdown("Runs skins, patch history, patch chronology, pick rates, then links patch dates.")
    with st.spinner("Running full scrape pipeline... This may take several minutes."):
        try:
            # 1) Scrape champion skins
            from scrapers.champion_data_scraper import LeagueScraper
            scraper = LeagueScraper()
            skins_data = scraper.get_champion_skins()
            if skins_data:
                pd.DataFrame(skins_data).to_csv(os.path.join(DATA_DIR, 'league_data.csv'), index=False)

            # 2) Scrape patch history for all champions
            league_data_path = get_data_path('league_data.csv')
            if os.path.exists(league_data_path):
                champ_df = pd.read_csv(league_data_path)
                champion_list = sorted(champ_df['Champion'].unique().tolist()) if 'Champion' in champ_df.columns else []
            else:
                champion_list = []
            if not champion_list:
                from scrapers.data_handler import get_champions_list
                champion_list = get_champions_list()

            all_data = []
            from scrapers.patch_history_scraper import scrape_champion_patch_history
            for champ in champion_list:
                data = scrape_champion_patch_history(champ)
                if data:
                    for entry in data:
                        if 'Version' in entry:
                            entry['version'] = entry.pop('Version')
                        elif 'version' not in entry:
                            entry['version'] = ''
                    all_data.extend(data)
                time.sleep(0.5)
            if all_data:
                pd.DataFrame(all_data).to_csv(os.path.join(DATA_DIR, 'raw_patch_history.csv'), index=False)

            # 3) Scrape patch chronology
            from scrapers.patch_chronology_scraper import LOLPatchScraper
            patch_scraper = LOLPatchScraper()
            df = patch_scraper.scrape_all_patches()
            if not df.empty:
                df.to_csv(os.path.join(DATA_DIR, 'lol_patch_history.csv'), index=False)

            # 4) Process & link patch dates
            ref_path = os.path.join(DATA_DIR, 'lol_patch_history.csv')
            if not os.path.exists(ref_path):
                ref_path = os.path.join(ASSETS_DIR, 'lol_patch_history.csv')
            raw_path = os.path.join(DATA_DIR, 'raw_patch_history.csv')
            if os.path.exists(ref_path) and os.path.exists(raw_path):
                from scrapers.patch_date_linker_utils import find_closest_version_match, clean_version
                ref_df = pd.read_csv(ref_path)
                raw_df = pd.read_csv(raw_path)
                if 'version' not in raw_df.columns and 'Version' in raw_df.columns:
                    raw_df['version'] = raw_df['Version']
                ref_df['clean_version'] = ref_df['version'].apply(clean_version)
                raw_df['date'] = None
                for idx, row in raw_df.iterrows():
                    ver = row.get('version', row.get('Version', ''))
                    date = find_closest_version_match(ver, ref_df)
                    if date:
                        raw_df.at[idx, 'date'] = date
                output_cols = ['Champion', 'Changes', 'Release Date', 'Type of Change', 'version', 'date', 'Details']
                out_df = pd.DataFrame()
                for c in output_cols:
                    out_df[c] = raw_df[c] if c in raw_df.columns else ''
                out_df.to_csv(os.path.join(DATA_DIR, 'processed_lol_patch_history.csv'), index=False)

            st.success("All scrapers completed.")
        except Exception as e:
            st.error(f"Run all failed: {str(e)}")

scrape_tab = st.sidebar.radio(
    "Select what to scrape:",
    ["Champion Skins", "Champion Patch History", "Patch Chronology (Dates)", "Process & Link Patch Dates"]
)

if scrape_tab == "Champion Skins":
    st.markdown("### Scrape Champion Skins")
    st.markdown("Collects skin release data from the League of Legends wiki.")
    
    if st.button("Scrape Champion Skins"):
        with st.spinner("Scraping skins data..."):
            try:
                from scrapers.champion_data_scraper import LeagueScraper
                
                scraper = LeagueScraper()
                skins_data = scraper.get_champion_skins()
                
                if skins_data:
                    df = pd.DataFrame(skins_data)
                    output_path = os.path.join(DATA_DIR, 'league_data.csv')
                    df.to_csv(output_path, index=False)
                    st.success(f"Scraped {len(skins_data)} skin entries. Saved to data/league_data.csv")
                    st.dataframe(df.head(20), use_container_width=True)
                else:
                    st.warning("No skin data was retrieved.")
            except Exception as e:
                st.error(f"Error: {str(e)}")

elif scrape_tab == "Champion Patch History":
    st.markdown("### Scrape Champion Patch History")
    st.markdown("Scrapes patch changes for selected champions from the League of Legends wiki.")
    
    # Get champion list
    league_data_path = get_data_path('league_data.csv')
    try:
        if os.path.exists(league_data_path):
            champ_df = pd.read_csv(league_data_path)
            champion_list = sorted(champ_df['Champion'].unique().tolist()) if 'Champion' in champ_df.columns else []
        else:
            champion_list = []
    except Exception:
        champion_list = []
    
    if not champion_list:
        try:
            from scrapers.data_handler import get_champions_list
            champion_list = get_champions_list()
        except Exception:
            champion_list = []
    
    # Track custom-added champions (persists across reruns)
    if "custom_champions" not in st.session_state:
        st.session_state["custom_champions"] = []
    
    # Add "All Champions" option
    all_champions = champion_list + st.session_state["custom_champions"]
    select_options = ["All Champions"] + all_champions if all_champions else []
    selected = st.multiselect("Select champions to scrape", select_options, default=[])
    
    # Resolve selection: if "All Champions" chosen, use full list
    if "All Champions" in selected:
        champions = all_champions
    else:
        champions = [c for c in selected if c != "All Champions"]
    
    custom_champ = st.text_input("Or add champion name manually")
    if custom_champ and st.button("Add Champion"):
        if custom_champ not in st.session_state["custom_champions"] and custom_champ not in champion_list:
            st.session_state["custom_champions"].append(custom_champ)
            st.rerun()
    
    if st.button("Scrape Selected Champions") and champions:
        with st.spinner("Scraping patch history..."):
            try:
                from scrapers.patch_history_scraper import scrape_champion_patch_history
                
                all_data = []
                progress = st.progress(0)
                for i, champ in enumerate(champions):
                    st.write(f"Scraping {champ}...")
                    data = scrape_champion_patch_history(champ)
                    if data:
                        for entry in data:
                            if 'Version' in entry:
                                entry['version'] = entry.pop('Version')
                            elif 'version' not in entry:
                                entry['version'] = ''
                        all_data.extend(data)
                    progress.progress((i + 1) / len(champions))
                    time.sleep(0.5)
                
                if all_data:
                    df = pd.DataFrame(all_data)
                    raw_path = os.path.join(DATA_DIR, 'raw_patch_history.csv')
                    df.to_csv(raw_path, index=False)
                    st.success(f"Scraped {len(all_data)} patch entries. Saved to data/raw_patch_history.csv")
                    st.dataframe(df.head(30), use_container_width=True)
                else:
                    st.warning("No patch data was retrieved.")
            except Exception as e:
                st.error(f"Error: {str(e)}")
    elif not champions:
        st.info("Select champions to scrape.")

elif scrape_tab == "Patch Chronology (Dates)":
    st.markdown("### Scrape Patch Chronology")
    st.markdown("Scrapes patch versions and their release dates from the wiki.")
    
    if st.button("Scrape Patch Chronology"):
        with st.spinner("Scraping patch dates... This may take a few minutes."):
            try:
                from scrapers.patch_chronology_scraper import LOLPatchScraper
                
                scraper = LOLPatchScraper()
                df = scraper.scrape_all_patches()
                
                if not df.empty:
                    output_path = os.path.join(DATA_DIR, 'lol_patch_history.csv')
                    df.to_csv(output_path, index=False)
                    st.success(f"Scraped {len(df)} patch versions. Saved to data/lol_patch_history.csv")
                    st.dataframe(df.head(30), use_container_width=True)
                    st.download_button("Download CSV", df.to_csv(index=False), "lol_patch_history.csv", "text/csv")
                else:
                    st.warning("No patch chronology data was retrieved.")
            except Exception as e:
                st.error(f"Error: {str(e)}")

elif scrape_tab == "Process & Link Patch Dates":
    st.markdown("### Process & Link Patch Dates")
    st.markdown("Matches patch versions with release dates to create processed patch history.")
    
    ref_path = os.path.join(DATA_DIR, 'lol_patch_history.csv')
    if not os.path.exists(ref_path):
        ref_path = os.path.join(ASSETS_DIR, 'lol_patch_history.csv')
    raw_path = os.path.join(DATA_DIR, 'raw_patch_history.csv')
    
    if os.path.exists(ref_path) and os.path.exists(raw_path):
        if st.button("Process and Link Dates"):
            with st.spinner("Processing..."):
                try:
                    from scrapers.patch_date_linker_utils import find_closest_version_match, clean_version
                    
                    ref_df = pd.read_csv(ref_path)
                    raw_df = pd.read_csv(raw_path)
                    
                    if 'version' not in raw_df.columns and 'Version' in raw_df.columns:
                        raw_df['version'] = raw_df['Version']
                    
                    ref_df['clean_version'] = ref_df['version'].apply(clean_version)
                    raw_df['date'] = None
                    matched = 0
                    for idx, row in raw_df.iterrows():
                        ver = row.get('version', row.get('Version', ''))
                        date = find_closest_version_match(ver, ref_df)
                        if date:
                            raw_df.at[idx, 'date'] = date
                            matched += 1
                    
                    output_cols = ['Champion', 'Changes', 'Release Date', 'Type of Change', 'version', 'date', 'Details']
                    out_df = pd.DataFrame()
                    for c in output_cols:
                        if c in raw_df.columns:
                            out_df[c] = raw_df[c]
                        else:
                            out_df[c] = ''
                    
                    output_path = os.path.join(DATA_DIR, 'processed_lol_patch_history.csv')
                    out_df.to_csv(output_path, index=False)
                    st.success(f"Processed {len(out_df)} rows, matched {matched} with dates. Saved to data/processed_lol_patch_history.csv")
                    st.dataframe(out_df.head(20), use_container_width=True)
                except Exception as e:
                    st.error(f"Error: {str(e)}")
    else:
        st.info("Run 'Patch Chronology' first to get lol_patch_history.csv, then 'Champion Patch History' to get raw_patch_history.csv.")

# Data summary
st.markdown("---")
st.markdown("### Data Files Status")
data_files = [
    ('league_data.csv', 'Champion skins'),
    ('processed_lol_patch_history.csv', 'Patch history with dates'),
    ('lol_patch_history.csv', 'Patch chronology (version-date)'),
    ('champion_roles.csv', 'Champion roles'),
]
for filename, desc in data_files:
    data_path = os.path.join(DATA_DIR, filename)
    legacy_path = os.path.join(ASSETS_DIR, filename)
    exists = os.path.exists(data_path) or os.path.exists(legacy_path)
    st.write(f"{'✅' if exists else '❌'} **{filename}** - {desc}")
