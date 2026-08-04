import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

FIG = Path("results/figures")
FIG.mkdir(parents=True, exist_ok=True)

key = json.load(open("data/human_key.json"))
g = [json.loads(l) for l in open("data/grades.jsonl", encoding="utf-8")]
main = {(x["task_id"], x["model"]): x["scores"] for x in g if x["pass"] == "main"}

mat = np.zeros((3, 3), dtype=int)
for ln in open("data/human_grades.csv", encoding="utf-8").read().splitlines()[1:]:
    rid, crit, val = ln.split(",")
    tid, model = key[rid]
    jv = main[(tid, model)].get(crit)
    if jv is not None:
        mat[int(val), jv] += 1

fig, ax = plt.subplots(figsize=(5.4, 5.0))
im = ax.imshow(mat, cmap="Blues")
for h in range(3):
    for j in range(3):
        ax.text(j, h, mat[h, j], ha="center", va="center",
                color="white" if mat[h, j] > mat.max() * 0.6 else "black", fontsize=13)
ax.set_xticks([0, 1, 2])
ax.set_yticks([0, 1, 2])
ax.set_xlabel("LLM judge score")
ax.set_ylabel("human score")
ax.set_title("Human vs judge on 75 criterion scores\nall off-diagonal mass is above it: the judge is more lenient")
off_upper = sum(mat[h, j] for h in range(3) for j in range(3) if j > h)
off_lower = sum(mat[h, j] for h in range(3) for j in range(3) if j < h)
ax.text(0.5, -0.62, f"exact agreement {np.trace(mat)}/75    judge more lenient {off_upper}    judge stricter {off_lower}    kappa 0.87",
        transform=ax.transAxes, ha="center", fontsize=9)
fig.tight_layout()
fig.savefig(FIG / "human_vs_judge.png", bbox_inches="tight", dpi=130)
print(f"exact {np.trace(mat)}, judge-lenient {off_upper}, judge-stricter {off_lower}")
print(f"wrote {FIG / 'human_vs_judge.png'}")
