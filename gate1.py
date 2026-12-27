"""Step 4. The numbers for Gate 1, and what the next runs will cost.   Run: uv run gate1.py trial

Gate 1 (fixed before we looked): at least 80% of the answers of BOTH models finish and contain a program that loads.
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


def questions(name):
    path = Path(f"data/tasks_{name}.jsonl")
    return sum(1 for _ in open(path, encoding="utf-8")) if path.exists() else 0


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
    lost[name] = sum(r["outcome"] in LOST for r in mine) / len(mine)
    print(f"  {'FINISHED, AND THE PROGRAM LOADS':<31} {share(1 - lost[name], 1)}   <- Gate 1 needs 80%")
    print(f"  tokens per answer: middle {st.median(tokens):.0f}, average {st.mean(tokens):.0f}, longest {tokens[-1]}")
    unfinished = sum(r["tokens"] for r in mine if not r["finished"])
    print(f"  tokens spent on answers that never finished {share(unfinished, sum(tokens))}")
    ends = [r["tokens"] for r in mine if r["finished"]]  # how long the finished answers are
    for cap in LIMITS:
        kept[cap].append(sum(t <= cap for t in ends) / max(1, len(ends)))
        cost = sum(min(t, cap) for t in tokens) / sum(tokens)
        print(f"  with a limit of {cap:>5} tokens: keeps {share(kept[cap][-1], 1)} of the finished answers, costs {share(cost, 1)} of this run")
    info = speed.get(name)
    if info:
        per_second = info["tokens"] / max(1, info["answer_seconds"])
        price = 1e6 / per_second * info["price_per_second"]
        print(f"  speed {per_second:.0f} tokens a second, so about ${price:.2f} per million tokens on {info['gpu']}")
        for tasks in ("short", "leetcode"):
            n = questions(tasks)
            print(f"  forecast: all {n} {tasks} tasks x 4 answers = ${n * 4 * st.mean(tokens) / 1e6 * price:.2f}")

good = len(lost) == 2 and all(x <= 0.2 for x in lost.values())
print("\nGATE 1:", "PASS" if good else "FAIL. Do not start the big run. Read the answers and tell me what you see.")
if len(lost) == 2 and abs(lost["base"] - lost["rl"]) > 0.1:
    print(f"CAREFUL: we lose {100 * lost['base']:.0f}% of the base answers and {100 * lost['rl']:.0f}% of the RL answers. "
          "More than 10 points apart is not a fair comparison. Look at the reasons first.")
if len(lost) == 2:  # the rule was fixed before the first run: the smallest limit that keeps 95% for BOTH models
    limit = next((cap for cap in LIMITS if min(kept[cap]) >= 0.95), LIMITS[-1])
    print(f"LENGTH LIMIT for the next runs, the same for both models: --max-tokens {limit}")
print("'silent bug' is a raw label here: some of these tests may be wrong. We clean the labels before we count anything.")
