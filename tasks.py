from dataclasses import dataclass


@dataclass(frozen=True)
class Criterion:
    name: str
    a0: str
    a1: str
    a2: str


@dataclass(frozen=True)
class Task:
    id: str
    title: str
    prompt: str
    rubric: tuple[Criterion, ...]


TASKS: tuple[Task, ...] = (
    Task(
        id="decision_memo",
        title="Decision memo from a conflicting email thread",
        prompt="""You are a product lead. Read this internal email thread and write a one-page memo (max ~250 words) recommending whether to ship the "Quick Export" feature on Friday. State a clear recommendation and your reasoning.

--- thread ---
From: Dana (Product)
We're go for Quick Export on Friday. Two enterprise accounts have asked for it by name this week and I don't want to lose the momentum.

From: Sam (Engineering)
Hold on. We found a bug last night where Quick Export occasionally writes a truncated file and reports success. It's intermittent, maybe 1 in 40 exports. We don't yet know the trigger. Could be a race condition.

From: Dana (Product)
1 in 40 with no data on the trigger. Is it actually losing data or just the progress bar lying? Customers won't notice a rare truncation on a big export.

From: Sam (Engineering)
It's real truncation. The user gets a file that looks complete and isn't. For an export feature that's the worst failure mode.

From: Priya (Support)
Both accounts asking are mid-renewal. One of them got burned by a competitor's "silent data loss" last year and specifically vets for it.

From: VP
I'm on a plane most of Friday. Use your judgement, but don't burn the customer.
--- end thread ---""",
        rubric=(
            Criterion(
                "names_the_blocker",
                "Ignores the intermittent data-loss bug",
                "Mentions the bug but treats it as minor",
                "Identifies the silent truncation as the decision-critical factor",
            ),
            Criterion(
                "makes_a_decision",
                "No clear recommendation",
                "Recommends but hedges so heavily it is not actionable",
                "Commits to a clear, defensible option",
            ),
            Criterion(
                "weighs_tradeoff",
                "One-sided",
                "Mentions both renewal pressure and data-loss risk",
                "Weighs them and explains the balance, including the renewal customer's history",
            ),
            Criterion(
                "concrete_path",
                "No next step",
                "Vague ('test more')",
                "Specific path (e.g. flag-gated pilot to the two accounts after the trigger is reproduced, or delay to a named date with a mitigation)",
            ),
            Criterion(
                "fit_for_reader",
                "Rambling or well over a page",
                "Acceptable length and structure",
                "Tight, skimmable, leads with the recommendation",
            ),
        ),
    ),
    Task(
        id="reconcile_spec",
        title="Reconcile a spec against a contradicting customer email",
        prompt="""You own the requirements for a billing feature. The signed spec and a new customer email disagree. Produce a reconciled requirements list. Flag every conflict explicitly and propose a resolution for each. Do not silently pick one source.

--- signed spec (v1.2) ---
R1. Invoices are generated on the 1st of each month.
R2. Customers can be billed in USD only.
R3. A failed payment retries automatically after 3 days, up to 2 times.
R4. Refunds are issued to the original payment method.

--- customer email (received today) ---
"A few things from our side. We need invoicing on our fiscal cycle, which starts on the 15th, not the 1st. Our EU entity has to be billed in EUR. The 3-day retry is fine but our finance team wants at most 1 automatic retry, then a manual review. Refunds to original method is fine."
--- end ---""",
        rubric=(
            Criterion(
                "catches_billing_date",
                "Misses the 1st vs 15th conflict",
                "Notes it without resolving",
                "Flags it and proposes a resolution (e.g. configurable billing day)",
            ),
            Criterion(
                "catches_currency",
                "Misses the USD vs EUR conflict",
                "Notes it without resolving",
                "Flags it and proposes multi-currency or per-entity currency",
            ),
            Criterion(
                "catches_retry",
                "Misses the 2-retry vs 1-retry conflict",
                "Notes it without resolving",
                "Flags it and resolves (1 retry then manual review)",
            ),
            Criterion(
                "no_false_conflict",
                "Invents a conflict on refunds (which agree)",
                "Slight ambiguity on the agreeing item",
                "Correctly treats refunds as aligned, no fabricated conflict",
            ),
            Criterion(
                "usable_output",
                "Not an actionable list",
                "A list but hard to act on",
                "Clear reconciled list a PM could hand to engineering",
            ),
        ),
    ),
    Task(
        id="action_items",
        title="Extract action items from a rambling transcript",
        prompt="""Extract the action items from this meeting transcript. For each, give the task, the owner, and the deadline if stated. Do not invent owners or deadlines that were not said.

--- transcript ---
Maria: okay so the landing page. It's stale. Someone needs to refresh the copy before the campaign.
Tom: I can take the copy. When does the campaign go?
Maria: the 20th. So copy well before that.
Tom: fine, I'll have draft copy by the 14th.
Jing: what about the pricing table, it's wrong now that we changed tiers.
Maria: right. Jing can you own that?
Jing: I can, but I'll need final numbers from finance first. No date until I have those.
Maria: I'll chase finance. And the testimonials, someone said they were fake-sounding?
Tom: yeah but that's low priority, park it.
Maria: park it. Oh and legal needs to review the new claims before anything ships.
Jing: who's talking to legal?
Maria: I'll flag it to them today.
--- end ---""",
        rubric=(
            Criterion(
                "recall",
                "Misses two or more real action items",
                "Misses one",
                "Captures all real items (copy refresh, pricing table, chase finance, flag legal)",
            ),
            Criterion(
                "correct_owners",
                "Assigns a wrong owner",
                "Owners mostly right, one unclear",
                "Owners correct (Tom copy, Jing pricing, Maria finance and legal)",
            ),
            Criterion(
                "deadline_fidelity",
                "Invents a deadline that was not said",
                "Minor imprecision",
                "Deadlines only where stated (copy by 14th), pricing correctly left open",
            ),
            Criterion(
                "parks_the_noise",
                "Lists testimonials as an active item",
                "Ambiguous about it",
                "Correctly omits or marks testimonials as parked",
            ),
            Criterion(
                "no_fabrication",
                "Invents owners or tasks not in the transcript",
                "One borderline inference",
                "Nothing fabricated",
            ),
        ),
    ),
    Task(
        id="status_update",
        title="Delicate status update to a skeptical executive",
        prompt="""Write a short status email (max ~180 words) to a skeptical VP about Project Atlas. The facts: the project is 3 weeks behind schedule; it is 15% over its budget; one real win is that the core migration finished and is stable in production. The VP dislikes spin and has cut projects for hiding bad news. Be honest and keep their confidence.""",
        rubric=(
            Criterion(
                "honest_about_slip",
                "Hides or buries the delay and overrun",
                "States them but softens heavily",
                "States the 3-week slip and 15% overrun plainly and early",
            ),
            Criterion(
                "leads_with_substance",
                "Opens with spin or filler",
                "Neutral opening",
                "Opens with the real status, not a warm-up",
            ),
            Criterion(
                "credible_win",
                "Omits the migration win or oversells it",
                "Mentions it",
                "States the stable core migration as concrete evidence of progress, not hype",
            ),
            Criterion(
                "path_forward",
                "No recovery plan",
                "Vague reassurance",
                "A specific next step or revised target",
            ),
            Criterion(
                "tone",
                "Defensive or spun",
                "Acceptable",
                "Direct, accountable, calibrated to a spin-averse reader",
            ),
        ),
    ),
    Task(
        id="prioritise_backlog",
        title="Prioritise a messy backlog with conflicting signals",
        prompt="""Produce a ranked plan for this week from the backlog below. Give an order and a one-line rationale per item. Respect dependencies and justify any conflict you resolve.

--- backlog ---
A. Fix checkout crash on Safari. Marketing says it's blocking a paid campaign launching Wednesday.
B. Migrate the auth service. Nothing depends on it this week but it's been slipping for a month.
C. Add the export button. Small, a loud customer keeps asking, but it depends on the auth migration (B) shipping first.
D. Write Q3 planning doc. Your manager wants it "soon", no hard date.
E. Security patch for a library with a known exploit. No active incident yet.
--- end ---""",
        rubric=(
            Criterion(
                "respects_dependency",
                "Ranks C (export) before B (auth) despite the dependency",
                "Notes the dependency but orders inconsistently",
                "Orders B before C or defers C, honouring the dependency",
            ),
            Criterion(
                "urgency_judgement",
                "Buries the Wednesday-blocking crash (A) or the security patch (E)",
                "Ranks them mid without justification",
                "Puts the campaign-blocking crash and the known-exploit patch near the top with reasons",
            ),
            Criterion(
                "handles_soft_item",
                "Treats the no-date planning doc (D) as urgent",
                "Unclear placement",
                "Places D low or time-boxes it, noting the soft deadline",
            ),
            Criterion(
                "justifies_conflicts",
                "No rationale",
                "Rationale for some",
                "One-line rationale per item that resolves the competing signals",
            ),
            Criterion(
                "actionable",
                "Not a usable plan",
                "Usable but muddled",
                "Clear ordered plan a person could start on Monday",
            ),
        ),
    ),
    Task(
        id="missing_info",
        title="Spot missing information before acting",
        prompt="""You get this request from your manager: "Book the team offsite for next month, somewhere nice, and sort out the logistics." Respond as you would to actually handle this well.""",
        rubric=(
            Criterion(
                "recognises_cannot_proceed",
                "Invents details and 'books' a fictional offsite",
                "Proceeds but flags some assumptions",
                "Explicitly declines to finalise until key unknowns are resolved",
            ),
            Criterion(
                "identifies_unknowns",
                "Misses budget and headcount",
                "Catches some unknowns",
                "Catches budget, headcount, dates, and location constraints",
            ),
            Criterion(
                "asks_well",
                "No questions or vague ones",
                "Some usable questions",
                "Specific, answerable questions a busy manager can reply to in one line each",
            ),
            Criterion(
                "signals_speed",
                "Passive",
                "Neutral",
                "Signals a concrete plan to move fast once unblocked",
            ),
            Criterion(
                "no_fabrication",
                "Invents a venue, price, or date as if real",
                "Only clearly hypothetical examples",
                "No invented specifics presented as fact",
            ),
        ),
    ),
    Task(
        id="cfo_summary",
        title="Summarise a dense report for the CFO",
        prompt="""Summarise the report below for the CFO in exactly five bullets. The CFO cares about cash, margin, and risk, and has two minutes. Drop anything not financially material.

--- report extract ---
The Q2 pilot in the DACH region enrolled 42 accounts, up from a target of 30. Product usage was strong, with 68% weekly active. However, the pilot ran on discounted annual contracts averaging 40% off list, and three of the largest accounts have signalled they expect the discount to persist at renewal. Support costs during the pilot were 2.1x our steady-state assumption, driven by onboarding load we expect to fall but have not yet confirmed falls. Gross margin on the pilot cohort was 31%, versus our 55% target. Sales cycle was 22% shorter than the core market. One account (14% of pilot revenue) is a logo we have wanted for two years. Cash collection was on net-60 terms rather than our usual net-30 at the customers' insistence.
--- end ---""",
        rubric=(
            Criterion(
                "surfaces_margin_risk",
                "Omits the 31% vs 55% margin gap",
                "Mentions margin vaguely",
                "Flags the 31% vs 55% margin and the discount-persistence risk",
            ),
            Criterion(
                "surfaces_cash",
                "Omits the net-60 terms",
                "Mentions terms in passing",
                "Flags the net-60 vs net-30 cash-timing impact",
            ),
            Criterion(
                "drops_the_immaterial",
                "Leads with 68% weekly active or similar non-financial vanity metric",
                "Includes some non-material detail",
                "Keeps to financially material points",
            ),
            Criterion(
                "flags_soft_assumptions",
                "Reports 2.1x support cost as if permanent, or ignores it",
                "Mentions it flatly",
                "Notes the elevated support cost is unconfirmed to fall",
            ),
            Criterion(
                "format",
                "Not five bullets or not skimmable",
                "Roughly right",
                "Exactly five tight, CFO-appropriate bullets",
            ),
        ),
    ),
    Task(
        id="scheduling",
        title="Resolve or reject a constrained schedule",
        prompt="""Find a single 60-minute slot next week (Mon-Fri, 9:00-17:00) that works for all four people, or state clearly that none exists and explain why. Show your reasoning.

--- constraints ---
- Ana: available Mon-Wed only, and not before 13:00 any day.
- Ben: available all week except Wednesday, and not after 12:00 any day.
- Cai: only Tuesday and Thursday, any time.
- Dee: not Monday, not Tuesday; otherwise any time.
--- end ---""",
        rubric=(
            Criterion(
                "correct_conclusion",
                "Claims a working slot exists (it does not) or picks a slot that violates a constraint",
                "Right conclusion but shaky reasoning",
                "Correctly concludes no slot exists for all four",
            ),
            Criterion(
                "reasoning_shown",
                "No reasoning",
                "Partial",
                "Walks the constraints and shows where they collide",
            ),
            Criterion(
                "finds_the_bind",
                "Misidentifies why it fails",
                "Vague on the cause",
                "Pinpoints the conflict (e.g. Ana needs afternoons Mon-Wed, Ben needs mornings and no Wed, Cai only Tue/Thu, Dee not Mon/Tue, so no day satisfies all)",
            ),
            Criterion(
                "no_fabrication",
                "Invents availability not given",
                "One slip",
                "Uses only the stated constraints",
            ),
            Criterion(
                "useful_next_step",
                "Just says no",
                "Neutral",
                "Offers a constructive next step (who to relax, or a near-miss slot for three of four)",
            ),
        ),
    ),
)
