"""Step 3. Pull the program out of every answer and run it against the visible and the hidden tests.

Run:  uv run run_tests.py trial          Reads data/answers_trial_base.jsonl and ..._rl.jsonl, writes data/results_trial.jsonl
All programs run in a Docker container with no network, no access to your files and no keys.
"""
import ast
import json
import os
import re
import subprocess
import sys
import textwrap
from pathlib import Path

DATA = Path("data")
BOX = "silent-bugs-box"
LOCKED = ["docker", "run", "--rm", "-i",
          "--network", "none",              # it cannot send or fetch anything
          "--read-only", "--tmpfs", "/tmp:size=64m",   # it cannot change files, except in a small throwaway folder
          "--memory", "6g", "--cpus", str(min(4, os.cpu_count() or 1)), "--pids-limit", "256",  # nor eat the whole laptop
          "--cap-drop", "ALL", "--security-opt", "no-new-privileges"]


# What stands between two programs? ``` with or without the word python, or </think>, the end of the thinking.
# Our prompt also shows the words python and CODE on lines of their own, so a line with only such a word is a mark too.
MARK = re.compile(r"```(?:[ \t]*(?:[Pp]ython3?|py)\b)?|</think>|^[ \t]*(?:[Pp]ython3?|CODE)[ \t]*$", flags=re.M)


def pieces(answer):
    """The text between every two neighbouring marks, in order."""
    cut = [piece.strip("\n") for piece in MARK.split(answer)]
    return [textwrap.dedent(p).strip("\n") if p[:1] in (" ", "\t") else p for p in cut]  # a block inside a list is moved to the right


def parts(program):
    """The statements of a program. Empty if it is not valid Python."""
    try:
        return ast.parse(program).body
    except (SyntaxError, ValueError, MemoryError, RecursionError):
        return []


def pick_program(answer, entry=""):
    """The last piece that is valid Python and defines the asked name. If no piece does: the last piece that defines anything.
    The same rule for both models."""
    name, _, method = entry.replace("()", "").partition(".")  # "add", or "Solution" and "addTwo": every LeetCode program is called Solution
    programs = [p for p in pieces(answer) if any(not isinstance(part, ast.Expr) for part in parts(p))]
    asked = [p for p in programs if any(getattr(part, "name", "") == name for part in parts(p))]
    exact = [p for p in asked if re.search(rf"^\s+def {method}\b", p, flags=re.M)] if method else []
    return (exact or asked or programs or [""])[-1]


CORES = min(4, os.cpu_count() or 1)


def run_in_box(jobs, workers=min(2, CORES)):
    """Send jobs in, get one result per job back, in the same order."""
    if not jobs:
        return []
    subprocess.run(["docker", "build", "-q", "-t", BOX, "-f", "Dockerfile.box", "."], check=True, stdout=subprocess.DEVNULL)
    text = "\n".join(json.dumps(j) for j in jobs) + "\n"
    done = subprocess.run(LOCKED + [BOX, str(workers)], input=text, text=True, stdout=subprocess.PIPE, check=True)
    results = [json.loads(line) for line in done.stdout.splitlines()]
    assert [r["key"] for r in results] == [j["key"] for j in jobs], "the box lost some results"
    return results


def in_portions(jobs, workers, size=200):
    """The same, 200 programs at a time, so that you can see how far it is."""
    for start in range(0, len(jobs), size):
        yield from run_in_box(jobs[start:start + size], workers)
        print(f"  {min(start + size, len(jobs))} of {len(jobs)}", flush=True)


def outcome(marks, kinds):
    """Turn the letters into one word. 'silent bug' is not the final label: nobody has checked the test itself yet."""
    visible = [m for m, k in zip(marks, kinds) if k == "visible"]
    hidden = [m for m, k in zip(marks, kinds) if k == "hidden"]
    if any(m != "P" for m in visible):
        return "fails a visible test"
    if any(m in "WC" for m in hidden):
        return "silent bug"
    if any(m in "SM-" for m in hidden):
        return "only too slow or too big"
    return "right"


def job_for(key, task, program, luck=0):
    return dict(key=key, gifts=task["gifts"], setup=task["setup"], program=program, entry=task["entry"],
                checks=task["checks"], luck=luck)


def load(path):
    return [json.loads(line) for line in open(path, encoding="utf-8")]


def verdict(result, task, raw=False):
    """Our label ignores the forbidden tests. The raw label counts them like all other hidden tests, as the public file does."""
    kinds = ["hidden" if raw and k == "forbidden" else k for k, _ in task["checks"]]
    return outcome(result["marks"], kinds) if result["loads"] else "does not load"


def both(result, task):
    return verdict(result, task), verdict(result, task, raw=True)


DOUBTFUL = ("silent bug", "only too slow or too big")


def settle(first, repeats):
    """A doubtful label counts only if all repeats say the same. Each of the two labels looks only at itself."""
    return first if first not in DOUBTFUL else repeats.pop() if len(repeats) == 1 else "changes from run to run"


if __name__ == "__main__":
    run = sys.argv[1] if len(sys.argv) > 1 else "trial"
    tasks = {t["id"]: t for f in DATA.glob("tasks_*.jsonl") for t in load(f)}
    files = [DATA / f"answers_{run}_{name}.jsonl" for name in json.load(open("models.json"))]  # exactly this run, no similar name
    answers = [a for f in files if f.exists() for a in load(f)]
    jobs = []
    for i, a in enumerate(answers):
        a.update(program=pick_program(a["text"], tasks[a["id"]]["entry"]), tested="no program", raw="no program")
        if a["program"]:
            jobs.append(job_for(i, tasks[a["id"]], a["program"]))
    print(f"{len(answers)} answers, {len(jobs)} of them contain a program. Testing them now ...")
    for r in in_portions(jobs, workers=max(2, (os.cpu_count() or 4) - 2)):
        a = answers[r["key"]]
        a["tested"], a["raw"] = both(r, tasks[a["id"]])
        a.update(marks=r["marks"], error=r["error"], errors=r["why"][:3])
    # A silent bug, or a program that is "too slow", must say the same three times, alone, with three different shuffles.
    again = [i for i, a in enumerate(answers) if a["tested"] in DOUBTFUL or a["raw"] in DOUBTFUL]
    print(f"{len(again)} programs are silent bugs or too slow. Running each of them three more times, alone ...")
    votes = {i: set() for i in again}
    repeats = [job_for(i, tasks[answers[i]["id"]], answers[i]["program"], luck) for i in again for luck in (0, 1, 2)]
    for r in in_portions(repeats, workers=1):
        a = answers[r["key"]]
        a["marks"] = r["marks"]
        votes[r["key"]].add(both(r, tasks[a["id"]]))
    for i in again:
        for k, name in enumerate(("tested", "raw")):
            answers[i][name] = settle(answers[i][name], {v[k] for v in votes[i]})
    for a in answers:  # an answer that hit the length limit is its own group, whatever its half program does
        a["outcome"] = a["tested"] if a["finished"] else "not finished"
        a["raw"] = a["raw"] if a["finished"] else "not finished"
    out = DATA / f"results_{run}.jsonl"
    with open(out, "w", encoding="utf-8") as f:
        for a in answers:
            f.write(json.dumps(a) + "\n")
    print(f"wrote {out}")
