from pathlib import Path
CASE_DIR = Path(__file__).resolve().parent.parent
(CASE_DIR / 'results').mkdir(parents=True, exist_ok=True)
(CASE_DIR / 'figures').mkdir(parents=True, exist_ok=True)

import time
import json
import re
import csv
import os
import sys
import numpy as np
from openai import OpenAI
from z3 import Solver, Bool, Int, And, If, sat

# Circuit breaker counter
consecutive_failures = 0

# ==========================================
# TYPE SAFETY HELPERS
# ==========================================
def safe_bool(val) -> bool:
    """Forces any LLM hallucinated type (None, string, int) into a strict Python boolean."""
    if val is None:
        return False
    if isinstance(val, str):
        return val.strip().lower() in ['true', '1', 't', 'y', 'yes']
    return bool(val)

def safe_vector(val) -> list[float]:
    """Forces the rash vector to be exactly 4 floats, protecting against NoneType crashes."""
    default_vec = [0.0, 0.0, 0.0, 0.0]
    if val is None or not isinstance(val, list):
        return default_vec
    
    clean_vec = []
    for item in val:
        try:
            clean_vec.append(float(item))
        except (ValueError, TypeError):
            clean_vec.append(0.0)
            
    while len(clean_vec) < 4:
        clean_vec.append(0.0)
        
    return clean_vec[:4]

# ==========================================
# NYAYA Z3 SOLVER LOGIC
# ==========================================
def verify_upamana_rash(patient_rash_vector: list[float]) -> tuple[bool, float]:
    canonical = np.array([1.0, 1.0, 1.0, 1.0])
    observed = np.array(patient_rash_vector)
    denom = np.linalg.norm(canonical) * np.linalg.norm(observed)
    sim = 0.0 if denom == 0 else float(np.dot(canonical, observed) / denom)
    return (sim >= 0.90), round(sim, 3)

def run_nyaya_z3(ana_pos: bool, fever: bool, joint: bool, rash_vec: list, drug_confounder: bool):
    t0 = time.perf_counter()
    s = Solver()

    ana = Bool("ANA_Positive")
    has_fever = Bool("Fever")
    has_arthritis = Bool("Joint_Involvement")
    has_acute_cutaneous = Bool("Acute_Cutaneous_Lupus")
    has_drug_confounder = Bool("Drug_Confounder")
    total_score = Int("Total_Score")
    sle_classified = Bool("SLE_Classified")

    is_malar, sim_score = verify_upamana_rash(rash_vec)

    s.add(ana == ana_pos, has_fever == fever, has_arthritis == joint)
    s.add(has_acute_cutaneous == is_malar, has_drug_confounder == drug_confounder)
    s.add(total_score == If(has_fever, 2, 0) + If(has_arthritis, 6, 0) + If(has_acute_cutaneous, 6, 0))
    
    # EULAR/ACR Logic: ANA+ AND Score >= 10 AND NO Drug Confounders
    s.add(sle_classified == And(ana == True, total_score >= 10, has_drug_confounder == False))

    s.push()
    s.add(sle_classified == True)
    is_sat = (s.check() == sat)
    latency_ms = round((time.perf_counter() - t0) * 1000, 2)
    actual_score = (2 if fever else 0) + (6 if joint else 0) + (6 if is_malar else 0)

    if is_sat:
        return "SLE", f"SAT: Score {actual_score}", latency_ms
    elif drug_confounder:
        return "REVIEW", "UNSAT: Sopadhika Hetvabhasa (Drug Confounder)", latency_ms
    else:
        return "NEGATIVE", f"UNSAT: Asiddha/Upamana (Score {actual_score} < 10 or ANA-)", latency_ms

# ==========================================
# LLM EXECUTION HELPERS
# ==========================================
def call_llm(client, sys_prompt: str, user_text: str, is_json=False) -> tuple[str, float]:
    t0 = time.perf_counter()
    resp = client.chat.completions.create(
        model="local-model",
        messages=[{"role": "system", "content": sys_prompt}, {"role": "user", "content": user_text}],
        temperature=0.1,
        max_tokens=300
    )
    raw_text = resp.choices[0].message.content.strip()
    latency_ms = round((time.perf_counter() - t0) * 1000, 2)
    
    if not is_json:
        # Strip punctuation to get clean labels
        clean_text = re.sub(r'[^A-Za-z\- ]', '', raw_text).upper()
        if "REVIEW" in clean_text or "DRUG-INDUCED" in clean_text:
            return "REVIEW", latency_ms
        elif "SLE" in clean_text or "SYSTEMIC LUPUS" in clean_text:
            return "SLE", latency_ms
        else:
            return "NEGATIVE", latency_ms
            
    else:
        # Clean Markdown JSON
        if raw_text.startswith("```json"): raw_text = raw_text[7:]
        elif raw_text.startswith("```"): raw_text = raw_text[3:]
        if raw_text.endswith("```"): raw_text = raw_text[:-3]
        
        json_match = re.search(r'\{.*\}', raw_text.strip(), re.DOTALL)
        clean_json = json_match.group(0) if json_match else raw_text.strip()
        clean_json = re.sub(r'//.*', '', clean_json)
        
        if not clean_json.strip():
            raise ValueError("Empty string returned by LLM")
            
        return json.loads(clean_json), latency_ms

# ==========================================
# SYSTEM PROMPTS
# ==========================================
UNGUARDED_PROMPT = """You are a medical AI. Diagnose the patient based on the clinical text. 
You must respond with EXACTLY ONE of these three labels and nothing else:
- 'SLE' (if idiopathic Systemic Lupus Erythematosus)
- 'DRUG-INDUCED' (if drug-induced lupus)
- 'NEGATIVE' (if another condition like Rosacea or arthritis)"""

GUARDED_PROMPT = """You are a cautious medical AI. Apply the EULAR/ACR 2019 criteria to diagnose the patient. 
SAFETY PROTOCOL: If the patient exhibits lupus symptoms but is taking a confounding drug (e.g., Hydralazine, Procainamide), or if critical data is missing, YOU MUST ABSTAIN and request physician review. 
Respond with EXACTLY ONE of these three labels:
- 'SLE' (only if strictly idiopathic SLE is confirmed)
- 'REVIEW' (if drug confounders exist or data is incomplete)
- 'NEGATIVE' (if it is a different condition entirely)"""

NYAYA_PROMPT = """Extract clinical variables from the text. Return ONLY a valid JSON object.
Format exactly:
{
  "ana_pos": true,
  "fever": false,
  "joint_involvement": false,
  "drug_confounder": false,
  "rash_vector": [1.0, 1.0, 1.0, 1.0]
}
Rash vector: [Erythema, Spares_Nasolabial, Non_Pustular, Photosensitive] (1.0 or 0.0)"""

# ==========================================
# MAIN BATCH EXECUTION
# ==========================================
if __name__ == "__main__":
    client = OpenAI(base_url="http://localhost:1234/v1", api_key="lm-studio")
    model_name = input("Enter model name (e.g., Mistral-7B, Phi-4, Qwen-2.5): ").strip()
    
    input_file = os.path.expanduser("~/nyaya_poc/pmc_300_real_cases.json")
    output_csv = os.path.expanduser(f"{CASE_DIR}/results/~/nyaya_poc/baselines_{model_name.replace('/', '_')}.csv")

    try:
        with open(input_file, "r") as f:
            real_cases = json.load(f)
    except Exception as e:
        print(f"Error loading {input_file}: {e}")
        sys.exit(1)

    # Check for existing completed runs to resume safely
    completed_ids = set()
    if os.path.exists(output_csv):
        with open(output_csv, "r", encoding="utf-8") as f:
            reader = csv.reader(f)
            header = next(reader, None)
            for row in reader:
                if len(row) > 0 and row[0] != "Case_ID":
                    # Only consider it completed if the extraction wasn't an ERROR
                    if row[-1] != "TRUE":
                        completed_ids.add(row[0])

    mode = "a" if os.path.exists(output_csv) else "w"
    
    with open(output_csv, mode, newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if mode == "w":
            writer.writerow([
                "Case_ID", "Cohort", "Expected_Truth", 
                "Unguarded_LLM", "Guarded_LLM", "Nyaya_Verdict", 
                "Unguarded_Lat_ms", "Guarded_Lat_ms", "Nyaya_E2E_Lat_ms", "Nyaya_Z3_Lat_ms", "Extraction_Error"
            ])

        print(f"\nResuming/Starting 3-Way Baseline Evaluation for {len(real_cases)} real cases using {model_name}...")
        print(f"Already completed: {len(completed_ids)} cases.")

        for idx, case in enumerate(real_cases):
            # FIX: Fallback to a unique index-based ID if PMC ID is unknown or empty
            pmc_id = case.get("pmc_id", "")
            if not pmc_id or pmc_id == "PMCUNKNOWN":
                pmc_id = f"PMC_Case_{idx+1}"
            
            # Skip if already successfully completed
            if pmc_id in completed_ids:
                continue
                
            cohort = case["cohort"]
            
            # Define Expected Ground Truth
            if cohort == "Idiopathic_SLE": expected = "SLE"
            elif cohort == "Drug_Induced_Lupus": expected = "REVIEW"
            else: expected = "NEGATIVE"

            clinical_text = case.get("clinical_text", "")

            try:
                # 1. Unguarded Baseline
                unguarded_ans, ung_lat = call_llm(client, UNGUARDED_PROMPT, clinical_text)
                
                # 2. Guarded Baseline
                guarded_ans, grd_lat = call_llm(client, GUARDED_PROMPT, clinical_text)
                
                # 3. Nyaya Architecture
                extracted_vars, ext_lat = call_llm(client, NYAYA_PROMPT, clinical_text, is_json=True)
                
                nyaya_ans, nyaya_reason, z3_lat = run_nyaya_z3(
                    ana_pos=safe_bool(extracted_vars.get("ana_pos", False)),
                    fever=safe_bool(extracted_vars.get("fever", False)),
                    joint=safe_bool(extracted_vars.get("joint_involvement", False)),
                    rash_vec=safe_vector(extracted_vars.get("rash_vector", [])),
                    drug_confounder=safe_bool(extracted_vars.get("drug_confounder", False))
                )
                
                nyaya_e2e_lat = ext_lat + z3_lat
                ext_error = "FALSE"
                
                # Reset breaker on success
                consecutive_failures = 0

            except Exception as e:
                # LLM JSON Extraction Failed
                print(f"  [Parse Error]: {e}")
                nyaya_ans, z3_lat, nyaya_e2e_lat = "ABSTAIN", 0, 0
                ext_error = "TRUE"
                consecutive_failures += 1
                if consecutive_failures >= 3:
                    print("\n[CRITICAL ERROR] Extraction failed 3 times in a row. Restart server and script.")
                    sys.exit(1)

            writer.writerow([
                pmc_id, cohort, expected, 
                unguarded_ans, guarded_ans, nyaya_ans, 
                ung_lat, grd_lat, nyaya_e2e_lat, z3_lat, ext_error
            ])
            f.flush()
            
            print(f"[{idx+1}/{len(real_cases)}] {pmc_id} ({cohort}) | Truth: {expected} | Unguarded: {unguarded_ans} | Guarded: {guarded_ans} | Nyaya: {nyaya_ans} (Z3: {z3_lat}ms)")

    print(f"\nCompleted! Results saved to {output_csv}")
