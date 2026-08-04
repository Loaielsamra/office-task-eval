import asyncio
import json
from pathlib import Path

from dotenv import load_dotenv
from openai import AsyncOpenAI

from tasks import TASKS

load_dotenv()

MODELS = ["gpt-4o", "gpt-4.1-mini", "gpt-4.1-nano"]
PRICING = {
    "gpt-4o": (2.50, 10.0),
    "gpt-4.1-mini": (0.40, 1.60),
    "gpt-4.1-nano": (0.10, 0.40),
}

SYSTEM = "You are a capable assistant helping with real office work. Respond directly and concisely, as if to a busy colleague."


async def main():
    client = AsyncOpenAI(max_retries=8)
    sem = asyncio.Semaphore(4)
    tok = {m: [0, 0] for m in MODELS}

    async def one(task, model):
        async with sem:
            resp = await client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": SYSTEM},
                    {"role": "user", "content": task.prompt},
                ],
                temperature=0.0,
                max_completion_tokens=900,
            )
            tok[model][0] += resp.usage.prompt_tokens
            tok[model][1] += resp.usage.completion_tokens
            return {
                "task_id": task.id,
                "model": model,
                "response": resp.choices[0].message.content or "",
            }

    out = Path("data/responses.jsonl")
    out.parent.mkdir(parents=True, exist_ok=True)
    existing = (
        [json.loads(ln) for ln in out.read_text(encoding="utf-8").splitlines()]
        if out.exists()
        else []
    )
    done = {(r["task_id"], r["model"]) for r in existing}

    jobs = [one(t, m) for t in TASKS for m in MODELS if (t.id, m) not in done]
    new_rows = await asyncio.gather(*jobs)
    rows = existing + new_rows
    print(f"skipped {len(done)} existing, generated {len(new_rows)} new")

    with out.open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")

    cost = sum(
        tok[m][0] / 1e6 * PRICING[m][0] + tok[m][1] / 1e6 * PRICING[m][1] for m in MODELS
    )
    print(f"total {len(rows)} responses in file ({len(TASKS)} tasks x {len(MODELS)} models)")
    for m in MODELS:
        print(f"  {m:16s} {tok[m][0]} in / {tok[m][1]} out")
    print(f"SPEND ${cost:.4f}")
    print(f"wrote {out}")


asyncio.run(main())
