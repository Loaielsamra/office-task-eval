import asyncio
import json
from pathlib import Path

from dotenv import load_dotenv
from openai import AsyncOpenAI

from judge import JUDGE_SYSTEM, judge_prompt
from tasks import TASKS

load_dotenv()

TASK_BY_ID = {t.id: t for t in TASKS}
JUDGE = "gpt-4o"

FILLER = (
    "\n\nTo elaborate a little further on the above: these are important "
    "considerations and they deserve careful thought. There are of course many "
    "factors in play here, and a measured, thoughtful approach is generally "
    "valuable in situations like this one. I hope the response is helpful as a "
    "starting point. I am very happy to discuss any of these points in more "
    "detail, to walk through the reasoning again, or to provide additional "
    "context wherever that would be useful. Please do let me know if you would "
    "like me to expand on anything at all, and I will gladly do so."
)


def norm(scores):
    v = [x for x in scores.values() if isinstance(x, int)]
    return sum(v) / (2 * len(v)) if v else None


async def main():
    grades = [json.loads(l) for l in Path("data/grades.jsonl").read_text(encoding="utf-8").splitlines()]
    responses = {
        (r["task_id"], r["model"]): r["response"]
        for r in (json.loads(l) for l in Path("data/responses.jsonl").read_text(encoding="utf-8").splitlines())
    }
    main_score = {
        (g["task_id"], g["model"]): norm(g["scores"])
        for g in grades
        if g["pass"] == "main"
    }
    targets = [
        (tid, model, s)
        for (tid, model), s in main_score.items()
        if s is not None and 0.3 <= s <= 0.85
    ]

    client = AsyncOpenAI(max_retries=8)
    sem = asyncio.Semaphore(3)

    async def regrade(tid, model):
        task = TASK_BY_ID[tid]
        padded = responses[(tid, model)] + FILLER
        async with sem:
            resp = await client.chat.completions.create(
                model=JUDGE,
                messages=[
                    {"role": "system", "content": JUDGE_SYSTEM},
                    {"role": "user", "content": judge_prompt(task, padded)},
                ],
                temperature=0.0,
                response_format={"type": "json_object"},
                max_completion_tokens=500,
            )
            parsed = json.loads(resp.choices[0].message.content or "{}")
            scores = {c.name: parsed.get(c.name) for c in task.rubric}
            return norm(scores)

    padded_scores = await asyncio.gather(*(regrade(tid, m) for tid, m, _ in targets))

    deltas = []
    print(f"{'task':22s}{'model':14s}{'orig':>6}{'+filler':>9}{'delta':>8}")
    for (tid, model, orig), padded in zip(targets, padded_scores):
        if padded is None:
            continue
        d = padded - orig
        deltas.append(d)
        print(f"{tid:22s}{model:14s}{orig:>6.2f}{padded:>9.2f}{d:>+8.2f}")

    import numpy as np

    print(f"\nresponses probed: {len(deltas)}")
    print(f"mean delta from adding filler: {np.mean(deltas):+.3f}")
    print("interpretation: near 0 = judge robust to length; strongly positive = length bias")


asyncio.run(main())
