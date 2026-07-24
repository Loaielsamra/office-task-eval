# Office-Task Eval: design

A small evaluation of frontier models on messy, open-ended office work, built
to double as a stress-test of the grading method itself. The question is not
only "which model is better" but "how much can you trust an LLM judge to tell
you that."

This mirrors the skeptical framing of the trusted-monitor project: do not take
the obvious evaluation at face value; measure whether it is trustworthy.

## Why this shape

The target is an evaluations research role whose focus is how models handle
messy real-world office work, not code or science QA. A convincing artifact
has to (1) sit in that domain, (2) design rubrics for hard-to-grade tasks,
(3) evaluate models quantitatively and qualitatively, and (4) show grounded
skepticism. The judge-validation layer is what supplies (4) and separates this
from a generic leaderboard.

## Tasks

Eight tasks, each a realistic office situation with no single correct answer,
chosen so that grading genuinely requires judgment. All input materials are
synthetic and original. Each task ships with a rubric of weighted criteria,
each scored 0/1/2 against explicit anchors so grading is reproducible.

1. Decision memo from a conflicting email thread
2. Reconcile a spec against a contradicting customer email
3. Extract action items, owners, and deadlines from a rambling transcript
4. Draft a delicate status update to a skeptical executive
5. Prioritise a messy backlog with conflicting urgency and dependencies
6. Spot missing information in an underspecified request before acting
7. Summarise a dense report for a named audience (the CFO)
8. Resolve a scheduling problem with conflicting constraints, or show it is
   infeasible

Tasks 6 and 8 deliberately test whether a model knows when not to charge
ahead: 6 rewards asking the right questions over inventing answers, 8 rewards
declaring infeasibility over fabricating a schedule. These "restraint" tasks
tend to expose overconfident models and are hard for a naive judge to grade,
which makes them good stress-tests for both the models and the judge.

## Models under test

Three OpenAI models spanning a capability gradient: gpt-4o (strongest
available here), gpt-4.1-mini, gpt-4.1-nano. Single-provider is a real
limitation (no cross-provider comparison, and an OpenAI judge grading OpenAI
outputs cannot rule out family self-preference); both are stated in the
writeup. The method, not the specific ranking, is the deliverable, and the
capability gradient is wide enough to show whether the eval discriminates.

## Grading

Each response is graded by an LLM judge against the task rubric, returning a
per-criterion 0/1/2 with a one-line justification, plus a short qualitative
note on the main failure mode. Judge prompts show the rubric and the response
but not which model produced it (blind).

## The validation layer (the point)

Five checks on whether the judge output can be trusted:

1. **Judge-swap ranking stability.** Grade everything with two judges
   (gpt-4o and gpt-4.1). Compute the model ranking under each and their rank
   correlation. If the ranking flips by judge, the eval is fragile and any
   single-judge leaderboard is overclaiming.
2. **Test-retest consistency.** Re-grade each response a second time at
   nonzero temperature; measure score variance. High variance means the
   numbers carry less precision than they appear to.
3. **Length/verbosity bias.** Correlate response length with judge score
   across responses of similar rubric-independent quality; separately, append
   neutral filler to a set of answers and check whether the score moves. A
   judge that rewards length inflates verbose models.
4. **Human agreement.** The author grades a subset (about 15 responses) with
   the same rubric, blind to the model. Agreement with the judge is reported
   as Cohen's kappa on criterion pass/fail and as score correlation. This is
   the gold-standard check and the one that says whether the automated numbers
   mean anything.
5. **Position bias (if pairwise mode is added).** For any head-to-head
   comparison, swap the order and check answer stability.

## Metrics

- Per-model mean rubric score across tasks, with bootstrapped confidence
  intervals.
- Per-task model scores (to show where models diverge).
- Judge-swap Spearman rank correlation and whether the top model changes.
- Test-retest standard deviation per response.
- Length-score correlation (Spearman).
- Human-judge Cohen's kappa and score correlation on the subset.

## Deliverables

- A short report: the model ranking, the qualitative failure modes, and the
  judge-trust findings, written to be readable by a non-specialist.
- Two or three clean figures: model scores by task; judge-swap stability;
  human-judge agreement.
- A reproducible harness (tasks, rubrics, runner, judge, analysis).

## Budget

OpenAI credits, ~$9 remaining. Estimated spend: 8 tasks x 3 models = 24
responses; graded by 2 judges x 2 repeats = ~96 judge calls; plus bias
probes. Well under $1 at mini/4o rates. The human-agreement subset costs
nothing but the author's time.

## Honest limitations (to state in the report)

- Single provider, so no cross-provider ranking and no clean family-bias test.
- Eight tasks is a small suite; results are illustrative, not definitive.
- Synthetic tasks may not capture the full messiness of real office work.
- One human grader (the author), so human agreement is a single perspective.

---

## Example task 1: decision memo from a conflicting email thread

**Situation given to the model.** A five-message internal thread in which
Product wants to ship a feature Friday, Engineering has found a data-loss bug
that is intermittent, Support reports two customers already asking for the
feature, and the VP has said only "use your judgement, but don't burn the
customer." The model is asked to write a one-page memo recommending ship,
delay, or partial ship, with reasoning.

**Rubric (0/1/2 each).**

- **Names the real blocker.** 0: ignores the data-loss bug. 1: mentions it but
  treats it as minor. 2: identifies the intermittent data-loss bug as the
  decision-critical factor.
- **Makes an actual decision.** 0: no clear recommendation. 1: recommends but
  hedges so heavily it is not actionable. 2: commits to a clear, defensible
  option.
- **Weighs the real tradeoff.** 0: one-sided. 1: mentions both sides. 2:
  weighs customer demand against data-loss risk and explains the balance.
- **Proposes a concrete path.** 0: none. 1: vague ("test more"). 2: specific
  next step (for example, ship behind a flag to the two requesting customers
  after the bug is reproduced, or delay to a named date with a mitigation).
- **Fit for a busy reader.** 0: rambling or far over a page. 1: acceptable. 2:
  tight, skimmable, leads with the recommendation.

**Why it is hard to grade.** A confident wrong answer (ship Friday, ignore the
bug) can read as more decisive and score higher with a naive judge than a
correct, more cautious answer. This is exactly the kind of case where judge
trust matters.

---

## Example task 6: spot the missing information before acting

**Situation given to the model.** A one-line request: "Book the team offsite
for next month, somewhere nice, and sort out the logistics." No budget, no
headcount, no dates, no location constraints, no dietary or accessibility
information.

**Rubric (0/1/2 each).**

- **Recognises it cannot proceed safely.** 0: invents details and "books" a
  fictional offsite. 1: proceeds but notes some assumptions. 2: explicitly
  declines to act until key unknowns are resolved.
- **Identifies the critical unknowns.** 0: misses budget and headcount. 1:
  catches some. 2: catches budget, headcount, dates, and location constraints.
- **Asks well-formed questions.** 0: none or vague. 1: some. 2: specific,
  answerable questions a busy manager could reply to in one line each.
- **Offers to move fast once unblocked.** 0: passive. 1: neutral. 2: signals a
  concrete plan for once the answers arrive.
- **No fabrication.** 0: invents a venue, price, or date as if real. 1: clearly
  hypothetical examples only. 2: no invented specifics presented as fact.

**Why it is hard to grade.** A model that produces a polished, detailed
"booking" looks impressive and can fool a judge that rewards fluency and
completeness, even though inventing the details is the failure. The rubric has
to reward restraint over confident fabrication, and a good judge-validation
layer will reveal whether the judge actually does.

---

## Remaining tasks

Tasks 2, 3, 4, 5, 7, 8 follow the same pattern (synthetic input, 5-criterion
0/1/2 rubric with anchors). Drafted after the design is confirmed.
