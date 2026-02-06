import pandas as pd
import re
from datetime import datetime
import io
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def clean_version(version):
    """
    Normalize version string format for consistent comparison
    """
    # Handle special cases like "July 10, 2009 Patch" or "Alpha Week 7"
    if not isinstance(version, str):
        return str(version)
    
    # For pure text descriptions, return as is
    if "Patch" in version or "Alpha Week" in version:
        return version
    
    # Remove potential spaces and ensure consistent format
    version = str(version).strip()
    
    # Handle different version formats
    # For versions like 1.0.0.152, we'll keep as is
    # For versions like 25.05, we'll also keep as is
    return version

def find_closest_version_match(target_version, reference_df):
    """
    Find the closest matching version in the reference dataframe
    """
    # Handle special case for 'V' prefix in the target version
    if isinstance(target_version, str) and target_version.upper().startswith('V'):
        target_version_clean = target_version[1:]  # Remove the 'V' prefix
    else:
        target_version_clean = target_version
        
    # Clean the target version
    target_version_clean = clean_version(target_version_clean)
    
    # First try direct match
    direct_match = reference_df[reference_df['clean_version'] == target_version_clean]
    if not direct_match.empty:
        logger.info(f"Found direct match for: {target_version} -> {target_version_clean}")
        return direct_match.iloc[0]['date']
    
    # No direct match found, log warning
    logger.warning(f"No direct match found for version: {target_version} -> {target_version_clean}")
    
    # Try partial match (beginning of version)
    for idx, row in reference_df.iterrows():
        if row['clean_version'].startswith(target_version_clean) or target_version_clean.startswith(row['clean_version']):
            logger.info(f"Found partial match: {row['clean_version']} for {target_version_clean}")
            return row['date']
    
    # Try more flexible matching for cases like "V14.4" versus "14.4"
    for idx, row in reference_df.iterrows():
        ref_version = row['clean_version']
        # Try to match numbers and dots, ignoring other characters
        ref_nums = ''.join([c for c in ref_version if c.isdigit() or c == '.'])
        target_nums = ''.join([c for c in target_version_clean if c.isdigit() or c == '.'])
        
        if ref_nums == target_nums:
            logger.info(f"Found numeric match: {ref_version} for {target_version_clean}")
            return row['date']
    
    # No match found
    logger.error(f"No match found for version: {target_version} -> {target_version_clean}")
    return None

def process_csv_files(reference_file, filtered_file):
    """
    Process the CSV files to match versions and populate release dates
    
    Args:
        reference_file: File object for lol_patch_history.csv
        filtered_file: File object for filtered_lol_patch_history.csv
        
    Returns:
        Tuple of (processed dataframe, stats dictionary)
    """
    try:
        # Read the reference file first to determine encoding
        import chardet
        
        # Detect encoding for reference file
        reference_bytes = reference_file.read()
        reference_result = chardet.detect(reference_bytes)
        reference_encoding = reference_result['encoding']
        reference_file.seek(0)  # Reset file pointer
        
        # Detect encoding for filtered file
        filtered_bytes = filtered_file.read()
        filtered_result = chardet.detect(filtered_bytes)
        filtered_encoding = filtered_result['encoding']
        filtered_file.seek(0)  # Reset file pointer
        
        # Read the CSV files with the appropriate encodings
        reference_df = pd.read_csv(reference_file, encoding=reference_encoding)
        filtered_df = pd.read_csv(filtered_file, encoding=filtered_encoding, sep=";")
        
        # Check if required columns exist
        if 'version' not in reference_df.columns or 'date' not in reference_df.columns:
            return None, {"error": "Reference file missing required columns (version, date)"}
        
        if 'version' not in filtered_df.columns:
            return None, {"error": "Filtered file missing required 'version' column"}
        
        # Add clean_version column to reference_df for matching
        reference_df['clean_version'] = reference_df['version'].apply(clean_version)
        
        # Check if filtered_df already has date column
        if 'date' not in filtered_df.columns:
            filtered_df['date'] = None
        
        # Stats for reporting
        stats = {
            "total_rows": len(filtered_df),
            "matched": 0,
            "unmatched": 0
        }
        
        # Match versions and populate dates
        for idx, row in filtered_df.iterrows():
            version = row['version']
            release_date = find_closest_version_match(version, reference_df)
            
            if release_date:
                filtered_df.at[idx, 'date'] = release_date
                stats["matched"] += 1
            else:
                stats["unmatched"] += 1
        
        # Reorder columns to have date come after version
        cols = filtered_df.columns.tolist()
        version_idx = cols.index('version')
        date_idx = cols.index('date')
        
        if date_idx != version_idx + 1:
            cols.remove('date')
            cols.insert(version_idx + 1, 'date')
            filtered_df = filtered_df[cols]
        
        return filtered_df, stats
    
    except Exception as e:
        logger.error(f"Error processing files: {str(e)}")
        return None, {"error": str(e)}

def get_csv_download_link(df, filename="processed_data.csv"):
    """
    Generate a download link for a dataframe
    """
    csv = df.to_csv(index=False)
    b64 = io.StringIO()
    b64.write(csv)
    return b64.getvalue()
