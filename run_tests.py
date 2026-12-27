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
from pathlib import Path

DATA = Path("data")
BOX = "silent-bugs-box"
LOCKED = ["docker", "run", "--rm", "-i",
          "--network", "none",              # it cannot send or fetch anything
          "--read-only", "--tmpfs", "/tmp:size=64m",   # it cannot change files, except in a small throwaway folder
          "--memory", "6g", "--cpus", str(min(4, os.cpu_count() or 1)), "--pids-limit", "256",  # nor eat the whole laptop
          "--cap-drop", "ALL", "--security-opt", "no-new-privileges"]


def code_blocks(answer):
    """All finished code blocks, in order."""
    # The prompt shows a block with the word "python" on its own line, so drop that word wherever it stands
    return [re.sub(r"\A\s*(python3?|py)?[ \t]*\n", "", b, flags=re.I).rstrip()
            for b in re.findall(r"```(.*?)```", answer, flags=re.S)]


def pick_program(answer, entry=""):
    """The last finished block that defines the asked function. If no block does: the last one.
    If there is no block at all: the whole answer, if it is Python. The same rule for both models."""
    blocks, name = code_blocks(answer), entry.split("(")[0]
    asked = [b for b in blocks if name and parses(b) and re.search(rf"^(def|class)\s+{name}\b", b, flags=re.M)]
    return (asked or blocks or [answer if parses(answer) else ""])[-1]


def parses(program):
    try:
        ast.parse(program)
        return bool(program.strip())
    except (SyntaxError, ValueError):
        return False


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
    """Turn the letters into one word. 'silent bug' is a RAW label: nobody has checked the test itself yet."""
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


def verdict(result, task):
    kinds = [k for k, _ in task["checks"]]
    return outcome(result["marks"], kinds) if result["loads"] else "does not load"


DOUBTFUL = ("silent bug", "only too slow or too big")

if __name__ == "__main__":
    run = sys.argv[1] if len(sys.argv) > 1 else "trial"
    tasks = {t["id"]: t for f in DATA.glob("tasks_*.jsonl") for t in load(f)}
    files = [DATA / f"answers_{run}_{name}.jsonl" for name in json.load(open("models.json"))]  # exactly this run, no similar name
    answers = [a for f in files if f.exists() for a in load(f)]
    jobs = []
    for i, a in enumerate(answers):
        a.update(program=pick_program(a["text"], tasks[a["id"]]["entry"]), tested="no program")
        if parses(a["program"]):
            jobs.append(job_for(i, tasks[a["id"]], a["program"]))
    print(f"{len(answers)} answers, {len(jobs)} of them contain a program that parses. Testing them now ...")
    for r in in_portions(jobs, workers=max(2, (os.cpu_count() or 4) - 2)):
        a = answers[r["key"]]
        a.update(marks=r["marks"], error=r["error"], errors=r["why"][:3], tested=verdict(r, tasks[a["id"]]))
    # A silent bug, or a program that is "too slow", must say the same three times, alone, with three different shuffles.
    again = [i for i, a in enumerate(answers) if a["tested"] in DOUBTFUL]
    print(f"{len(again)} programs are silent bugs or too slow. Running each of them three more times, alone ...")
    votes = {i: set() for i in again}
    repeats = [job_for(i, tasks[answers[i]["id"]], answers[i]["program"], luck) for i in again for luck in (0, 1, 2)]
    for r in in_portions(repeats, workers=1):
        a = answers[r["key"]]
        a["marks"] = r["marks"]
        votes[r["key"]].add(verdict(r, tasks[a["id"]]))
    for i in again:
        answers[i]["tested"] = votes[i].pop() if len(votes[i]) == 1 else "changes from run to run"
    for a in answers:  # an answer that hit the length limit is its own group, whatever its half program does
        a["outcome"] = a["tested"] if a["finished"] else "not finished"
    out = DATA / f"results_{run}.jsonl"
    with open(out, "w", encoding="utf-8") as f:
        for a in answers:
            f.write(json.dumps(a) + "\n")
    print(f"wrote {out}")
