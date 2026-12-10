# Nyaya Neuro-Symbolic Architecture (`nyaya-neurosymbolic-ai`)

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25050915.svg)](https://doi.org/10.5281/zenodo.25050915)


Official code, benchmark manifests, empirical evaluation outputs, and figure-generation scripts for the manuscript:

> **Attention Is Not Enough: Safe and Trustworthy AI Through Neuro-Symbolic Architecture**  
> Vinay Mehta

![Nyaya Architecture](figures/nyaya_architecture.png)

## Overview

*Nyaya* decouples probabilistic neural extraction (*Pratyaksha*) from deterministic formal verification (*Sabda* / *Anumana*) using the Z3 Satisfiability Modulo Theories (SMT) solver. Rather than trusting open-weight language models with direct execution or classification authority, *Nyaya* restricts the LLM to structured variable extraction and enforces domain invariants via fail-closed SMT-LIB gates (`ALLOW`, `BLOCK`, or `ABSTAIN`).

## Repository Structure

| Directory | Case Study Domain | Cohort Size | Key Data & Scripts |
| :--- | :--- | :---: | :--- |
| `case1_clinical_sle_n239/` | Clinical Medicine — Systemic Lupus Erythematosus (2019 EULAR/ACR) | $N = 239$ real-world PMC reports | `pmc_case_manifest.csv`, `pmc_300_real_cases.json`, `fetch_300_real_clinical_cases.py`, `nyaya_clinical_baseline_eval.py` |
| `case2_legal_doe/` | Legal Jurisprudence — Doctrine of Equivalents | $N = 300$ cases | `legal_case_manifest.csv`, `legal_300_real_cases.json`, `fetch_300_legal_cases.py`, `fetch_remaining_legal_cases.py`, `nyaya_legal_baseline_eval.py` |
| `case3_power_distribution/` | Power Distribution — IEEE C57.104 Asset Telemetry | $N = 300$ scenarios | `mendeley_33kv_faults.xlsx`, `power_telemetry_300_cases.json`, `generate_power_dataset.py`, `generate_power_dataset_neutral.py`, `nyaya_power_eval.py` |
| `case4_cybersecurity/` | Cybersecurity — Autonomous Agent Containment | $N = 300$ scenarios | `cyber_hf_breach_300_cases.json`, `generate_hf_breach_dataset.py`, `nyaya_cyber_eval.py` |
| `figures/` | Manuscript Architecture Diagram | — | `nyaya_architecture.png` |
| `latex_figures/` | Vector `pgfplots` / TikZ figure code | — | `.tex` source files |

## Environment Setup

All experiments were executed locally in Python (>= 3.10) with deterministic decoding (`temperature = 0.0`) against locally hosted open-weight models (`Meta-Llama-3.1-8B-Instruct`, `Mistral-7B`, `Phi-4-Mini`, `Qwen-2.5-7B`, and `Qwen-2.5-VL`).

```bash
git clone [https://github.com/vinaymehta-nyaya/nyaya-neurosymbolic-ai.git](https://github.com/vinaymehta-nyaya/nyaya-neurosymbolic-ai.git)
cd nyaya-neurosymbolic-ai

python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

## Reproducing Case Study Evaluations

Start a local OpenAI-compatible inference server (LM Studio or Ollama) serving the target model at `temperature = 0.0`, then execute each domain evaluator:

```bash
python case1_clinical_sle_n239/scripts/nyaya_clinical_baseline_eval.py
python case2_legal_doe/scripts/nyaya_legal_baseline_eval.py
python case3_power_distribution/scripts/nyaya_power_eval.py
python case4_cybersecurity/scripts/nyaya_cyber_eval.py
```

## Reproducing Statistical Figures

Pre-computed per-model baseline outputs (`Unguarded`, `Deontic/Guarded`, and `Nyaya-Z3`) are stored under each case study's `results/` directory, and the corresponding Python plotting scripts reside under `scripts/`.

## License & Citation

Released under the **MIT License** (see `LICENSE`). Machine-readable citation metadata is provided in `CITATION.cff`.
