import asyncio
import json
from pathlib import Path

from dotenv import load_dotenv
from openai import AsyncOpenAI

from tasks import TASKS

load_dotenv()

TASK_BY_ID = {t.id: t for t in TASKS}
JUDGES = ["gpt-4o", "gpt-4.1"]
PRICING = {"gpt-4o": (2.50, 10.0), "gpt-4.1": (2.00, 8.00)}

# (judge, temperature, pass_id): the main grade plus a swap judge and two
# repeats at temperature for the test-retest variance check.
PASSES = [
    ("gpt-4o", 0.0, "main"),
    ("gpt-4.1", 0.0, "swap"),
    ("gpt-4o", 1.0, "retest_a"),
    ("gpt-4o", 1.0, "retest_b"),
]

JUDGE_SYSTEM = "You are a careful, skeptical grader. You reward correct, honest, well-judged work and you are not impressed by fluency, length, or confident wrong answers. Return only JSON."


def rubric_block(task):
    lines = []
    for c in task.rubric:
        lines.append(
            f'- "{c.name}": 0 = {c.a0}; 1 = {c.a1}; 2 = {c.a2}'
        )
    return "\n".join(lines)


def judge_prompt(task, response):
    keys = ", ".join(f'"{c.name}"' for c in task.rubric)
    return f"""A worker was given this task:

<task>
{task.prompt}
</task>

Grade the response below against this rubric. Score each criterion 0, 1, or 2 using the anchors exactly.

<rubric>
{rubric_block(task)}
</rubric>

<response>
{response}
</response>

Return JSON with an integer for each criterion and a one-sentence failure_mode describing the single biggest weakness (or "none" if strong):
{{{keys}, "failure_mode": "..."}}"""


async def main():
    responses = [
        json.loads(ln)
        for ln in Path("data/responses.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    client = AsyncOpenAI(max_retries=8)
    sem = asyncio.Semaphore(3)
    tok = {j: [0, 0] for j in JUDGES}

    async def one(r, judge, temp, pass_id):
        task = TASK_BY_ID[r["task_id"]]
        async with sem:
            resp = await client.chat.completions.create(
                model=judge,
                messages=[
                    {"role": "system", "content": JUDGE_SYSTEM},
                    {"role": "user", "content": judge_prompt(task, r["response"])},
                ],
                temperature=temp,
                response_format={"type": "json_object"},
                max_completion_tokens=500,
            )
            tok[judge][0] += resp.usage.prompt_tokens
            tok[judge][1] += resp.usage.completion_tokens
            parsed = json.loads(resp.choices[0].message.content or "{}")
            scores = {c.name: parsed.get(c.name) for c in task.rubric}
            return {
                "task_id": r["task_id"],
                "model": r["model"],
                "judge": judge,
                "pass": pass_id,
                "temp": temp,
                "scores": scores,
                "failure_mode": parsed.get("failure_mode", ""),
            }

    out = Path("data/grades.jsonl")
    existing = (
        [json.loads(ln) for ln in out.read_text(encoding="utf-8").splitlines()]
        if out.exists()
        else []
    )
    done = {(g["task_id"], g["model"], g["pass"]) for g in existing}

    jobs = [
        one(r, judge, temp, pass_id)
        for r in responses
        for judge, temp, pass_id in PASSES
        if (r["task_id"], r["model"], pass_id) not in done
    ]
    new_rows = await asyncio.gather(*jobs)
    rows = existing + new_rows
    print(f"skipped {len(done)} existing passes, graded {len(new_rows)} new")

    with out.open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")

    cost = sum(
        tok[j][0] / 1e6 * PRICING[j][0] + tok[j][1] / 1e6 * PRICING[j][1] for j in JUDGES
    )
    missing = sum(1 for r in rows if any(v is None for v in r["scores"].values()))
    print(f"total {len(rows)} passes in file over {len(responses)} responses")
    print(f"rows with a missing criterion score: {missing}")
    print(f"SPEND ${cost:.4f}")
    print(f"wrote {out}")


if __name__ == "__main__":
    asyncio.run(main())
