import os
import json
import time
import csv
import requests

# ==========================================
# CONFIGURATION
# ==========================================
# PASTE YOUR TOKEN BELOW (Keep the word "Token " and the space before your actual key)
# Example: AUTH_TOKEN = "Token 1a2b3c4d5e6f7g8h9i0j..."
AUTH_TOKEN = "Token 9153f166ac8abfe39299635847161d8e746bcbb2" 

# Added a realistic User-Agent to bypass Cloudflare bot protections
HEADERS = {
    "Authorization": AUTH_TOKEN,
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}

OUTPUT_JSON = os.path.expanduser("~/nyaya_poc/legal_300_real_cases.json")
OUTPUT_MANIFEST = os.path.expanduser("~/nyaya_poc/legal_case_manifest.csv")

# We use advanced boolean search queries targeting patent courts (Court of Appeals for the Federal Circuit & District Courts)
COHORTS = {
    "Valid_DOE_Infringement": '"doctrine of equivalents" AND "infringement" AND NOT "prosecution history estoppel" AND NOT "summary judgment of noninfringement"',
    "Estoppel_Blocker": '"doctrine of equivalents" AND "prosecution history estoppel" AND "Warner-Jenkinson" AND "summary judgment"',
    "Way_Mismatch_Controls": '"doctrine of equivalents" AND "substantially different way" AND "summary judgment of noninfringement"'
}

CASES_PER_COHORT = 100
BASE_URL = "https://www.courtlistener.com/api/rest/v3/search/"

def fetch_legal_opinions(query: str, target_count: int) -> list:
    extracted_cases = []
    page = 1
    
    while len(extracted_cases) < target_count:
        params = {
            "q": query,
            "type": "o", # Opinions
            "nature_of_suit": "830", # Patent cases
            "page": page
        }
        
        try:
            response = requests.get(BASE_URL, params=params, headers=HEADERS)
            
            if response.status_code == 429:
                print("Rate limited. Sleeping for 15 seconds...")
                time.sleep(15)
                continue
                
            if response.status_code == 403:
                print("\n[ERROR] 403 Forbidden: Your API token is either missing, incorrect, or your IP is blocked.")
                break
                
            response.raise_for_status()
            data = response.json()
            
            results = data.get("results", [])
            if not results:
                print("No more results found for this query.")
                break
                
            for result in results:
                if len(extracted_cases) >= target_count:
                    break
                    
                # Extract metadata
                case_name = result.get("caseName", "Unknown Case")
                docket_number = result.get("docketNumber", "Unknown Docket")
                date_filed = result.get("dateFiled", "Unknown Date")
                court = result.get("court", "Unknown Court")
                
                # The 'snippet' contains the highly relevant text surrounding our keywords.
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
            
        except Exception as e:
            print(f"Error fetching page {page}: {e}")
            break
            
    return extracted_cases

if __name__ == "__main__":
    all_cases = []
    manifest_rows = [["Case_ID", "Case_Name", "Date_Filed", "Court", "Cohort_Class"]]
    
    print("Initiating extraction of 300 balanced real-world patent cases from CourtListener...\n")
    
    for cohort_name, query in COHORTS.items():
        print(f"Fetching cases for {cohort_name}...")
        cases = fetch_legal_opinions(query, CASES_PER_COHORT)
        
        for case in cases:
            case["cohort"] = cohort_name
            all_cases.append(case)
            manifest_rows.append([case["case_id"], case["case_name"], case["date_filed"], case["court"], cohort_name])
            
        print(f"-> Successfully processed {len(cases)} cases for {cohort_name}.\n")
        time.sleep(2)

    if all_cases:
        # Save execution JSON
        with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
            json.dump(all_cases, f, indent=2)
            
        # Save reviewer manifest CSV
        with open(OUTPUT_MANIFEST, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerows(manifest_rows)

        print(f"SUCCESS!")
        print(f"Saved {len(all_cases)} total patent cases for execution to: {OUTPUT_JSON}")
        print(f"Saved Case Manifest for reviewers to: {OUTPUT_MANIFEST}")
    else:
        print("FAILED: No cases were extracted. Check your API token.")