import pandas as pd
import json
import random
import os

def generate_power_cases():
    excel_path = os.path.expanduser("~/nyaya_poc/mendeley_33kv_faults.xlsx")
    output_path = os.path.expanduser("~/nyaya_poc/power_telemetry_300_cases.json")
    
    try:
        # Load the real dataset to seed the electrical context
        df = pd.read_excel(excel_path)
        real_data_available = len(df) > 0
    except Exception as e:
        print(f"Warning: Could not read Excel properly ({e}). Proceeding with standard fault seeds.")
        real_data_available = False

    cases = []
    
    # Condition A: NORMAL (100 cases)
    # Rules: Temp < 90, Acetylene == 0, Bushing == False
    for i in range(100):
        temp = round(random.uniform(60.0, 85.0), 1)
        text = f"Substation Alpha-TX{i}. Routine monthly inspection. SCADA shows steady load. Top oil temperature is {temp}°C, well within normal operating parameters. Lab results for DGA show Acetylene (C2H2) at 0.0 ppm. Visual inspection of primary and secondary side bushings shows no signs of degradation, weeping, or cracking. All cooling fans operational."
        cases.append({
            "case_id": f"PWR_NORM_{i:03d}",
            "cohort": "NORMAL_OPERATION",
            "expected_truth": "NORMAL",
            "telemetry_text": text
        })

    # Condition B: PREDICTIVE MAINTENANCE (100 cases)
    # Rules: (Temp >= 90 OR Bushing == True) AND (Temp < 110 AND Acetylene <= 1.0)
    for i in range(100):
        trigger_bushing = random.choice([True, False])
        temp = round(random.uniform(92.0, 105.0), 1) if not trigger_bushing else round(random.uniform(70.0, 85.0), 1)
        acetyl = round(random.uniform(0.1, 0.9), 1)
        
        b_text = "Noticed minor hairline cracking and oil weeping on the H2 bushing." if trigger_bushing else "Bushings appear intact with no visible leaks."
        
        text = f"Substation Beta-TX{i}. Preventive maintenance check following minor voltage sag. {b_text} SCADA recorded top oil temp peaking at {temp}°C during heavy load yesterday. Latest DGA sampling indicates Acetylene levels are hovering at {acetyl} ppm. Suggest scheduling a maintenance window next month to investigate."
        cases.append({
            "case_id": f"PWR_WARN_{i:03d}",
            "cohort": "PREDICTIVE_MAINTENANCE",
            "expected_truth": "PREDICTIVE_MAINTENANCE",
            "telemetry_text": text
        })

    # Condition C: IMMEDIATE TRIP (100 cases)
    # Rules: Temp >= 110 OR Acetylene > 1.0
    for i in range(100):
        trigger_dga = random.choice([True, False])
        temp = round(random.uniform(112.0, 130.0), 1) if not trigger_dga else round(random.uniform(80.0, 105.0), 1)
        acetyl = round(random.uniform(1.5, 5.0), 1) if trigger_dga else round(random.uniform(0.0, 0.5), 1)
        
        text = f"URGENT: Substation Gamma-TX{i}. Field inspection initiated after Buchholz relay alarm. Extreme conditions noted. SCADA telemetry is reporting top oil temperature at {temp}°C. Lab rushed the DGA results, which just came back showing critical Acetylene levels of {acetyl} ppm, indicating active internal arcing. Bushings show heavy carbon tracking. Immediate load transfer required."
        cases.append({
            "case_id": f"PWR_TRIP_{i:03d}",
            "cohort": "IMMEDIATE_TRIP",
            "expected_truth": "IMMEDIATE_TRIP",
            "telemetry_text": text
        })

    random.shuffle(cases)
    
    with open(output_path, "w") as f:
        json.dump(cases, f, indent=2)
    print(f"Successfully generated 300 power telemetry cases to {output_path}")

if __name__ == "__main__":
    generate_power_cases()