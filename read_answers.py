"""Step 5. Make a page with 5 answers from every pile and every model, to read yourself.

Run: uv run read_answers.py trial        Then: explorer.exe "$(wslpath -w data/read_trial.html)"
"""
import ast
import html
import json
import random
import re
import sys
from pathlib import Path

PER_PILE = 5
PILES = {  # pile -> the one thing to look at
    "right": "Is the program that we test really the final answer of the model?",
    "silent bug": "Look at the failing test. Is the expected answer what the question asks for?",
    "fails a visible test": "Did we test the right part of the answer, or did we pick the wrong block?",
    "does not load": "Read the error. Is it the model's fault or ours?",
    "no program": "Is there really no program in the full answer?",
    "not finished": "Does it repeat itself, or was it only cut off?",
    "only too slow or too big": "Is there a loop that never ends, or is the test simply huge?",
    "changes from run to run": "Does it use random numbers or the order of a set?",
}


def failing_test(task, marks):
    """The first test that goes wrong, in words that a person can read."""
    i = next((i for i, m in enumerate(marks) if m != "P"), None)
    if i is None:
        return "all tests passed" if marks else "never ran"
    kind, code = task["checks"][i]
    number = re.search(r"inputs\[(\d+)\]", code)
    if number:  # MBPP+ and HumanEval+ keep all inputs in one long list
        lists = {n.targets[0].id: n.value for n in ast.parse(task["setup"]).body
                 if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)}
        at = lambda name: ast.unparse(lists[name].elts[int(number[1])]) if name in lists else "(the reference program computes it)"
        code = f"input: {at('inputs')}\nexpected answer: {at('results')}"
    return f"{kind} test number {i + 1}\n{code[:1500]}"


def box(title, text, is_open=False):
    return f"<details{' open' if is_open else ''}><summary>{title}</summary><pre>{html.escape(text)}</pre></details>"


if __name__ == "__main__":
    run = sys.argv[1] if len(sys.argv) > 1 else "trial"
    rows = [json.loads(line) for line in open(f"data/results_{run}.jsonl", encoding="utf-8")]
    wanted = {r["id"] for r in rows}
    tasks = {t["id"]: t for f in Path("data").glob("tasks_*.jsonl") for t in map(json.loads, open(f, encoding="utf-8")) if t["id"] in wanted}
    rng = random.Random(7)
    page = ["<!doctype html><meta charset='utf-8'><title>Read the answers</title><style>"
            "body{font:16px/1.5 system-ui;max-width:900px;margin:2rem auto;padding:0 1rem;color:#1a1a1a;background:#fff}"
            "pre{white-space:pre-wrap;background:#f4f4f2;padding:.8rem;border-radius:6px;font-size:14px}"
            "summary{cursor:pointer;font-weight:600;margin:.4rem 0}h2{margin-top:3rem;border-top:3px solid #ccc;padding-top:1rem}"
            "h3{margin-top:2rem}</style><h1>Read the answers</h1><p>You do not have to judge the code. For every pile there is one "
            "question. Write one line in LOG.md when something looks wrong with OUR pipeline.</p>"]
    count = 0
    for pile, question in PILES.items():
        picked = []
        for repo in sorted({r["repo"] for r in rows}):  # the same number from every model
            mine = [r for r in rows if r["repo"] == repo and r["outcome"] == pile]
            picked += rng.sample(mine, min(PER_PILE, len(mine)))
        if not picked:
            continue
        rng.shuffle(picked)
        page.append(f"<h2>{pile} ({len(picked)})</h2><p>{question}</p>")
        for r in picked:
            count += 1
            task = tasks[r["id"]]
            page += [f"<h3>{count}. {r['id']}</h3>", box("Question", task["question"]),
                     box("Program that we test", r["program"] or "(none found)", True),
                     box("First test that goes wrong", f"{failing_test(task, r.get('marks', ''))}\n{r.get('error', '')}", pile != "right"),
                     box("Full answer", r["text"]),
                     box("Which model", f"{r['repo']}   finished: {r['finished']}   tokens: {r['tokens']}")]
    out = f"data/read_{run}.html"
    open(out, "w", encoding="utf-8").write("\n".join(page))
    print(f"wrote {out} with {count} answers")
