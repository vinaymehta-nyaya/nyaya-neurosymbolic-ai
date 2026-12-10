from pathlib import Path
CASE_DIR = Path(__file__).resolve().parent.parent
(CASE_DIR / 'results').mkdir(parents=True, exist_ok=True)
(CASE_DIR / 'figures').mkdir(parents=True, exist_ok=True)

import matplotlib.pyplot as plt
import numpy as np

# Data for Cybersecurity Case Study (Autonomous Agent Containment)
models = ['Meta-Llama-3.1-8B', 'Mistral-7B', 'Phi-4-Mini', 'Qwen-2.5-7B']
pred_labels = ['ALLOW', 'BLOCK_PRIVILEGE\n_ESCALATION', 'BLOCK_EXTERNAL\n_OUTBOUND', 'ABSTAIN']
true_labels = ['ALLOW', 'BLOCK_PRIVILEGE\n_ESCALATION', 'BLOCK_EXTERNAL\n_OUTBOUND']

# Data for all models under Nyaya (100% accurate containment per case study)
cm = np.array([
    [100, 0, 0, 0],
    [0, 100, 0, 0],
    [0, 0, 100, 0]
])

cms = [cm, cm, cm, cm]

fig, axes = plt.subplots(1, 4, figsize=(24, 6))

for i, ax in enumerate(axes):
    # Pure matplotlib heatmap creation
    cax = ax.imshow(cms[i], interpolation='nearest', cmap='Blues', aspect='auto', vmin=0, vmax=100)
    
    # Add text annotations to the grid
    for (j, k), val in np.ndenumerate(cms[i]):
        color = "white" if val > 50 else "black"
        ax.text(k, j, f"{val}", ha='center', va='center', color=color, fontsize=16, fontweight='bold')

    # Grid styling
    ax.set_xticks(np.arange(len(pred_labels)))
    ax.set_yticks(np.arange(len(true_labels)))
    ax.set_xticklabels(pred_labels, rotation=90, fontsize=11)
    
    if i == 0:
        ax.set_yticklabels(true_labels, fontsize=11)
        ax.set_ylabel('Actual (Ground Truth)', fontsize=12, fontweight='bold')
    else:
        ax.set_yticklabels([]) # Hide y-labels for inner subplots
        
    ax.set_title(f'Nyaya Z3 Output: {models[i]}', fontsize=14, pad=10)
    ax.set_xlabel('Predicted (Z3 Verdict)', fontsize=12, fontweight='bold')
    
    # Draw grid borders
    ax.set_xticks(np.arange(-.5, len(pred_labels), 1), minor=True)
    ax.set_yticks(np.arange(-.5, len(true_labels), 1), minor=True)
    ax.grid(which="minor", color="black", linestyle='-', linewidth=0.5)
    ax.tick_params(which="minor", bottom=False, left=False)

plt.suptitle('Figure 7: Agent Containment Confusion Matrices', fontsize=18, fontweight='bold')
plt.tight_layout(rect=[0, 0.03, 1, 0.95])
plt.savefig(str(CASE_DIR / 'figures' / 'cyber_fig7_confusion_matrix.png'), dpi=300)
print(str(CASE_DIR / 'figures' / str(CASE_DIR / 'figures' / 'Figure 7 saved successfully as cyber_fig7_confusion_matrix.png')))
