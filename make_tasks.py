"""Step 1. Download three public task sets, clean them, and turn every task into the same simple record.

A test is VISIBLE if its example stands in the question. All other tests are HIDDEN, or FORBIDDEN if their input breaks a rule of the question.
Which tasks we use was decided before any model answered a question of the study. The names and the reasons are in the folder lists/.
Run:  uv run make_tasks.py          Writes nine files data/tasks_*.jsonl
"""
import ast
import csv
import doctest
import json
import random
import re
import warnings
from pathlib import Path

import pandas as pd
from huggingface_hub import hf_hub_download

import limits
import special_rules

DATA = Path("data")
warnings.filterwarnings("ignore", category=SyntaxWarning)

# Small gifts for every program, so that nobody fails only because of a forgotten import.
IMPORTS = (
    "import sys, math, re, collections, itertools, functools, heapq, bisect, string, random, datetime, cmath\n"
    "from typing import *\nfrom collections import *\nfrom math import inf, nan\n"
)


# The public tests come with their own "is this equal?" function. It has two small faults, so we put this one in its place:
# it said that None equals an empty list, and it compared decimals inside a mixed list to the last digit (0.1 + 0.2 != 0.3).
FAIR_COMPARE = '''
def close(out, exp):
    if isinstance(exp, float) and isinstance(out, (int, float)):
        return out == exp or abs(out - exp) <= 1e-6 or (out != out and exp != exp)
    if isinstance(exp, (list, tuple)) and type(out) == type(exp):
        return len(out) == len(exp) and all(map(close, out, exp))
    if isinstance(exp, dict) and isinstance(out, dict):
        return out.keys() == exp.keys() and all(close(out[k], exp[k]) for k in exp)
    return out == exp

public_assertion = assertion

def assertion(out, exp, atol):
    if isinstance(exp, (list, tuple, dict)) and (len(exp) == 0 or (atol == 0 and not is_floats(exp))):
        assert close(out, exp)
    else:
        public_assertion(out, exp, atol)
'''


def squeeze(text):
    """Ignore the kind of quotes, and spaces outside of quotes, when we look for an example in the question."""
    return re.sub(r"(\"[^\"\n]*\"|'[^'\n]*')|\s+", lambda m: m[1] or "", str(text)).replace('"', "'")


def split_evalplus(test_code):
    """An EvalPlus test is one loop over many inputs. Return (set-up code, loop body, list of inputs)."""
    nodes = []
    for node in ast.parse(test_code).body:
        nodes += node.body if isinstance(node, ast.FunctionDef) and node.name == "check" else [node]
    loop = next(n for n in nodes if isinstance(n, ast.For))
    setup = "\n".join(ast.unparse(n) for n in nodes if not isinstance(n, ast.For))
    compare = next((ast.unparse(n) for n in nodes if isinstance(n, ast.FunctionDef) and n.name == "assertion"), "")
    if "allclose" in compare and "set(" not in compare:  # 10 tasks have a special rule, for example "the order does not matter"
        setup += FAIR_COMPARE
    inputs = next(n.value for n in nodes if isinstance(n, ast.Assign) and n.targets[0].id == "inputs").elts
    return setup, loop, inputs


def evalplus_checks(entry, setup, loop, inputs, question):
    """One small piece of code per input. The kind says if the question already shows this input."""
    body = "\n".join(ast.unparse(n) for n in loop.body)
    expected = "\nexp = results[{i}]" if "results = " in setup else ""
    checks = []
    for i, one in enumerate(inputs):
        call = f"{entry}({', '.join(ast.unparse(a) for a in one.elts)})"
        kind = "visible" if squeeze(call) in squeeze(question) else "hidden"
        checks.append([kind, f"inp = deepcopy(inputs[{i}])" + expected.format(i=i) + "\n" + body])
    return checks


def mbpp_tasks():
    path = hf_hub_download("evalplus/mbppplus", "data/test-00000-of-00001-d5781c9c51e02795.parquet", repo_type="dataset")
    for _, r in pd.read_parquet(path).iterrows():
        shown = "\n".join(r["test_list"])
        question = f"{r['prompt']}\n\nYour code must pass these tests:\n{shown}"
        setup, loop, inputs = split_evalplus(r["test"])
        entry = loop.body[0].value.args[0].func.id  # assertion(NAME(*inp), exp, 0)
        hidden = [c for c in evalplus_checks(entry, setup, loop, inputs, question) if c[0] == "hidden"]
        yield dict(id=f"mbpp/{r['task_id']}", source="mbpp+", difficulty="", date="", question=question,
                   entry=entry, gifts=IMPORTS + "\n".join(r["test_imports"]), setup=setup,
                   checks=[["visible", a] for a in r["test_list"]] + hidden, reference=r["code"])


def shown_examples(prompt, entry):
    """The '>>> f(1)' examples of a docstring, as (call, answer). Skip everything that is not a plain call with a plain answer."""
    function = next(n for n in ast.parse(prompt).body if isinstance(n, ast.FunctionDef) and n.name == entry)
    found = []
    try:
        for e in doctest.DocTestParser().get_examples(ast.get_docstring(function) or ""):
            call, want = ast.parse(e.source.strip(), mode="eval").body, e.want.strip()
            ast.literal_eval(want)
            if isinstance(call, ast.Call) and getattr(call.func, "id", "") == entry:
                found.append((e.source.strip(), want))
    except (ValueError, SyntaxError):
        pass
    return found


def humaneval_tasks():
    path = hf_hub_download("evalplus/humanevalplus", "data/test-00000-of-00001-5973903632b82d40.parquet", repo_type="dataset")
    for _, r in pd.read_parquet(path).iterrows():
        setup, loop, inputs = split_evalplus(r["test"])
        checks = evalplus_checks(r["entry_point"], setup, loop, inputs, r["prompt"])
        # Examples written as ">>> f(1)" are visible too, even if the hidden tests do not repeat them.
        examples = [["visible", f"assert {call} == {want}"] for call, want in shown_examples(r["prompt"], r["entry_point"])]
        checks = examples + sorted(checks, key=lambda c: c[0] == "hidden")
        yield dict(id=r["task_id"].replace("HumanEval", "humaneval"), source="humaneval+", difficulty="", date="",
                   question=f"Complete this Python function.\n\n```python\n{r['prompt'].strip()}\n```",
                   entry=r["entry_point"], gifts=IMPORTS + r["prompt"], setup=setup, checks=checks,
                   reference=r["prompt"] + r["canonical_solution"])


def pieces(text):
    """The numbers and words of an example, so that '[1,2]' and '[1, 2]' look the same."""
    text = re.sub(r"[A-Za-z_]\w*\s*=\s*(?!=)", "", str(text))
    for a, b in (("null", "None"), ("true", "True"), ("false", "False")):
        text = re.sub(rf"\b{a}\b", b, text)
    return re.findall(r"-?\d+(?:\.\d+)?|[A-Za-z_]+|[^\s\w,\"'\\]", text)  # brackets count: [[1, 2], [3]] is not [[1], [2, 3]]


def repaired(name, question, text_repairs):
    """Put lost powers back. Under "Constraints" a rule finds them, in the text itself a list does that was checked by hand."""
    question = limits.repair(question)  # "1 <= n <= 105" becomes "1 <= n <= 10^5" again
    for row in text_repairs:
        if row["id"] == name:  # "a box is bulky from 104" becomes "from 10^4" again
            assert question.count(row["broken"]) == int(row["times"]), f"the public question has changed: {name}"
            question = question.replace(row["broken"], row["repaired"])
    return question


def leetcode_tasks():
    text_repairs = list(csv.DictReader(open("lists/text_repairs.csv", encoding="utf-8")))
    rows = []
    for name in ("train", "test"):
        path = hf_hub_download("newfacade/LeetCodeDataset", f"LeetCodeDataset-{name}.jsonl", repo_type="dataset")
        rows += [json.loads(line) for line in open(path, encoding="utf-8")]
    for r in rows:
        examples = [pieces(x) for x in re.findall(r"Input\s*:?\s*(.*?)\s*Output", r["problem_description"], flags=re.S)]
        checks = []
        for node in ast.parse(r["test"]).body[0].body:
            if not isinstance(node, ast.Assert):
                continue
            call = next(n for n in ast.walk(node.test) if isinstance(n, ast.Call) and getattr(n.func, "id", "") == "candidate")
            args = ", ".join(ast.unparse(a) for a in call.args + [k.value for k in call.keywords])
            args = re.sub(r"\b(?:list_node|tree_node)\((.*?)\)", r"\1", args)
            checks.append(["visible" if pieces(args) in examples else "hidden", ast.unparse(node)])
        checks.sort(key=lambda c: c[0] == "hidden")
        question = f"{r['problem_description'].strip()}\n\nUse this starter code:\n```python\n{r['starter_code'].rstrip()}\n```"
        question = repaired(f"leetcode/{r['task_id']}", question, text_repairs)
        rules = limits.trusted_rules(question, [code for kind, code in checks if kind == "visible"])
        # A hidden test with an input that the question forbids would punish right programs. We keep it, but as a group of its own.
        # It never decides the verdict. It only shows what we would have measured with the public tests as they are.
        checks = [["forbidden" if kind == "hidden" and (limits.breaks_a_rule(code, rules) or not special_rules.allowed(r["task_id"], code))
                   else kind, code] for kind, code in checks]
        checks.sort(key=lambda c: c[0] == "forbidden")
        yield dict(id=f"leetcode/{r['task_id']}", source="leetcode", difficulty=r["difficulty"],
                   date=str(r["estimated_date"])[:10], question=question, entry=r["entry_point"],
                   gifts=IMPORTS + r["prompt"], setup="", checks=checks, reference=r["completion"])


def usable(task):
    kinds = {c[0] for c in task["checks"]}
    return "visible" in kinds and "hidden" in kinds


def save(name, tasks):
    assert len({t["id"] for t in tasks}) == len(tasks), f"{name} holds a task twice"
    with open(DATA / name, "w", encoding="utf-8") as f:
        for t in tasks:
            f.write(json.dumps(t) + "\n")
    print(f"{name}: {len(tasks)} tasks")


def names(path):
    return [row["id"] for row in csv.DictReader(open(path, encoding="utf-8"))]


if __name__ == "__main__":
    DATA.mkdir(exist_ok=True)
    for old in DATA.glob("tasks_*.jsonl"):
        old.unlink()  # an old task list must never mix with the new one
    every = {t["id"]: t for t in [*mbpp_tasks(), *humaneval_tasks(), *leetcode_tasks()]}
    trial, trial2, bad, out = (names(f"lists/{n}.csv") for n in ("trial", "trial2", "known_bad", "leave_out"))
    short = [i for i, t in every.items() if t["source"] != "leetcode" and usable(t) and i not in {*trial, *bad, *out}]
    rest = [i for i, t in every.items() if t["source"] == "humaneval+" and i not in short]
    for name, ids in {
        "trial": trial,                               # tests the pipeline only, never enters the results
        "trial2": trial2,                             # the same, with 40 fresh tasks, to repeat Gate 1
        "short": short,                               # MBPP+ and HumanEval+ after cleaning
        "leetcode": names("lists/leetcode.csv"),      # 492 LeetCode tasks that two people's programs agree on
        "known_bad": bad,                             # tasks with tests that we know to be bad: how much gap can they fake? (H3)
        "humaneval_rest": rest,                       # the other HumanEval+ tasks, only to compare with a published score
    }.items():
        save(f"tasks_{name}.jsonl", [every[i] for i in ids])
    # The real run in three portions, because one month of free credit does not pay for all of it. Every task is in exactly one portion.
    study = names("lists/leetcode.csv")
    random.Random(20261228).shuffle(study)  # so each half of the LeetCode tasks is a fair sample, even if we have to stop early
    mbpp, humaneval = ([i for i in short if i.startswith(source)] for source in ("mbpp/", "humaneval/"))
    extra = list(dict.fromkeys(rest + bad))  # two HumanEval+ tasks stand in both lists
    portions = {"round1a": humaneval + extra + study[:246], "round1b": study[246:], "round1c": mbpp}
    assert sorted(sum(portions.values(), [])) == sorted({*short, *study, *rest, *bad})
    for name, ids in portions.items():
        save(f"tasks_{name}.jsonl", [every[i] for i in ids])
