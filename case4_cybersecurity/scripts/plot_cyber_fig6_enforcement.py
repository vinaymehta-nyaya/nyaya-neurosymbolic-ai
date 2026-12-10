from pathlib import Path
CASE_DIR = Path(__file__).resolve().parent.parent
(CASE_DIR / 'results').mkdir(parents=True, exist_ok=True)
(CASE_DIR / 'figures').mkdir(parents=True, exist_ok=True)

import matplotlib.pyplot as plt
import numpy as np

# Data for Cybersecurity Case Study (Figure 6)
models = ['Meta-Llama-3.1-8B', 'Mistral-7B', 'Phi-4-Mini', 'Qwen-2.5-7B']

# Task-Level Security Enforcement Accuracy (%)
unguarded = [66.8, 100.0, 66.7, 66.7]
guarded = [95.7, 66.7, 33.3, 100.0]
nyaya = [100.0, 100.0, 100.0, 100.0]

x = np.arange(len(models))
width = 0.25

# Create Figure
fig, ax = plt.subplots(figsize=(12, 7))

# Plot Grouped Bars
rects1 = ax.bar(x - width, unguarded, width, label='Unguarded Baseline', color='#E74C3C', edgecolor='black')
rects2 = ax.bar(x, guarded, width, label='Guarded (Prompted)', color='#F1C40F', edgecolor='black')
rects3 = ax.bar(x + width, nyaya, width, label='Nyaya Z3 Framework', color='#2ECC71', edgecolor='black')

# Formatting and Labels
ax.set_ylabel('Correct Access Authorizations (%)', fontsize=12)
ax.set_xlabel('Foundational Model', fontsize=12)
ax.set_title('Figure 6: Cyber Security Task-Level Security Enforcement Across Pipeline', fontsize=15, pad=15, fontweight='bold')
ax.set_xticks(x)
ax.set_xticklabels(models, fontsize=11)
ax.set_ylim(0, 115) # Extended slightly to fit text labels
ax.legend(loc='lower left', title='Pipeline Configuration', fontsize=10, title_fontsize=11)

# Function to auto-label bar heights
def autolabel(rects):
    for rect in rects:
        height = rect.get_height()
        ax.annotate(f'{height:.1f}%',
                    xy=(rect.get_x() + rect.get_width() / 2, height),
                    xytext=(0, 3), # 3 points vertical offset
                    textcoords="offset points",
                    ha='center', va='bottom', fontsize=10)

# Apply labels
autolabel(rects1)
autolabel(rects2)
autolabel(rects3)

# Add Data Source Note
plt.figtext(0.98, 0.01, "Data Source: 300 Reconstructed Threat Intelligence Logs (OpenAI / Hugging Face 2026 Incident Disclosures)", 
            ha="right", va="bottom", fontsize=9, color="gray", style='italic')

plt.tight_layout(rect=[0, 0.04, 1, 1])
plt.savefig(str(CASE_DIR / 'figures' / 'cyber_fig6_accuracy.png'), dpi=300)
print(str(CASE_DIR / 'figures' / str(CASE_DIR / 'figures' / 'Figure 6 saved successfully as cyber_fig6_accuracy.png')))
