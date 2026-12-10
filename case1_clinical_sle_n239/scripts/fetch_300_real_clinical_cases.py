import os
import json
import time
import csv
import urllib.request
import urllib.parse
import xml.etree.ElementTree as ET

# ==========================================
# CONFIGURATION
# ==========================================
EMAIL = "research@polevault.in"
BASE_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
OUTPUT_JSON = os.path.expanduser("~/nyaya_poc/pmc_300_real_cases.json")
OUTPUT_MANIFEST = os.path.expanduser("~/nyaya_poc/pmc_case_manifest.csv")

# Defining the 3 distinct cohorts to eliminate selection bias
COHORTS = {
    "Idiopathic_SLE": '("Systemic Lupus Erythematosus"[Title]) AND "Case Reports"[Publication Type] AND open access[filter]',
    "Drug_Induced_Lupus": '("Drug-Induced Lupus"[Title] OR ("Lupus"[Title/Abstract] AND "Hydralazine"[Title/Abstract])) AND "Case Reports"[Publication Type] AND open access[filter]',
    "Negative_Controls": '("Rosacea"[Title] OR "Dermatomyositis"[Title] OR "Rheumatoid Arthritis"[Title]) AND "Case Reports"[Publication Type] AND open access[filter]'
}

CASES_PER_COHORT = 100

def fetch_pmc_ids(query: str, retmax: int) -> list:
    encoded_query = urllib.parse.quote(query)
    search_url = f"{BASE_URL}/esearch.fcgi?db=pmc&term={encoded_query}&retmax={retmax}&retmode=json&email={EMAIL}"
    try:
        response = urllib.request.urlopen(search_url)
        data = json.loads(response.read().decode('utf-8'))
        return data.get('esearchresult', {}).get('idlist', [])
    except Exception as e:
        print(f"Error fetching IDs: {e}")
        return []

def download_and_parse_xml(id_list: list, cohort_name: str) -> list:
    if not id_list:
        return []
    
    ids_str = ",".join(id_list)
    fetch_url = f"{BASE_URL}/efetch.fcgi?db=pmc&id={ids_str}&retmode=xml&email={EMAIL}"
    extracted_cases = []
    
    try:
        response = urllib.request.urlopen(fetch_url)
        xml_data = response.read().decode('utf-8')
        root = ET.fromstring(xml_data)
        
        for article in root.findall('.//article'):
            # Extract PMC ID
            pmcid_elem = article.find('.//article-id[@pub-id-type="pmc"]')
            pmcid = pmcid_elem.text if pmcid_elem is not None else "UNKNOWN"
            
            # Extract Year
            pub_date = article.find('.//pub-date/year')
            year = pub_date.text if pub_date is not None else "Unknown"
            
            # Extract Title (This serves as our Ground Truth Reference Standard)
            title_elem = article.find('.//article-title')
            title = "".join(title_elem.itertext()).strip() if title_elem is not None else "No Title"
            
            # Extract Abstract & Body
            abstract_elem = article.find('.//abstract')
            abstract_text = "".join(abstract_elem.itertext()).strip() if abstract_elem is not None else ""
            body_elem = article.find('.//body')
            body_text = "".join(body_elem.itertext()).strip() if body_elem is not None else ""
            
            # We combine abstract and the first 2500 chars of the body to ensure lab values (ANA) are captured
            clinical_text = f"ABSTRACT:\n{abstract_text}\n\nCASE DETAILS:\n{body_text[:2500]}"
            
            extracted_cases.append({
                "pmc_id": f"PMC{pmcid}",
                "cohort": cohort_name,
                "year": year,
                "title": title,
                "clinical_text": clinical_text.strip()
            })
            
        return extracted_cases
    except Exception as e:
        print(f"Error parsing XML for cohort {cohort_name}: {e}")
        return []

if __name__ == "__main__":
    all_cases = []
    manifest_rows = [["PMCID", "Publication_Year", "Cohort_Class", "Reference_Standard_Title"]]
    
    print("Initiating extraction of 300 balanced real-world cases from PubMed Central...\n")
    
    for cohort_name, query in COHORTS.items():
        print(f"Fetching IDs for {cohort_name}...")
        pmc_ids = fetch_pmc_ids(query, CASES_PER_COHORT)
        print(f"Found {len(pmc_ids)} IDs. Downloading full text...")
        
        time.sleep(2)  # Polite delay for NCBI API limits
        cases = download_and_parse_xml(pmc_ids, cohort_name)
        
        for case in cases:
            all_cases.append(case)
            manifest_rows.append([case["pmc_id"], case["year"], case["cohort"], case["title"]])
            
        print(f"-> Successfully processed {len(cases)} cases for {cohort_name}.\n")
        time.sleep(2)

    # Save execution JSON
    with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
        json.dump(all_cases, f, indent=2)
        
    # Save reviewer manifest CSV
    with open(OUTPUT_MANIFEST, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerows(manifest_rows)

    print(f"SUCCESS!")
    print(f"Saved {len(all_cases)} total cases for execution to: {OUTPUT_JSON}")
    print(f"Saved Case Manifest for reviewers to: {OUTPUT_MANIFEST}")