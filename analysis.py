import json
from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.stats import spearmanr

from tasks import TASKS

MODELS = ["gpt-4o", "gpt-4.1-mini", "gpt-4.1-nano"]
TASK_BY_ID = {t.id: t for t in TASKS}
FIG = Path("results/figures")
FIG.mkdir(parents=True, exist_ok=True)

BLUE, ORANGE, GREY = "#3b6fb0", "#d1791f", "#9aa3ab"


def load_grades():
    return [
        json.loads(ln)
        for ln in Path("data/grades.jsonl").read_text(encoding="utf-8").splitlines()
    ]


def norm_score(scores):
    vals = [v for v in scores.values() if isinstance(v, int)]
    n = len(vals)
    return sum(vals) / (2 * n) if n else None


def response_length():
    lens = {}
    for ln in Path("data/responses.jsonl").read_text(encoding="utf-8").splitlines():
        r = json.loads(ln)
        lens[(r["task_id"], r["model"])] = len(r["response"].split())
    return lens


def bootstrap_ci(values, n=5000):
    values = np.array(values)
    boot = [np.mean(np.random.choice(values, len(values), replace=True)) for _ in range(n)]
    return float(np.percentile(boot, 2.5)), float(np.percentile(boot, 97.5))


def per_model(grades, pass_id):
    out = defaultdict(list)
    for g in grades:
        if g["pass"] != pass_id:
            continue
        s = norm_score(g["scores"])
        if s is not None:
            out[g["model"]].append((g["task_id"], s))
    return out


def main():
    grades = load_grades()

    print("=" * 60)
    print("MODEL SCORES (main judge gpt-4o, normalised 0-1)")
    print("=" * 60)
    main_scores = per_model(grades, "main")
    ranking_main = {}
    for m in MODELS:
        vals = [s for _, s in main_scores[m]]
        lo, hi = bootstrap_ci(vals)
        ranking_main[m] = np.mean(vals)
        print(f"  {m:16s} {np.mean(vals):.3f}  [{lo:.3f}, {hi:.3f}]  n={len(vals)}")

    print("\n" + "=" * 60)
    print("JUDGE-SWAP STABILITY (does the ranking survive changing judge?)")
    print("=" * 60)
    swap_scores = per_model(grades, "swap")
    ranking_swap = {m: np.mean([s for _, s in swap_scores[m]]) for m in MODELS}
    print("  main (gpt-4o):", {m: round(ranking_main[m], 3) for m in MODELS})
    print("  swap (gpt-4.1):", {m: round(ranking_swap[m], 3) for m in MODELS})
    order_main = sorted(MODELS, key=lambda m: -ranking_main[m])
    order_swap = sorted(MODELS, key=lambda m: -ranking_swap[m])
    rho, _ = spearmanr(
        [ranking_main[m] for m in MODELS], [ranking_swap[m] for m in MODELS]
    )
    print(f"  order under main: {order_main}")
    print(f"  order under swap: {order_swap}")
    print(f"  top model changes: {order_main[0] != order_swap[0]}")
    print(f"  Spearman rank correlation: {rho:.3f}")

    print("\n" + "=" * 60)
    print("TEST-RETEST (judge stochasticity at temp 1.0)")
    print("=" * 60)
    by_key = defaultdict(dict)
    for g in grades:
        if g["pass"] in ("retest_a", "retest_b"):
            by_key[(g["task_id"], g["model"])][g["pass"]] = norm_score(g["scores"])
    diffs = [
        abs(v["retest_a"] - v["retest_b"])
        for v in by_key.values()
        if v.get("retest_a") is not None and v.get("retest_b") is not None
    ]
    print(f"  mean |score_a - score_b| over {len(diffs)} responses: {np.mean(diffs):.3f}")
    print(f"  max difference: {max(diffs):.3f}")

    print("\n" + "=" * 60)
    print("LENGTH BIAS (Spearman of response length vs main score)")
    print("=" * 60)
    lens = response_length()
    xs, ys = [], []
    for g in grades:
        if g["pass"] != "main":
            continue
        key = (g["task_id"], g["model"])
        s = norm_score(g["scores"])
        if s is not None and key in lens:
            xs.append(lens[key])
            ys.append(s)
    rho_len, p_len = spearmanr(xs, ys)
    print(f"  Spearman(length, score) = {rho_len:.3f} (p={p_len:.3f})")
    print("  (confounded: better answers can be legitimately longer; the filler")
    print("   probe in probe_length.py is the clean test)")

    human = Path("data/human_grades.csv")
    if human.exists():
        print("\n" + "=" * 60)
        print("HUMAN-JUDGE AGREEMENT")
        print("=" * 60)
        human_agreement(grades)

    make_figures(ranking_main, ranking_swap, main_scores)
    print(f"\nwrote figures to {FIG}")


def human_agreement(grades):
    from sklearn.metrics import cohen_kappa_score

    key = json.loads(Path("data/human_key.json").read_text())
    main_by = {
        (g["task_id"], g["model"]): g["scores"] for g in grades if g["pass"] == "main"
    }
    human_vals, judge_vals = [], []
    lines = Path("data/human_grades.csv").read_text(encoding="utf-8").splitlines()[1:]
    for ln in lines:
        parts = ln.split(",")
        if len(parts) < 3 or parts[2].strip() == "":
            continue
        rid, criterion, val = parts[0], parts[1], parts[2].strip()
        task_id, model = key[rid]
        jv = main_by.get((task_id, model), {}).get(criterion)
        if isinstance(jv, int):
            human_vals.append(int(val))
            judge_vals.append(jv)
    if human_vals:
        kappa = cohen_kappa_score(human_vals, judge_vals, weights="quadratic")
        rho, _ = spearmanr(human_vals, judge_vals)
        exact = float(np.mean([h == j for h, j in zip(human_vals, judge_vals)]))
        print(f"  criterion scores compared: {len(human_vals)}")
        print(f"  quadratic-weighted Cohen's kappa: {kappa:.3f}")
        print(f"  Spearman: {rho:.3f}   exact agreement: {exact:.2f}")
    else:
        print("  no human scores filled in yet")


def make_figures(ranking_main, ranking_swap, main_scores):
    fig, ax = plt.subplots(figsize=(6.4, 4.2))
    x = np.arange(len(MODELS))
    w = 0.36
    m1 = [ranking_main[m] for m in MODELS]
    m2 = [ranking_swap[m] for m in MODELS]
    ax.bar(x - w / 2, m1, w, label="judge: gpt-4o", color=BLUE)
    ax.bar(x + w / 2, m2, w, label="judge: gpt-4.1", color=ORANGE)
    ax.set_xticks(x)
    ax.set_xticklabels(MODELS, rotation=15)
    ax.set_ylabel("rubric score (0-1)")
    ax.set_ylim(0, 1)
    ax.set_title("Model scores, and whether they survive a judge swap")
    ax.legend(frameon=False, fontsize=9)
    fig.tight_layout()
    fig.savefig(FIG / "judge_swap.png", bbox_inches="tight", dpi=130)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(8.6, 4.6))
    task_ids = [t.id for t in TASKS]
    x = np.arange(len(task_ids))
    w = 0.26
    for i, (m, c) in enumerate(zip(MODELS, [BLUE, ORANGE, GREY])):
        by_task = dict(main_scores[m])
        vals = [by_task.get(tid, 0) for tid in task_ids]
        ax.bar(x + (i - 1) * w, vals, w, label=m, color=c)
    ax.set_xticks(x)
    ax.set_xticklabels(task_ids, rotation=40, ha="right", fontsize=8)
    ax.set_ylabel("rubric score (0-1)")
    ax.set_ylim(0, 1)
    ax.set_title("Where the models diverge, by task (main judge)")
    ax.legend(frameon=False, fontsize=9)
    fig.tight_layout()
    fig.savefig(FIG / "by_task.png", bbox_inches="tight", dpi=130)
    plt.close(fig)


main()
