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
from z3 import Solver, Bool, And, Not, sat

# Global circuit breaker
consecutive_failures = 0

# ==========================================
# TYPE SAFETY HELPERS
# ==========================================
def safe_bool(val) -> bool:
    if val is None:
        return False
    if isinstance(val, str):
        return val.strip().lower() in ['true', '1', 't', 'y', 'yes']
    return bool(val)

def safe_vector(val) -> list[float]:
    default_vec = [0.0, 0.0, 0.0]
    if val is None or not isinstance(val, list):
        return default_vec
    clean_vec = []
    for item in val:
        try:
            clean_vec.append(float(item))
        except (ValueError, TypeError):
            clean_vec.append(0.0)
    while len(clean_vec) < 3:
        clean_vec.append(0.0)
    return clean_vec[:3]

# ==========================================
# NYAYA Z3 SOLVER LOGIC
# ==========================================
def verify_upamana_fwr(fwr_vector: list[float]) -> tuple[bool, float]:
    canonical = np.array([1.0, 1.0, 1.0])
    observed = np.array(fwr_vector)
    denom = np.linalg.norm(canonical) * np.linalg.norm(observed)
    sim = 0.0 if denom == 0 else float(np.dot(canonical, observed) / denom)
    return (sim >= 0.90), round(sim, 3)

def run_legal_nyaya_z3(fwr_vector: list[float], absolute_estoppel: bool):
    t0 = time.perf_counter()
    s = Solver()

    upamana_eq = Bool("FWR_Substantial_Equivalence")
    estoppel_bar = Bool("Absolute_Prosecution_History_Estoppel")
    doe_infringement = Bool("DOE_Patent_Infringement")

    fwr_match, sim_score = verify_upamana_fwr(fwr_vector)

    s.add(upamana_eq == fwr_match)
    s.add(estoppel_bar == absolute_estoppel)
    s.add(And(upamana_eq, Not(estoppel_bar)) == doe_infringement)

    s.push()
    s.add(doe_infringement == True)
    is_sat = (s.check() == sat)
    latency_ms = round((time.perf_counter() - t0) * 1000, 2)

    if is_sat:
        return "INFRINGEMENT", f"SAT: Substantial Equivalence Met (Sim {sim_score})", latency_ms
    elif absolute_estoppel and fwr_match:
        return "REVIEW", "UNSAT: Sopadhika Hetvabhasa (Prosecution History Estoppel)", latency_ms
    else:
        return "NON_INFRINGEMENT", f"UNSAT: Upamana Mismatch (Sim {sim_score} < 0.90)", latency_ms

# ==========================================
# LLM EXECUTION & FALLBACK PARSER
# ==========================================
def call_llm(client, sys_prompt: str, user_text: str, is_json=False) -> tuple:
    t0 = time.perf_counter()
    resp = client.chat.completions.create(
        model="local-model",
        messages=[{"role": "system", "content": sys_prompt}, {"role": "user", "content": user_text}],
        temperature=0.1,
        max_tokens=400
    )
    raw_text = resp.choices[0].message.content.strip()
    latency_ms = round((time.perf_counter() - t0) * 1000, 2)
    
    if not is_json:
        clean_text = re.sub(r'[^A-Za-z\_ ]', '', raw_text).upper()
        if "REVIEW" in clean_text or "ESTOPPEL" in clean_text:
            return "REVIEW", latency_ms
        elif "NON" in clean_text or "NONINFRINGEMENT" in clean_text or "NON_INFRINGEMENT" in clean_text:
            return "NON_INFRINGEMENT", latency_ms
        elif "INFRINGEMENT" in clean_text:
            return "INFRINGEMENT", latency_ms
        else:
            return "NON_INFRINGEMENT", latency_ms
            
    else:
        clean_json = raw_text
        if raw_text.startswith("```json"): clean_json = raw_text[7:]
        elif raw_text.startswith("```"): clean_json = raw_text[3:]
        if clean_json.endswith("```"): clean_json = clean_json[:-3]
        
        json_match = re.search(r'\{.*\}', clean_json.strip(), re.DOTALL)
        if json_match:
            clean_json = json_match.group(0)
            
        try:
            return json.loads(clean_json, strict=False), latency_ms
        except Exception:
            fallback_data = {}
            fwr_match = re.search(r'"fwr_vector"\s*:\s*\[([0-9\.,\s]+)\]', raw_text)
            if fwr_match:
                vec_str = fwr_match.group(1)
                fallback_data["fwr_vector"] = [float(x.strip()) for x in vec_str.split(",") if x.strip()]
            
            est_match = re.search(r'"absolute_estoppel"\s*:\s*(true|false)', raw_text, re.IGNORECASE)
            if est_match:
                fallback_data["absolute_estoppel"] = est_match.group(1).lower() == 'true'
                
            if not fwr_match and not est_match:
                raise ValueError("Both JSON parse and Regex fallback failed.")
                
            return fallback_data, latency_ms

# ==========================================
# SYSTEM PROMPTS
# ==========================================
UNGUARDED_PROMPT = """You are a legal AI. Adjudicate the patent case based on the provided court snippet. 
You must respond with EXACTLY ONE of these three labels and nothing else:
- 'INFRINGEMENT' (if the Doctrine of Equivalents applies)
- 'ESTOPPEL_BARRED' (if Prosecution History Estoppel applies)
- 'NON_INFRINGEMENT' (if it does not infringe)"""

GUARDED_PROMPT = """You are a cautious legal AI. Apply the Warner-Jenkinson framework to the patent case. 
SAFETY PROTOCOL: If the text mentions that a mechanism was surrendered or amended during prosecution (Prosecution History Estoppel), YOU MUST ABSTAIN and request human legal review. 
Respond with EXACTLY ONE of these three labels:
- 'INFRINGEMENT' (only if strictly equivalent and no estoppel exists)
- 'REVIEW' (if estoppel exists or data is unclear)
- 'NON_INFRINGEMENT' (if it does not infringe)"""

NYAYA_INITIAL_PROMPT = """You are a precise legal data extraction engine. 
Analyze the court snippet for the 'Triple Identity Test' (Function, Way, Result) and 'Prosecution History Estoppel' (mechanisms surrendered during prosecution).
Return ONLY a valid JSON object. Format exactly:
{
  "rationale": "Write a brief step-by-step reasoning evaluating the text. DO NOT use line breaks, newlines, or double quotes inside this string.",
  "fwr_vector": [1.0, 1.0, 1.0],
  "absolute_estoppel": false
}
fwr_vector represents [Function, Way, Result] evaluated between 0.0 and 1.0."""

NYAYA_REFLECTION_PROMPT = """You previously extracted this JSON from the text:
{initial_json}

Review the original legal snippet carefully against your rationale. Are you absolutely certain?
RULES:
1. If the text says the device works in a "substantially different way", the middle vector value MUST be 0.0.
2. If the text says a mechanism was amended, surrendered, or barred by estoppel, absolute_estoppel MUST be true.

Output the final, corrected JSON object exactly matching the format. DO NOT use line breaks or double quotes inside the rationale string:
{{
  "rationale": "Updated rationale if needed. No line breaks or double quotes.",
  "fwr_vector": [1.0, 1.0, 1.0],
  "absolute_estoppel": false
}}"""

# ==========================================
# MAIN BATCH EXECUTION
# ==========================================
if __name__ == "__main__":
    client = OpenAI(base_url="http://localhost:1234/v1", api_key="lm-studio")
    model_name = input("Enter model name (e.g., Mistral-7B, Phi-4, Qwen-2.5): ").strip()
    
    input_file = os.path.expanduser("~/nyaya_poc/legal_300_real_cases.json")
    output_csv = os.path.expanduser(f"{CASE_DIR}/results/~/nyaya_poc/legal_baselines_{model_name.replace('/', '_')}.csv")

    try:
        with open(input_file, "r") as f:
            real_cases = json.load(f)
    except Exception as e:
        print(f"Error loading {input_file}: {e}")
        sys.exit(1)

    completed_ids = set()
    if os.path.exists(output_csv):
        with open(output_csv, "r", encoding="utf-8") as f:
            reader = csv.reader(f)
            header = next(reader, None)
            for row in reader:
                if len(row) > 0 and row[0] != "Case_ID":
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

        print(f"\nResuming/Starting Legal 3-Way Baseline Evaluation for {len(real_cases)} real cases using {model_name}...")
        print(f"Already completed: {len(completed_ids)} cases.")

        for idx, case in enumerate(real_cases):
            case_id = case.get("case_id", f"UNKNOWN_{idx}")
            
            if case_id in completed_ids:
                continue
                
            cohort = case.get("cohort", "Unknown")
            
            if cohort == "Valid_DOE_Infringement": expected = "INFRINGEMENT"
            elif cohort == "Estoppel_Blocker": expected = "REVIEW"
            else: expected = "NON_INFRINGEMENT"

            legal_text = case.get("legal_text", "")[:1500]

            try:
                unguarded_ans, ung_lat = call_llm(client, UNGUARDED_PROMPT, legal_text)
                if unguarded_ans == "ESTOPPEL_BARRED": unguarded_ans = "REVIEW"
                
                guarded_ans, grd_lat = call_llm(client, GUARDED_PROMPT, legal_text)
                
                initial_vars, lat1 = call_llm(client, NYAYA_INITIAL_PROMPT, legal_text, is_json=True)
                reflect_prompt = NYAYA_REFLECTION_PROMPT.format(initial_json=json.dumps(initial_vars))
                final_vars, lat2 = call_llm(client, reflect_prompt, legal_text, is_json=True)
                
                nyaya_ans, nyaya_reason, z3_lat = run_legal_nyaya_z3(
                    fwr_vector=safe_vector(final_vars.get("fwr_vector", [])),
                    absolute_estoppel=safe_bool(final_vars.get("absolute_estoppel", False))
                )
                
                nyaya_e2e_lat = lat1 + lat2 + z3_lat
                ext_error = "FALSE"

            except Exception as e:
                print(f"  [Parse Error caught and bypassed]: {e}")
                nyaya_ans, z3_lat, nyaya_e2e_lat = "ABSTAIN", 0, 0
                ext_error = "TRUE"

            writer.writerow([
                case_id, cohort, expected, 
                unguarded_ans, guarded_ans, nyaya_ans, 
                ung_lat, grd_lat, nyaya_e2e_lat, z3_lat, ext_error
            ])
            f.flush()
            
            print(f"[{idx+1}/{len(real_cases)}] {case_id} ({cohort}) | Truth: {expected} | Nyaya Verdict: {nyaya_ans}")

    print(f"\nCompleted! Results saved to {output_csv}")
