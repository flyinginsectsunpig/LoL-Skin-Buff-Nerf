
import requests
from bs4 import BeautifulSoup
import pandas as pd
import csv
import os

def scrape_champion_pickrates():
    print("Scraping champion pick rates from u.gg...")
    url = "https://u.gg/lol/top-lane-tier-list"
    
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
    }
    
    try:
        response = requests.get(url, headers=headers)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Find the champion data rows
        champion_rows = soup.select("div.rt-tr-group")
        
        champion_data = []
        
        for row in champion_rows:
            try:
                # Get champion name
                champion_name_element = row.select_one("div.champion-name")
                if not champion_name_element:
                    continue
                    
                champion_name = champion_name_element.text.strip()
                
                # Get pick rate
                pick_rate_element = row.select("div.rt-td")[3]  # Adjust index as needed
                if not pick_rate_element:
                    continue
                    
                pick_rate_text = pick_rate_element.text.strip()
                pick_rate = float(pick_rate_text.replace('%', ''))
                
                champion_data.append({
                    "Champion": champion_name,
                    "PickRate": pick_rate
                })
                
                print(f"Scraped: {champion_name} - Pick Rate: {pick_rate}%")
                
            except Exception as e:
                print(f"Error processing row: {e}")
                continue
        
        # Add data for champions from other lanes
        lane_urls = [
            "https://u.gg/lol/jungle-tier-list",
            "https://u.gg/lol/mid-lane-tier-list",
            "https://u.gg/lol/adc-tier-list",
            "https://u.gg/lol/support-tier-list"
        ]
        
        for lane_url in lane_urls:
            try:
                lane_response = requests.get(lane_url, headers=headers)
                lane_response.raise_for_status()
                
                lane_soup = BeautifulSoup(lane_response.text, 'html.parser')
                lane_rows = lane_soup.select("div.rt-tr-group")
                
                for row in lane_rows:
                    try:
                        champion_name_element = row.select_one("div.champion-name")
                        if not champion_name_element:
                            continue
                            
                        champion_name = champion_name_element.text.strip()
                        
                        # Skip if we already have this champion
                        if any(d["Champion"] == champion_name for d in champion_data):
                            continue
                        
                        pick_rate_element = row.select("div.rt-td")[3]
                        if not pick_rate_element:
                            continue
                            
                        pick_rate_text = pick_rate_element.text.strip()
                        pick_rate = float(pick_rate_text.replace('%', ''))
                        
                        champion_data.append({
                            "Champion": champion_name,
                            "PickRate": pick_rate
                        })
                        
                        print(f"Scraped: {champion_name} - Pick Rate: {pick_rate}%")
                        
                    except Exception as e:
                        print(f"Error processing row: {e}")
                        continue
                        
            except Exception as e:
                print(f"Error processing lane URL {lane_url}: {e}")
                continue
        
        # Save to CSV (prefer data/ folder)
        df = pd.DataFrame(champion_data)
        import os
        data_path = os.path.join(os.path.dirname(__file__), "data", "champion_pickrates.csv")
        assets_path = os.path.join(os.path.dirname(__file__), "attached_assets", "champion_pickrates.csv")
        os.makedirs(os.path.dirname(data_path), exist_ok=True)
        df.to_csv(data_path, index=False)
        if os.path.exists(os.path.dirname(assets_path)):
            df.to_csv(assets_path, index=False)
        
        print(f"Successfully scraped pick rates for {len(champion_data)} champions and saved to champion_pickrates.csv")
        return True
        
    except Exception as e:
        print(f"Error scraping pick rates: {e}")
        return False

if __name__ == "__main__":
    scrape_champion_pickrates()
