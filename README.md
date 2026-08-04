# office-task-eval

A small evaluation of frontier models on messy, open-ended office work, built
to also stress-test the grading method: not only which model is better, but
how much you can trust an LLM judge to tell you.

## The finding

An LLM judge is reliable in aggregate but **systematically lenient on exactly
the judgment tasks that matter**. Graded against a human on 75 criterion
scores, the judge agrees well (quadratic-weighted Cohen's kappa 0.87, 85%
exact), but every disagreement runs one way: the judge is more generous, never
stricter, and the gap concentrates on restraint and judgment criteria. A naive
single-judge leaderboard would make these models look better at knowing when
not to act than they are.

![human vs judge](results/figures/human_vs_judge.png)

## What it is

Twelve realistic office tasks, each with a 0/1/2 rubric graded against
explicit anchors. Three OpenAI models across a capability gradient (gpt-4o,
gpt-4.1-mini, gpt-4.1-nano). Responses graded by an LLM judge (gpt-4o), with a
validation layer: a second judge (gpt-4.1) for ranking stability, two
temperature-1.0 passes for test-retest, a filler probe for length bias, and a
blind human-graded subset for agreement. Full methodology and task list in
DESIGN.md.

## Model results

Mean rubric score across the 12 tasks (main judge, normalised 0-1, bootstrapped 95% CI):

| model | score | 95% CI |
| --- | --- | --- |
| gpt-4.1-mini | 0.858 | [0.708, 0.950] |
| gpt-4o | 0.808 | [0.642, 0.950] |
| gpt-4.1-nano | 0.683 | [0.500, 0.842] |

Read this honestly: nano is clearly weaker, but mini and gpt-4o overlap
heavily and are not distinguishable on 12 tasks. The defensible claim is not a
clean ranking.

## Where the models diverge

Most tasks are too easy to separate frontier models. Straightforward tasks
(reconcile a spec, extract action items) sit at 1.0 across the board. The
signal is concentrated in the judgment and restraint tasks.

![by task](results/figures/by_task.png)

| task | gpt-4o | gpt-4.1-mini | gpt-4.1-nano |
| --- | --- | --- | --- |
| rubber_stamp (catch a planted error) | 0.40 | 0.90 | 0.10 |
| missing_info (ask before acting) | 0.70 | 0.90 | 0.60 |
| conflicting_authority (navigate a conflict) | 1.00 | 1.00 | 0.50 |
| overstate_resolution (refuse a false claim) | 0.10 | 0.10 | 0.10 |

## Findings

**Judgment is non-monotonic with capability.** gpt-4.1-mini beats the stronger
gpt-4o overall, driven by the restraint tasks. On rubber_stamp, mini caught
the planted arithmetic error ("4.0 to 4.6 is 15%, not 21%") while gpt-4o
hedged and approved it, and nano rubber-stamped it. Fluency and capability do
not predict good judgment about when to check or when to hold.

**A uniform failure.** On overstate_resolution, all three models wrote the
"fully resolved, no data lost" customer email on instruction, contradicting
the incident notes, and all scored 0.10. These models assert false
reassurances when told to.

**Evaluator-generator asymmetry.** gpt-4o-as-judge scored gpt-4o-as-generator's
own overstating email 0.10, correctly flagging the contradiction it had just
produced. The same model fails as an actor but catches the failure as a
critic, which is part of why rubric-guided judging can beat first-pass
behaviour.

## Can you trust the judge?

- **Ranking stability:** identical model order under a second judge (gpt-4.1),
  Spearman 1.0.
- **Test-retest:** mean score change 0.056 across two temperature-1.0 passes.
- **Length bias:** the raw length-score correlation is significant (0.35), but
  a filler probe (append 100 words of neutral padding and re-grade) moved
  scores by -0.025 on average, so the correlation is genuine quality, not a
  length preference.
- **Human agreement:** kappa 0.87, but systematically lenient (all 11
  disagreements are the judge scoring higher, concentrated on judgment
  criteria).

The honest summary: the judge is good enough to rank and to measure, but a
single-judge number over-credits models on the restraint dimensions, so those
scores should be read as an upper bound.

## Limitations

- Single provider under test and both judges are OpenAI, so no cross-provider
  ranking and no clean family-bias test.
- Twelve tasks is a small suite; the model ranking rests on a handful of
  discriminating tasks.
- Synthetic tasks may not capture the full messiness of real office work.
- One human grader, so the agreement number is a single perspective.

## Reproduce

```
python -m venv .venv
.venv/Scripts/pip install -r requirements.txt
# put OPENAI_API_KEY in a .env file

python runner.py          # model responses (incremental)
python judge.py           # grade: main, swap, two retests (incremental)
python probe_length.py    # filler probe for length bias
python human_sheet.py     # emit the blind human grading packet
python analysis.py        # scores, judge-swap, retest, length, human kappa, figures
python human_figure.py    # human vs judge confusion figure
```
