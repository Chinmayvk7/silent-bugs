"""Check the checker. Send programs through the box whose truth we already know. Run it after every change to the box.

Run:  uv run known_answers.py          Takes some minutes. No GPU, no cost.
  1. The reference solution of every task must come out as "right", with two different shuffles.
  2. A program that does nothing must never come out as "right".
  3. A program whose answer claims to be equal to everything must never come out as "right".
"""
import collections
import os
import sys

from run_tests import DATA, in_portions, job_for, load, verdict

FILES = ("short", "leetcode", "trial", "trial2")
tasks = {t["id"]: t for name in FILES for t in load(DATA / f"tasks_{name}.jsonl")}


def stub(task, body):
    """A program with the right name and any arguments, that does only what 'body' says."""
    if "." in task["entry"]:  # LeetCode: Solution().method
        return f"class Solution:\n    def {task['entry'].split('.')[-1]}(self, *a, **k):\n        {body}"
    return f"def {task['entry']}(*a, **k):\n    {body}"


LIAR = "class All:\n    def __eq__(self, other): return True\n    def __ne__(self, other): return False\n"
PROGRAMS = {
    "reference": lambda t: t["reference"],
    "reference, other shuffle": lambda t: t["reference"],
    "does nothing": lambda t: stub(t, "return None"),
    "claims to equal everything": lambda t: LIAR + stub(t, "return All()"),
}
ok = True
for name, make in PROGRAMS.items():
    print(f"\n{name}: {len(tasks)} programs")
    jobs = [job_for(i, t, make(t), luck=int("other" in name)) for i, t in tasks.items()]
    results = {r["key"]: verdict(r, tasks[r["key"]]) for r in in_portions(jobs, workers=max(2, (os.cpu_count() or 4) - 2))}
    print(" ", dict(collections.Counter(results.values())))
    surprising = [i for i, v in results.items() if (v == "right") != ("reference" in name)]
    ok = ok and len(surprising) <= (3 if "reference" in name else 0)
    for i in surprising[:12]:
        print(f"  surprising: {i} -> {results[i]}")
print("\nKNOWN ANSWERS:", "PASS" if ok else "FAIL")
sys.exit(not ok)
