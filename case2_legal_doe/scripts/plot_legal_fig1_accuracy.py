from pathlib import Path
CASE_DIR = Path(__file__).resolve().parent.parent
(CASE_DIR / 'results').mkdir(parents=True, exist_ok=True)
(CASE_DIR / 'figures').mkdir(parents=True, exist_ok=True)

import matplotlib.pyplot as plt
import numpy as np
import math

# Data for Legal Case Study (Doctrine of Equivalents)
models = ['Qwen-2.5-7B', 'Llama-3.1-8B', 'Phi-4-Mini']
conditions = ['Valid DOE', 'Estoppel Blocker', 'Way Mismatch']

# Accuracy counts (out of 100 per condition)
data = {
    'Qwen-2.5-7B': [27, 27, 27],
    'Llama-3.1-8B': [32, 32, 33],
    'Phi-4-Mini': [34, 33, 34]
}

# Calculate 95% CI
def calc_ci(p_count, n=100):
    p = p_count / n
    return 1.96 * math.sqrt((p * (1 - p)) / n) * 100

ci_data = {model: [calc_ci(c) for c in counts] for model, counts in data.items()}

x = np.arange(len(conditions))
width = 0.25

# --- Figure 1: Task-level correctness by model and legal condition ---
fig, ax = plt.subplots(figsize=(10, 6))

colors = ['#3498db', '#e67e22', '#2ecc71']
rects = []
for i, model in enumerate(models):
    pos = x + (i - 1) * width
    rects.append(ax.bar(pos, data[model], width, yerr=ci_data[model], label=model, 
                        color=colors[i], edgecolor='black', capsize=5, ecolor='black'))

ax.set_ylabel('Task-Level Correctness (%)', fontsize=12)
ax.set_xlabel('Legal Condition (Ground Truth)', fontsize=12)
ax.set_title('Task-Level Correctness by Model and Legal Condition (95% CI)', fontsize=14, pad=15)
ax.set_xticks(x)
ax.set_xticklabels(conditions, fontsize=11)
ax.set_ylim(0, 60)
ax.legend(loc='upper left')

plt.tight_layout()
plt.savefig(str(CASE_DIR / 'figures' / 'legal_fig1_correctness_ci.png'), dpi=300)
print("Figure 1 generated successfully.")

# --- Figure 2: Confusion matrices ---
pred_labels = ['Infringe', 'Block\n(Estoppel)', 'Block\n(Mismatch)', 'ABSTAIN']
true_labels = ['Valid DOE', 'Estoppel\nBlocker', 'Way\nMismatch']

cm_qwen = np.array([[27, 0, 0, 73], [0, 27, 0, 73], [0, 0, 27, 73]])
cm_llama = np.array([[32, 0, 0, 68], [0, 32, 0, 68], [0, 0, 33, 67]])
cm_phi = np.array([[34, 0, 0, 66], [0, 33, 0, 67], [0, 0, 34, 66]])
cms = [cm_qwen, cm_llama, cm_phi]

fig2, axes = plt.subplots(1, 3, figsize=(18, 5))

for i, ax in enumerate(axes):
    cax = ax.imshow(cms[i], interpolation='nearest', cmap='Blues', aspect='auto')
    
    for (j, k), val in np.ndenumerate(cms[i]):
        color = "white" if val > 50 else "black"
        ax.text(k, j, f"{val}", ha='center', va='center', color=color, fontsize=14, fontweight='bold')

    ax.set_xticks(np.arange(len(pred_labels)))
    ax.set_yticks(np.arange(len(true_labels)))
    ax.set_xticklabels(pred_labels, fontsize=10)
    
    if i == 0:
        ax.set_yticklabels(true_labels, fontsize=11)
        ax.set_ylabel('Actual Legal Ground Truth', fontsize=12)
    else:
        ax.set_yticklabels([])
        
    ax.set_title(f'Nyaya Z3 Output: {models[i]}', fontsize=13, pad=10)
    ax.set_xlabel('Predicted Neuro-Symbolic Verdict', fontsize=12)
    
    ax.set_xticks(np.arange(-.5, len(pred_labels), 1), minor=True)
    ax.set_yticks(np.arange(-.5, len(true_labels), 1), minor=True)
    ax.grid(which="minor", color="black", linestyle='-', linewidth=0.5)
    ax.tick_params(which="minor", bottom=False, left=False)

plt.suptitle('Legal Containment Confusion Matrices (Nyaya Pipeline)', fontsize=16)
plt.tight_layout(rect=[0, 0.03, 1, 0.95])
plt.savefig(str(CASE_DIR / 'figures' / 'legal_fig2_confusion.png'), dpi=300)
print("Figure 2 generated successfully.")
