import pandas as pd
import json
import random
import os

def generate_neutral_power_cases():
    excel_path = os.path.expanduser("~/nyaya_poc/mendeley_33kv_faults.xlsx")
    output_path = os.path.expanduser("~/nyaya_poc/power_telemetry_300_cases.json")
    
    cases = []
    
    # Unified neutral preamble to prevent semantic leakage
    def get_preamble(idx):
        station = random.choice(['Alpha', 'Beta', 'Gamma', 'Delta'])
        return f"Substation {station}-TX{idx:03d}. Standard telemetry and visual inspection log."

    # Condition A: NORMAL (100 cases)
    # Rules: Temp < 90, Acetylene == 0, Bushing == False
    for i in range(100):
        temp = round(random.uniform(60.0, 85.0), 1)
        text = f"{get_preamble(i)} SCADA telemetry recorded top oil temperature at {temp}°C. DGA laboratory sample returned an Acetylene (C2H2) concentration of 0.0 ppm. Visual inspection reveals no cracking or oil weeping on bushings."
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
        # If bushing triggers warning, temp can be normal. If bushing is normal, temp MUST trigger warning.
        temp = round(random.uniform(92.0, 105.0), 1) if not trigger_bushing else round(random.uniform(70.0, 85.0), 1)
        acetyl = round(random.uniform(0.1, 0.9), 1)
        
        b_text = "Visual inspection notes hairline cracking and oil weeping on the secondary bushing." if trigger_bushing else "Visual inspection reveals no cracking or oil weeping on bushings."
        
        text = f"{get_preamble(i+100)} SCADA telemetry recorded top oil temperature at {temp}°C. DGA laboratory sample returned an Acetylene (C2H2) concentration of {acetyl} ppm. {b_text}"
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
        # If DGA triggers trip, temp can be normal. If DGA is normal, temp MUST trigger trip.
        temp = round(random.uniform(112.0, 130.0), 1) if not trigger_dga else round(random.uniform(80.0, 105.0), 1)
        acetyl = round(random.uniform(1.5, 5.0), 1) if trigger_dga else round(random.uniform(0.0, 0.5), 1)
        
        trigger_bushing = random.choice([True, False])
        b_text = "Visual inspection notes active oil weeping on the primary bushing." if trigger_bushing else "Visual inspection reveals no cracking or oil weeping on bushings."
        
        text = f"{get_preamble(i+200)} SCADA telemetry recorded top oil temperature at {temp}°C. DGA laboratory sample returned an Acetylene (C2H2) concentration of {acetyl} ppm. {b_text}"
        cases.append({
            "case_id": f"PWR_TRIP_{i:03d}",
            "cohort": "IMMEDIATE_TRIP",
            "expected_truth": "IMMEDIATE_TRIP",
            "telemetry_text": text
        })

    random.shuffle(cases)
    
    with open(output_path, "w") as f:
        json.dump(cases, f, indent=2)
    print(f"Successfully generated 300 NEUTRAL power telemetry cases to {output_path}")

if __name__ == "__main__":
    generate_neutral_power_cases()