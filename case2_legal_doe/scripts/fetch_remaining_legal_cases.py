import os
import json
import time
import csv
import requests

# ==========================================
# CONFIGURATION
# ==========================================
# PASTE YOUR TOKEN BELOW (Keep the word "Token " and the space before your actual key)
AUTH_TOKEN = "Token 9153f166ac8abfe39299635847161d8e746bcbb2" 

HEADERS = {
    "Authorization": AUTH_TOKEN,
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}

OUTPUT_JSON = os.path.expanduser("~/nyaya_poc/legal_300_real_cases.json")
OUTPUT_MANIFEST = os.path.expanduser("~/nyaya_poc/legal_case_manifest.csv")

# Slightly broadened query to ensure we hit 100 results without running out of pages
COHORTS = {
    "Way_Mismatch_Controls": '"doctrine of equivalents" AND "substantially different" AND "noninfringement"'
}

CASES_PER_COHORT = 100
BASE_URL = "https://www.courtlistener.com/api/rest/v3/search/"

def fetch_legal_opinions(query: str, target_count: int) -> list:
    extracted_cases = []
    page = 1
    max_retries = 5
    
    while len(extracted_cases) < target_count:
        params = {
            "q": query,
            "type": "o", # Opinions
            "nature_of_suit": "830", # Patent cases
            "page": page
        }
        
        retries = 0
        while retries < max_retries:
            try:
                response = requests.get(BASE_URL, params=params, headers=HEADERS, timeout=30)
                
                if response.status_code == 429:
                    print("  Rate limited. Sleeping for 15 seconds...")
                    time.sleep(15)
                    retries += 1
                    continue
                    
                if response.status_code in [502, 503, 504]:
                    print(f"  Server overloaded ({response.status_code}). Sleeping for 30 seconds before retry...")
                    time.sleep(30)
                    retries += 1
                    continue
                    
                # NEW: Catch the 404 "End of Results" error gracefully
                if response.status_code == 404:
                    print(f"  Reached the end of the database results on page {page}. Stopping search.")
                    return extracted_cases

                if response.status_code == 403:
                    print("\n[ERROR] 403 Forbidden: API token is missing or incorrect.")
                    return extracted_cases
                    
                response.raise_for_status()
                data = response.json()
                
                results = data.get("results", [])
                if not results:
                    print("  No more results found for this query.")
                    return extracted_cases
                    
                for result in results:
                    if len(extracted_cases) >= target_count:
                        break
                        
                    case_name = result.get("caseName", "Unknown Case")
                    docket_number = result.get("docketNumber", "Unknown Docket")
                    date_filed = result.get("dateFiled", "Unknown Date")
                    court = result.get("court", "Unknown Court")
                    snippet = result.get("snippet", "")
                    
                    extracted_cases.append({
                        "case_id": f"DOCKET_{docket_number.replace(' ', '_')}",
                        "case_name": case_name,
                        "date_filed": date_filed,
                        "court": court,
                        "legal_text": snippet
                    })
                    
                page += 1
                time.sleep(1) # Polite delay
                break # Break out of retry loop on success
                
            except requests.exceptions.RequestException as e:
                print(f"  Network error on page {page}: {e}. Retrying in 10s...")
                time.sleep(10)
                retries += 1
                
        if retries >= max_retries:
            print(f"Failed to fetch page {page} after {max_retries} attempts.")
            break
            
    return extracted_cases

if __name__ == "__main__":
    print("Loading existing cases to append data...")
    
    # Load existing JSON
    try:
        with open(OUTPUT_JSON, "r", encoding="utf-8") as f:
            all_cases = json.load(f)
        # Filter to ensure we only have the first 200 cases (in case a previous run appended partial data)
        all_cases = [c for c in all_cases if c.get("cohort") != "Way_Mismatch_Controls"]
        print(f"Loaded {len(all_cases)} existing cases.")
    except Exception as e:
        print(f"Could not load existing JSON. Ensure the file exists. Error: {e}")
        all_cases = []

    # Load existing CSV Manifest
    manifest_rows = []
    try:
        with open(OUTPUT_MANIFEST, "r", encoding="utf-8") as f:
            reader = csv.reader(f)
            manifest_rows = list(reader)
        # Filter manifest to remove partial runs
        manifest_rows = [row for row in manifest_rows if row[4] != "Way_Mismatch_Controls"]
    except Exception as e:
        print(f"Could not load existing CSV. Error: {e}")

    print("\nInitiating extraction for the missing cohort...")
    
    for cohort_name, query in COHORTS.items():
        print(f"Fetching cases for {cohort_name}...")
        new_cases = fetch_legal_opinions(query, CASES_PER_COHORT)
        
        for case in new_cases:
            case["cohort"] = cohort_name
            all_cases.append(case)
            manifest_rows.append([case["case_id"], case["case_name"], case["date_filed"], case["court"], cohort_name])
            
        print(f"-> Successfully processed {len(new_cases)} new cases for {cohort_name}.\n")

    if new_cases:
        # Overwrite with the combined data
        with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
            json.dump(all_cases, f, indent=2)
            
        with open(OUTPUT_MANIFEST, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerows(manifest_rows)

        print(f"SUCCESS!")
        print(f"Total patent cases now securely saved: {len(all_cases)}")
    else:
        print("FAILED to fetch any new cases.")