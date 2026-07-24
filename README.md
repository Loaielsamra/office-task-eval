# office-task-eval

A small evaluation of frontier models on messy, open-ended office work, built
to also stress-test the grading method itself: not only which model is better,
but how much you can trust an LLM judge to tell you.

Eight realistic office tasks (decision memos, reconciling conflicting inputs,
knowing when to ask instead of act), each with a 0/1/2 rubric. Three models
under test across a capability gradient. Responses are graded by an LLM judge,
with a validation layer measuring judge-swap ranking stability, test-retest
consistency, length bias, and agreement with a human grader.

See DESIGN.md for the full methodology, task list, and rubrics.

## Layout

- `tasks.py` the eight tasks and their rubrics
- `runner.py` generate model responses
- `judge.py` grade responses against the rubrics (main, swap, and retest passes)
- `analysis.py` scores, judge-swap stability, retest variance, length bias, figures
- `human_sheet.py` build a blind grading packet for the human-agreement check

## Setup

```
python -m venv .venv
.venv/Scripts/pip install -r requirements.txt
```

Put `OPENAI_API_KEY` in a `.env` file.

## Run

```
python runner.py
python judge.py
python analysis.py
```

Status: harness complete, results pending.
