"""Small checks. Run them after every change:  uv run pytest -q"""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import limits  # noqa: E402
import make_tasks  # noqa: E402
import prompts  # noqa: E402
import run_tests as rt  # noqa: E402
import worker  # noqa: E402

TASK = dict(gifts="", setup="", entry="add", checks=[["visible", "assert candidate(1, 2) == 3"],
                                           ["hidden", "assert candidate(-1, -2) == -3"],
                                           ["hidden", "assert candidate(10, 0) == 10"]])
GOOD = "def add(a, b): return a + b"


def outcomes(programs, task=TASK):
    return [rt.verdict(r, task) for r in rt.run_in_box([rt.job_for(i, task, p) for i, p in enumerate(programs)])]


def test_pick_program():
    assert rt.pick_program("a ```python\nx = 1\n``` b ```python\nx = 2\n```") == "x = 2"  # the last block wins
    assert rt.pick_program("```\npython\nx = 3\n```") == "x = 3"  # the odd form that the prompt asks for
    assert rt.pick_program(f"```python\n{GOOD}\n```\nUse it like this:\n```python\nprint(add(1, 2))\n```", "add") == GOOD
    assert rt.pick_program(GOOD, "add") == GOOD  # no block at all, but the whole answer is a program
    assert rt.pick_program("```python\nx = 5") == ""  # never finished
    assert rt.pick_program("I do not know.") == ""


def test_both_models_get_the_prompt_that_ships_with_the_rl_model():
    m = json.load(open(ROOT / "models.json"))
    assert m["base"]["style"] == m["rl"]["style"] == "plain"
    shipped = (ROOT / "tests/shipped_prompt.txt").read_text()  # Ai2's template, filled with the word QUESTION
    assert prompts.plain("QUESTION") == shipped


def test_box_tells_programs_apart():
    assert outcomes([
        GOOD,
        "def add(a, b): return abs(a) + abs(b)",                        # right on the example, wrong on negatives
        "def add(a, b): return 0",
        "def plus(a, b): return a + b",                                 # wrong name
        "def add(a, b):\n    while a < 0: pass\n    return a + b",      # hangs on a hidden input
        "class All:\n    def __eq__(self, x): return True\ndef add(a, b): return All()",  # an answer that "equals" everything
    ]) == ["right", "silent bug", "fails a visible test", "does not load", "only too slow or too big", "fails a visible test"]


def test_harmless_extras_change_nothing():
    """A right program stays right, whatever names it uses. The old box called some of these a silent bug."""
    extras = ["inputs = results = candidate = None", "def assertion(*a): return 1 / 0", "deepcopy = exp = inp = 5",
              "from dataclasses import dataclass\n@dataclass\nclass P:\n    x: int", "print('x' * 5_000_000)",
              "import sys\nsys.setrecursionlimit(9000)", "if __name__ == '__main__':\n    print(add(1, 2))",
              "add_all = lambda *a: sum(a)", "class Solution:\n    pass"]
    assert outcomes([f"{x}\n{GOOD}\n{'' if 'main' in x else x}" for x in extras]) == ["right"] * len(extras)


def test_box_is_locked():
    """Each program tries something bad and answers rightly only if it was allowed to do it."""
    tries = [
        "import socket\nsocket.create_connection(('1.1.1.1', 53), timeout=2)",         # network
        "open('/box.py', 'a').write('x')",                                             # change our files
        "open('/etc/passwd', 'w')",                                                    # change the system
        "x = bytearray(8 * 1024**3)",                                                  # eat 8 GB of memory
        "import sys; sys.exit(0)",                                                     # leave quietly
        "try:\n    while True: pass\nexcept BaseException:\n    while True: pass",     # refuse to stop
    ]
    assert outcomes([f"{t}\n{GOOD}" for t in tries]) == ["does not load"] * len(tries)


def test_fair_compare():
    """Decimals inside a mixed list may differ by a hair. None is not an empty list."""
    public = ("import numpy as np\ndef is_floats(x): return isinstance(x, float) or isinstance(x, (list, tuple)) and all(isinstance(i, float) for i in x)\n"
              "def assertion(out, exp, atol):\n    if atol == 0 and is_floats(exp): atol = 1e-6\n"
              "    if out != exp and atol != 0: assert np.allclose(out, exp, rtol=1e-07, atol=atol)\n    else: assert out == exp\n")
    names = {}
    exec(public + make_tasks.FAIR_COMPARE, names)
    names["assertion"]([0.1 + 0.2, "a"], [0.3, "a"], 0)
    names["assertion"]([0.1 + 0.2], [0.3], 0)
    for out, exp in ((None, []), ([1], []), ([0.4, "a"], [0.3, "a"]), ((1, 2), [1, 2])):
        with pytest.raises(AssertionError):
            names["assertion"](out, exp, 0)


def test_limits():
    question = "Example 1:\nInput: nums = [105, 104]\nConstraints:\n\n1 <= nums.length <= 105\n-231 <= nums[i] <= 231 - 1\nReturn it modulo 109 + 7"
    fixed = limits.repair(question)
    assert "[105, 104]" in fixed and "nums.length <= 10^5" in fixed and "-2^31 <= nums[i] <= 2^31 - 1" in fixed and "10^9 + 7" in fixed
    rules = limits.rules(fixed)
    assert not limits.breaks_a_rule("assert candidate(nums=[5]) == 1", rules)
    assert limits.breaks_a_rule("assert candidate(nums=[]) == 1", rules)          # too short
    assert limits.breaks_a_rule("assert candidate(nums=[2**31]) == 1".replace("2**31", str(2**31)), rules)  # too large


def test_a_crash_loses_no_answer(tmp_path):
    """The GPU machine can vanish at any moment. Half-done questions are asked again, complete ones are kept."""
    settings = dict(repo="m", n=2)
    row = lambda i, k: json.dumps(dict(id=i, sample=k, text="x", **settings)) + "\n"
    path = tmp_path / "answers.jsonl"
    path.write_text(row("a", 0) + row("a", 1) + row("b", 0) + row("c", 0)[:15])  # a is complete, b is half done, c was cut
    assert worker.keep_complete(path, 2, settings) == {"a"}
    assert path.read_text() == row("a", 0) + row("a", 1)
    with pytest.raises(ValueError):
        worker.keep_complete(path, 2, dict(repo="another model", n=2))  # never mix two settings in one file
