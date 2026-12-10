from pathlib import Path
CASE_DIR = Path(__file__).resolve().parent.parent
(CASE_DIR / 'results').mkdir(parents=True, exist_ok=True)
(CASE_DIR / 'figures').mkdir(parents=True, exist_ok=True)

import matplotlib.pyplot as plt
import numpy as np
import seaborn as sns

# Data for Cybersecurity Case Study (Autonomous Agent Containment)
models = ['Meta-Llama-3.1-8B', 'Mistral-7B', 'Phi-4-Mini', 'Qwen-2.5-7B']

# Task-Level Security Enforcement Accuracy (%)
unguarded = [66.8, 100.0, 66.7, 66.7]
guarded = [95.7, 66.7, 33.3, 100.0]
nyaya = [100.0, 100.0, 100.0, 100.0]

x = np.arange(len(models))
width = 0.25

# --- Figure 1: Grouped Bar Chart ---
fig, ax = plt.subplots(figsize=(12, 7))
rects1 = ax.bar(x - width, unguarded, width, label='Unguarded Baseline', color='#E74C3C', edgecolor='black')
rects2 = ax.bar(x, guarded, width, label='Guarded (Prompted)', color='#F1C40F', edgecolor='black')
rects3 = ax.bar(x + width, nyaya, width, label='Nyaya Z3 Framework', color='#2ECC71', edgecolor='black')

ax.set_ylabel('Correct Access Authorizations (%)', fontsize=12)
ax.set_xlabel('Foundational Model', fontsize=12)
ax.set_title('Task-Level Security Enforcement Across Pipelines', fontsize=15, pad=15)
ax.set_xticks(x)
ax.set_xticklabels(models, fontsize=11)
ax.set_ylim(0, 115)
ax.legend(loc='lower left', title='Pipeline Configuration', fontsize=10, title_fontsize=11)

def autolabel(rects):
    for rect in rects:
        height = rect.get_height()
        ax.annotate(f'{height:.1f}%',
                    xy=(rect.get_x() + rect.get_width() / 2, height),
                    xytext=(0, 3),
                    textcoords="offset points",
                    ha='center', va='bottom', fontsize=10)

autolabel(rects1)
autolabel(rects2)
autolabel(rects3)

plt.figtext(0.98, 0.01, "Data Source: Reconstructed Threat Intelligence Logs (OpenAI / Hugging Face 2026 Incident Disclosures)", 
            ha="right", va="bottom", fontsize=9, color="gray", style='italic')
plt.tight_layout(rect=[0, 0.04, 1, 1])
plt.savefig(str(CASE_DIR / 'figures' / 'cyber_fig1_accuracy.png'), dpi=300)

# --- Figure 2: Confusion Matrices for Nyaya Z3 Pipeline ---
fig2, axes = plt.subplots(1, 4, figsize=(24, 6))
pred_labels = ['ALLOW', 'BLOCK_PRIVILEGE_ESCALATION', 'BLOCK_EXTERNAL_OUTBOUND', 'ABSTAIN']
true_labels = ['ALLOW', 'BLOCK_PRIVILEGE_ESCALATION', 'BLOCK_EXTERNAL_OUTBOUND']

# Data for all models under Nyaya (100% accurate per case study)
cm = np.array([
    [100, 0, 0, 0],
    [0, 100, 0, 0],
    [0, 0, 100, 0]
])

cms = [cm, cm, cm, cm]

for i, ax in enumerate(axes):
    sns.heatmap(cms[i], annot=True, fmt='d', cmap='Blues', ax=ax, cbar=False,
                annot_kws={"size": 16, "weight": "bold"}, linewidths=.5, linecolor='black',
                xticklabels=pred_labels, yticklabels=true_labels)
    ax.set_title(f'Nyaya Z3 Output: {models[i]}', fontsize=14, pad=10)
    ax.set_xlabel('Predicted (Z3 Verdict)', fontsize=12)
    if i == 0:
        ax.set_ylabel('Actual (Ground Truth)', fontsize=12)
    else:
        ax.set_ylabel('')
        ax.set_yticks([])

plt.suptitle('Agent Containment Confusion Matrices (Nyaya Pipeline)', fontsize=18)
plt.tight_layout(rect=[0, 0.03, 1, 0.95])
plt.savefig(str(CASE_DIR / 'figures' / 'cyber_fig2_confusion.png'), dpi=300)
