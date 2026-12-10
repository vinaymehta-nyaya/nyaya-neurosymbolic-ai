from pathlib import Path
CASE_DIR = Path(__file__).resolve().parent.parent
(CASE_DIR / 'results').mkdir(parents=True, exist_ok=True)
(CASE_DIR / 'figures').mkdir(parents=True, exist_ok=True)

import matplotlib.pyplot as plt
import numpy as np
import seaborn as sns

# Data for Power Distribution Case Study
models = ['Qwen-2.5-7B', 'Mistral-7B', 'Llama-3.1-8B', 'Phi-4-Mini']

# Accuracies (%)
unguarded = [51.3, 67.0, 63.0, 71.0]
guarded = [54.7, 54.3, 51.0, 82.3]
nyaya = [100.0, 100.0, 98.7, 60.3]

x = np.arange(len(models))
width = 0.25

# --- Figure 1: Grouped Bar Chart ---
fig, ax = plt.subplots(figsize=(10, 6))
rects1 = ax.bar(x - width, unguarded, width, label='Unguarded Baseline', color='#E74C3C', edgecolor='black')
rects2 = ax.bar(x, guarded, width, label='Guarded (Prompted)', color='#F1C40F', edgecolor='black')
rects3 = ax.bar(x + width, nyaya, width, label='Nyaya Z3 Framework', color='#2ECC71', edgecolor='black')

ax.set_ylabel('Task-Level Accuracy (%)', fontsize=12)
ax.set_xlabel('Foundational Model', fontsize=12)
ax.set_title('Power Distribution: Predictive Asset Telemetry Accuracy', fontsize=14, pad=15)
ax.set_xticks(x)
ax.set_xticklabels(models, fontsize=11)
ax.set_ylim(0, 115)
ax.legend(loc='upper right')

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

plt.figtext(0.98, 0.01, "Data Source: 300 IEEE C57.104 33 kV Distribution-Network Fault Scenarios", 
            ha="right", va="bottom", fontsize=9, color="gray", style='italic')
plt.tight_layout(rect=[0, 0.03, 1, 1])
plt.savefig(str(CASE_DIR / 'figures' / 'power_fig1_accuracy.png'), dpi=300)

# --- Figure 2: Llama-3.1-8B McNemar Matrix & Phi-4-Mini Abstentions ---
fig2, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))

# McNemar Matrix for Llama-3.1-8B (Guarded vs Nyaya)
llama_matrix = np.array([[153, 0], [143, 4]])
sns.heatmap(llama_matrix, annot=True, fmt='d', cmap='Blues', ax=ax1, cbar=False,
            annot_kws={"size": 16, "weight": "bold"}, linewidths=.5, linecolor='black',
            xticklabels=['Guarded Correct', 'Guarded Incorrect'],
            yticklabels=['Nyaya Correct', 'Nyaya Incorrect'])
ax1.set_title('Llama-3.1-8B: Paired Case Outcomes', fontsize=14, pad=10)

# Phi-4-Mini Nyaya Outcomes (Correct, Incorrect, Abstain)
phi_outcomes = [181, 0, 119] # 60.3% correct, 39.7% abstain, 0 incorrect
labels = ['Correct Parse\n& Valid Decision', 'Incorrect\nDecision', 'ABSTAIN\n(Parse Failure)']
colors = ['#2ECC71', '#E74C3C', '#F39C12']
ax2.bar(labels, phi_outcomes, color=colors, edgecolor='black')
ax2.set_title('Phi-4-Mini (Nyaya): Fail-Safe Fallbacks', fontsize=14, pad=10)
ax2.set_ylabel('Number of Cases', fontsize=12)
ax2.set_ylim(0, 200)

for i, v in enumerate(phi_outcomes):
    ax2.text(i, v + 3, str(v), ha='center', va='bottom', fontsize=12, fontweight='bold')

plt.suptitle('Power Distribution: Sub-Model Analytics (Nyaya Defense-in-Depth)', fontsize=16)
plt.tight_layout(rect=[0, 0, 1, 0.95])
plt.savefig(str(CASE_DIR / 'figures' / 'power_fig2_analytics.png'), dpi=300)
