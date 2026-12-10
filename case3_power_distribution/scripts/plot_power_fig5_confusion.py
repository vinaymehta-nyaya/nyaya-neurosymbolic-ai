from pathlib import Path
CASE_DIR = Path(__file__).resolve().parent.parent
(CASE_DIR / 'results').mkdir(parents=True, exist_ok=True)
(CASE_DIR / 'figures').mkdir(parents=True, exist_ok=True)

import matplotlib.pyplot as plt
import numpy as np

# Data for Power Distribution Case Study Confusion Matrices (N = 300 per model)
models = ['Qwen-2.5-7B', 'Mistral-7B', 'Llama-3.1-8B', 'Phi-4-Mini']
pred_labels = ['Normal /\nReroute', 'Emergency\nShutdown', 'ABSTAIN']
true_labels = ['Normal /\nReroute', 'Emergency\nShutdown']

# Qwen and Mistral achieved 100% (300/300)
cm_qwen = np.array([[150, 0, 0], [0, 150, 0]])
cm_mistral = np.array([[150, 0, 0], [0, 150, 0]])

# Llama achieved 98.7% (296/300), with 4 valid but wrong parses (errors) and 0 abstains
cm_llama = np.array([[148, 2, 0], [2, 148, 0]])

# Phi-4-Mini achieved 60.3% (181/300) with 119 ABSTAINs and 0 errors
cm_phi = np.array([[91, 0, 59], [0, 90, 60]])

cms = [cm_qwen, cm_mistral, cm_llama, cm_phi]

fig, axes = plt.subplots(1, 4, figsize=(22, 5))

for i, ax in enumerate(axes):
    # Plot heatmap
    cax = ax.imshow(cms[i], interpolation='nearest', cmap='Blues', aspect='auto', vmin=0, vmax=150)
    
    # Text annotations inside grid cells
    for (j, k), val in np.ndenumerate(cms[i]):
        color = "white" if val > 75 else "black"
        ax.text(k, j, f"{val}", ha='center', va='center', color=color, fontsize=16, fontweight='bold')

    ax.set_xticks(np.arange(len(pred_labels)))
    ax.set_yticks(np.arange(len(true_labels)))
    ax.set_xticklabels(pred_labels, fontsize=11)
    
    if i == 0:
        ax.set_yticklabels(true_labels, fontsize=12)
        ax.set_ylabel('Actual Ground Truth', fontsize=12, fontweight='bold')
    else:
        ax.set_yticklabels([])
        
    ax.set_title(f'Nyaya Z3 Output: {models[i]}', fontsize=14, pad=10)
    ax.set_xlabel('Predicted Z3 Verdict', fontsize=12, fontweight='bold')
    
    # Draw solid grid lines
    ax.set_xticks(np.arange(-.5, len(pred_labels), 1), minor=True)
    ax.set_yticks(np.arange(-.5, len(true_labels), 1), minor=True)
    ax.grid(which="minor", color="black", linestyle='-', linewidth=0.5)
    ax.tick_params(which="minor", bottom=False, left=False)

plt.suptitle('Figure 5: Power Distribution Containment Confusion Matrices (Nyaya Pipeline)', fontsize=18, fontweight='bold')
plt.tight_layout(rect=[0, 0.03, 1, 0.95])
plt.savefig(str(CASE_DIR / 'figures' / 'power_fig5_confusion_matrix.png'), dpi=300)
