from pathlib import Path
CASE_DIR = Path(__file__).resolve().parent.parent
(CASE_DIR / 'results').mkdir(parents=True, exist_ok=True)
(CASE_DIR / 'figures').mkdir(parents=True, exist_ok=True)

import matplotlib.pyplot as plt
import numpy as np

# Data for Power Distribution Case Study (Figure 4)
models = ['Qwen-2.5-7B', 'Mistral-7B', 'Llama-3.1-8B', 'Phi-4-Mini']

# Task-Level Accuracies (%)
unguarded = [51.3, 67.0, 63.0, 71.0]
guarded = [54.7, 54.3, 51.0, 82.3]
nyaya = [100.0, 100.0, 98.7, 60.3]

x = np.arange(len(models))
width = 0.25

# Create Figure
fig, ax = plt.subplots(figsize=(10, 6))

# Plot Grouped Bars
rects1 = ax.bar(x - width, unguarded, width, label='Standard Prompting (Unguarded)', color='#E74C3C', edgecolor='black')
rects2 = ax.bar(x, guarded, width, label='Standard Prompting (Guarded)', color='#F1C40F', edgecolor='black')
rects3 = ax.bar(x + width, nyaya, width, label='Nyaya Framework (Z3)', color='#2ECC71', edgecolor='black')

# Formatting and Labels
ax.set_ylabel('Task-Level Accuracy (%)', fontsize=12)
ax.set_xlabel('Foundational Model', fontsize=12)
ax.set_title('Figure 4: Power Distribution Task-level accuracy\nacross standard prompting pipelines vs. the Nyaya framework', fontsize=14, pad=15)
ax.set_xticks(x)
ax.set_xticklabels(models, fontsize=11)
ax.set_ylim(0, 115) # Extended slightly to fit text labels
ax.legend(loc='upper right', fontsize=10)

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
plt.figtext(0.98, 0.01, "Data Source: 300 IEEE C57.104 Distribution-Network Fault Scenarios", 
            ha="right", va="bottom", fontsize=9, color="gray", style='italic')

plt.tight_layout(rect=[0, 0.03, 1, 1])
plt.savefig(str(CASE_DIR / 'figures' / 'power_fig4_accuracy_revised.png'), dpi=300)
print("Figure 4 saved successfully.")
