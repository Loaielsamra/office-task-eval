import json
import random
from pathlib import Path

from tasks import TASKS

TASK_BY_ID = {t.id: t for t in TASKS}
N_SUBSET = 15
SEED = 7


def main():
    responses = [
        json.loads(ln)
        for ln in Path("data/responses.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    rng = random.Random(SEED)
    rng.shuffle(responses)
    subset = responses[:N_SUBSET]

    key = {}
    packet = ["# Blind grading packet", ""]
    packet.append(
        "For each response, score every listed criterion 0, 1, or 2 using the "
        "anchors. Fill the score column in human_grades.csv. You do not know "
        "which model wrote each response, which is intentional."
    )
    packet.append("")
    csv = ["row_id,criterion,score"]

    for i, r in enumerate(subset):
        rid = f"R{i:02d}"
        key[rid] = [r["task_id"], r["model"]]
        task = TASK_BY_ID[r["task_id"]]
        packet.append(f"\n---\n\n## {rid}")
        packet.append(f"\n**Task given to the worker:**\n\n{task.prompt}")
        packet.append(f"\n**Response to grade:**\n\n{r['response']}")
        packet.append("\n**Score each criterion (0/1/2):**\n")
        for c in task.rubric:
            packet.append(f"- `{c.name}`: 0 = {c.a0}; 1 = {c.a1}; 2 = {c.a2}")
            csv.append(f"{rid},{c.name},")

    Path("data").mkdir(exist_ok=True)
    Path("data/human_key.json").write_text(json.dumps(key, indent=2))
    Path("data/human_packet.md").write_text("\n".join(packet), encoding="utf-8")
    Path("data/human_grades.csv").write_text("\n".join(csv) + "\n", encoding="utf-8")

    print(f"subset: {len(subset)} responses, {len(csv) - 1} criterion scores to fill")
    print("read data/human_packet.md, fill the score column in data/human_grades.csv")


main()
