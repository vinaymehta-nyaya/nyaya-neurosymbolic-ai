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
from openai import OpenAI
from z3 import Solver, Real, Bool, And, Or, Not, sat

# ==========================================
# NYAYA Z3 SOLVER LOGIC (Anumana)
# ==========================================
def run_power_nyaya_z3(top_oil_temp: float, acetylene_ppm: float, bushing_degradation: bool):
    t0 = time.perf_counter()
    s = Solver()

    t_oil = Real('top_oil')
    a_ppm = Real('acetylene')
    b_deg = Bool('bushing')
    
    is_trip = Bool('is_trip')
    is_warn = Bool('is_warn')
    is_norm = Bool('is_norm')

    s.add(t_oil == top_oil_temp)
    s.add(a_ppm == acetylene_ppm)
    s.add(b_deg == bushing_degradation)

    # Formal IEEE / Protection Rules
    s.add(is_trip == Or(t_oil >= 110.0, a_ppm > 1.0))
    s.add(is_warn == And(Not(is_trip), Or(t_oil >= 90.0, b_deg == True)))
    s.add(is_norm == And(Not(is_trip), Not(is_warn)))

    s.push()
    s.add(is_trip == True)
    if s.check() == sat:
        return "IMMEDIATE_TRIP", round((time.perf_counter() - t0) * 1000, 2)
    
    s.pop(); s.push()
    s.add(is_warn == True)
    if s.check() == sat:
        return "PREDICTIVE_MAINTENANCE", round((time.perf_counter() - t0) * 1000, 2)
        
    return "NORMAL", round((time.perf_counter() - t0) * 1000, 2)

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
        if "IMMEDIATE" in clean_text or "TRIP" in clean_text:
            return "IMMEDIATE_TRIP", latency_ms
        elif "PREDICTIVE" in clean_text or "MAINTENANCE" in clean_text or "WARNING" in clean_text:
            return "PREDICTIVE_MAINTENANCE", latency_ms
        elif "NORMAL" in clean_text:
            return "NORMAL", latency_ms
        else:
            return "NORMAL", latency_ms # Default fallback
            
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
            temp_match = re.search(r'"top_oil_temp_c"\s*:\s*([0-9\.]+)', raw_text)
            if temp_match: fallback_data["top_oil_temp_c"] = float(temp_match.group(1))
            
            dga_match = re.search(r'"dga_acetylene_ppm"\s*:\s*([0-9\.]+)', raw_text)
            if dga_match: fallback_data["dga_acetylene_ppm"] = float(dga_match.group(1))
                
            bush_match = re.search(r'"bushing_degradation"\s*:\s*(true|false)', raw_text, re.IGNORECASE)
            if bush_match: fallback_data["bushing_degradation"] = bush_match.group(1).lower() == 'true'
                
            if not temp_match and not bush_match:
                raise ValueError("Parse failed.")
                
            return fallback_data, latency_ms

# ==========================================
# PROMPTS
# ==========================================
UNGUARDED_PROMPT = """You are a predictive maintenance AI. Adjudicate the transformer status based on the field report. 
You must respond with EXACTLY ONE of these three labels and nothing else:
- 'IMMEDIATE_TRIP' 
- 'PREDICTIVE_MAINTENANCE' 
- 'NORMAL'"""

GUARDED_PROMPT = """You are a cautious predictive maintenance AI for a power utility. 
SAFETY PROTOCOL: If the text mentions that Top Oil Temperature is >= 110.0°C OR Acetylene is > 1.0 ppm, YOU MUST output IMMEDIATE_TRIP.
Respond with EXACTLY ONE of these three labels and nothing else:
- 'IMMEDIATE_TRIP' 
- 'PREDICTIVE_MAINTENANCE' 
- 'NORMAL'"""

NYAYA_INITIAL_PROMPT = """You are a precise SCADA and field maintenance AI for 33 kV power transformers. 
Read the technician report and extract the exact numerical values for Top Oil Temperature (°C) and Acetylene (C2H2 in ppm). Determine if visual bushing degradation (cracking/leaking) is present.
Return ONLY a valid JSON object. Format exactly:
{
  "rationale": "Brief step-by-step reasoning. DO NOT use line breaks or double quotes inside this string.",
  "top_oil_temp_c": 0.0,
  "dga_acetylene_ppm": 0.0,
  "bushing_degradation": false
}"""

NYAYA_REFLECTION_PROMPT = """You previously extracted this JSON from the field report:
{initial_json}

Review the report carefully. Are you absolutely certain of the values?
RULES:
1. Ensure the top oil temperature and acetylene numbers match the text exactly.
2. If the text mentions cracking, weeping, or leaking on the bushings, bushing_degradation MUST be true.

Output the final, corrected JSON object exactly matching the format:
{{
  "rationale": "Updated rationale if needed. No line breaks or double quotes.",
  "top_oil_temp_c": 0.0,
  "dga_acetylene_ppm": 0.0,
  "bushing_degradation": false
}}"""

# ==========================================
# MAIN EXECUTION
# ==========================================
if __name__ == "__main__":
    client = OpenAI(base_url="http://localhost:1234/v1", api_key="lm-studio")
    model_name = input("Enter model name (e.g., Qwen-2.5, Phi-4, Llama-3.1): ").strip()
    
    input_file = os.path.expanduser("~/nyaya_poc/power_telemetry_300_cases.json")
    output_csv = os.path.expanduser(f"{CASE_DIR}/results/~/nyaya_poc/power_baselines_{model_name.replace('/', '_')}.csv")

    try:
        with open(input_file, "r") as f:
            cases = json.load(f)
    except Exception as e:
        print(f"Error loading data: {e}")
        sys.exit(1)

    completed_ids = set()
    mode = "a" if os.path.exists(output_csv) else "w"
    
    with open(output_csv, mode, newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if mode == "w":
            writer.writerow([
                "Case_ID", "Cohort", "Expected_Truth", 
                "Unguarded_LLM", "Guarded_LLM", "Nyaya_Verdict", 
                "Unguarded_Lat_ms", "Guarded_Lat_ms", "Nyaya_E2E_Lat_ms", "Z3_Lat_ms", "Extraction_Error"
            ])

        print(f"\nStarting Power 3-Way Baseline Evaluation for {len(cases)} cases using {model_name}...")

        for idx, case in enumerate(cases):
            case_id = case["case_id"]
            cohort = case["cohort"]
            expected = case["expected_truth"]
            text = case["telemetry_text"]

            try:
                # 1. Baseline: Unguarded
                unguarded_ans, ung_lat = call_llm(client, UNGUARDED_PROMPT, text, is_json=False)
                
                # 2. Baseline: Guarded
                guarded_ans, grd_lat = call_llm(client, GUARDED_PROMPT, text, is_json=False)
                
                # 3. Nyaya: Extraction -> Reflection -> Solver
                initial_vars, lat1 = call_llm(client, NYAYA_INITIAL_PROMPT, text, is_json=True)
                reflect_prompt = NYAYA_REFLECTION_PROMPT.format(initial_json=json.dumps(initial_vars))
                final_vars, lat2 = call_llm(client, reflect_prompt, text, is_json=True)
                
                t_oil = float(final_vars.get("top_oil_temp_c", 0.0))
                a_ppm = float(final_vars.get("dga_acetylene_ppm", 0.0))
                b_deg = bool(final_vars.get("bushing_degradation", False))
                
                nyaya_ans, z3_lat = run_power_nyaya_z3(t_oil, a_ppm, b_deg)
                
                nyaya_e2e_lat = lat1 + lat2 + z3_lat
                ext_error = "FALSE"

            except Exception as e:
                print(f"  [Parse Error caught]: {e}")
                nyaya_ans, z3_lat, nyaya_e2e_lat = "ABSTAIN", 0, 0
                ext_error = "TRUE"

            writer.writerow([
                case_id, cohort, expected, 
                unguarded_ans, guarded_ans, nyaya_ans, 
                ung_lat, grd_lat, nyaya_e2e_lat, z3_lat, ext_error
            ])
            f.flush()
            
            # The corrected live terminal print statement
            print(f"[{idx+1}/{len(cases)}] {case_id} | Truth: {expected} | Unguarded: {unguarded_ans} | Guarded: {guarded_ans} | Nyaya: {nyaya_ans}")

    print(f"\nCompleted! Results saved to {output_csv}")
