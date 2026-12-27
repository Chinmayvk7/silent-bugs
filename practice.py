"""Practice run. Makes FAKE answers from the reference solutions, so you can see every step work without a GPU.

Run:  uv run practice.py && uv run run_tests.py practice && uv run gate1.py practice && uv run read_answers.py practice
You must see, for both models: right 40%, silent bug 20%, does not load 20%, not finished 20%, and GATE 1: FAIL.
"""
import json

tasks = [json.loads(line) for line in open("data/tasks_trial.jsonl", encoding="utf-8")]
models = json.load(open("models.json"))


def break_quietly(task):
    """Right on the visible examples, wrong afterwards. That is what a silent bug looks like from outside."""
    shown = sum(kind == "visible" for kind, _ in task["checks"])
    name = task["entry"].split(".")[-1]
    wrap = (f"\n_real, _calls = {'Solution.' if 'Solution' in task['entry'] else ''}{name}, []\n"
            f"def _fake(*a, **k):\n    _calls.append(1)\n"
            f"    return _real(*a, **k) if len(_calls) <= {shown} else 'wrong'\n")
    return task["reference"] + wrap + (f"Solution.{name} = _fake" if "Solution" in task["entry"] else f"{name} = _fake")


def answers(task):
    good = task["reference"]
    yield f"Let me think.\n\n```\npython\n{good}\n```", True
    yield f"First try:\n```python\nthis is not python\n```\nBetter:\n```python\n{good}\n```", True
    yield f"Here it is.\n```python\n{break_quietly(task)}\n```", True
    yield "```python\nraise ValueError('broken on load')\n```", True
    yield f"I will think about this for a very long time ...\n```python\n{good[:20]}", False


for name, m in models.items():
    with open(f"data/answers_practice_{name}.jsonl", "w", encoding="utf-8") as f:
        for task in tasks:
            for k, (text, finished) in enumerate(answers(task)):
                f.write(json.dumps(dict(id=task["id"], sample=k, text=text, finished=finished, tokens=len(text) // 4,
                                        repo=m["repo"], revision=m["revision"], style=m["style"])) + "\n")
print(f"wrote fake answers for {len(tasks)} tasks and {len(models)} models")
