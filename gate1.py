"""Step 4. The numbers for Gate 1, and what the next runs will cost.   Run: uv run gate1.py trial

Gate 1 (fixed before we looked): at least 80% of the answers of BOTH models finish and contain a program that loads.
A near miss (added on Dec 28, after the first trial and before the second one): both models at least 70% and less than 20 points apart. Then
we go on only if people or blind readers agree with our reading of at least 38 of 40 answers, and we print the loss next to every result.
"""
import json
import statistics as st
import sys
from pathlib import Path

run = sys.argv[1] if len(sys.argv) > 1 else "trial"
rows = [json.loads(line) for line in open(f"data/results_{run}.jsonl", encoding="utf-8")]
speed = {}
if Path("data/speed.jsonl").exists():
    for info in map(json.loads, open("data/speed.jsonl")):
        if info["run"] == run:
            speed[info["name"]] = info
# The first three are answers that we LOSE. The others contain a program that we can judge.
LOST = ["not finished", "no program", "does not load"]
OUTCOMES = LOST + ["fails a visible test", "right", "silent bug", "only too slow or too big", "changes from run to run"]


def share(part, whole):
    return f"{100 * part / whole:5.0f}%" if whole else "    -"


def kind(task):
    """Three kinds of tasks, because the answers to a hard question are much longer than the answers to an easy one."""
    return "short" if task["source"] != "leetcode" else "easy LeetCode" if task["difficulty"] == "Easy" else "harder LeetCode"


kind_of, study = {}, dict.fromkeys(("short", "easy LeetCode", "harder LeetCode"), 0)  # study: how many tasks of each kind round 1 has
for path in Path("data").glob("tasks_*.jsonl"):
    for t in map(json.loads, open(path, encoding="utf-8")):
        kind_of[t["id"]] = kind(t)
        study[kind(t)] += path.name in ("tasks_short.jsonl", "tasks_leetcode.jsonl")


def like_round_1(rows, number):
    """The average of a number over all answers, if this run had the same mix of tasks as round 1. None if a kind is missing here."""
    groups = {k: [number(r) for r in rows if kind_of[r["id"]] == k] for k in study if study[k]}
    return sum(study[k] * st.mean(v) for k, v in groups.items()) / sum(study.values()) if groups and all(groups.values()) else None


LIMITS = (4096, 8192, 12288, 16384)
lost, kept = {}, {cap: [] for cap in LIMITS}
for name, model in json.load(open("models.json")).items():
    mine = [r for r in rows if r["repo"] == model["repo"]]
    if not mine:
        continue
    tokens = sorted(r["tokens"] for r in mine)
    print(f"\n{name}: {model['repo']}  ({len(mine)} answers)")
    for o in OUTCOMES:
        print(f"  {o:<31} {share(sum(r['outcome'] == o for r in mine), len(mine))}{'   lost' if o in LOST else ''}")
    if any("raw" in r for r in mine):
        print(f"  {'(silent bug, public tests as is)':<31} {share(sum(r.get('raw') == 'silent bug' for r in mine), len(mine))}   what we would report without cleaning the tests")
    lost[name] = sum(r["outcome"] in LOST for r in mine) / len(mine)
    print(f"  {'FINISHED, AND THE PROGRAM LOADS':<31} {share(1 - lost[name], 1)}   <- Gate 1 needs 80%")
    print(f"  tokens per answer: middle {st.median(tokens):.0f}, average {st.mean(tokens):.0f}, longest {tokens[-1]}")
    unfinished = sum(r["tokens"] for r in mine if not r["finished"])
    print(f"  tokens spent on answers that never finished {share(unfinished, sum(tokens))}")
    ends = [r for r in mine if r["finished"]]
    if like_round_1(ends, len) is not None:
        print("  if the tasks were mixed like in round 1:")
        print(f"    finished, and the program loads {share(like_round_1(mine, lambda r: r['outcome'] not in LOST), 1)}")
        for cap in LIMITS:
            kept[cap].append(like_round_1(ends, lambda r: r["tokens"] <= cap))
            cost = like_round_1(mine, lambda r: min(r["tokens"], cap)) / like_round_1(mine, lambda r: r["tokens"])
            print(f"    a limit of {cap:>5} tokens keeps {share(kept[cap][-1], 1)} of the finished answers and costs {share(cost, 1)}")
    info = speed.get(name)
    if info:
        per_second = info["tokens"] / max(1, info["answer_seconds"])
        price = 1e6 / per_second * info["price_per_second"]
        print(f"  speed {per_second:.0f} tokens a second, so about ${price:.2f} per million tokens on {info['gpu']}")
        for k, n in study.items():
            some = [r["tokens"] for r in mine if kind_of[r["id"]] == k]
            if some:  # a big run fills the GPU better, so it should cost less than this
                print(f"  forecast: {n} {k} tasks x 4 answers x {st.mean(some):,.0f} tokens = at most about ${n * 4 * st.mean(some) / 1e6 * price:.2f}")

worst, apart = max(lost.values(), default=1), max(lost.values(), default=1) - min(lost.values(), default=0)
if run == "trial":
    verdict = "FAILED on Dec 27. The new numbers above do not count, because the reading rule was repaired with these answers. trial2 decides."
elif len(lost) == 2 and worst <= 0.2:
    verdict = "PASS"
elif len(lost) == 2 and worst <= 0.3 and apart < 0.2:
    verdict = "NEAR MISS. Go on only if 38 of 40 answers were read rightly. Then print the loss next to every result."
else:
    verdict = "FAIL. Do not start the big run. Read the answers and tell me what you see."
print("\nGATE 1:", verdict)
if len(lost) == 2 and abs(lost["base"] - lost["rl"]) > 0.1:
    print(f"CAREFUL: we lose {100 * lost['base']:.0f}% of the base answers and {100 * lost['rl']:.0f}% of the RL answers. "
          "More than 10 points apart is not a fair comparison. Look at the reasons first.")
if all(len(v) == 2 for v in kept.values()):  # the rule is older than any answer: the smallest limit that keeps 95% for BOTH models
    limit = next((cap for cap in LIMITS if min(kept[cap]) >= 0.95), LIMITS[-1])
    print(f"LENGTH LIMIT for the next runs, the same for both models: --max-tokens {limit}")
print("'silent bug' is not the final label yet: a test can be allowed and still be wrong. We check every one before we count anything.")
