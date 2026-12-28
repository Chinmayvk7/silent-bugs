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
import special_rules  # noqa: E402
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
    assert rt.pick_program("I do not know.") == ""
    assert rt.pick_program(f"```python\ndef add(a, b): return 0\n```\nWait, that is wrong.\n```python\n{GOOD}\n```", "add") == GOOD  # not the draft


@pytest.mark.parametrize("answer", [
    f"The code goes between ``` marks.\n```python\n{GOOD}\n```",   # a mark that opens nothing. The old rule then read all the gaps instead of the blocks
    f"python\nCODE\n{GOOD}\n```",                                # the first mark is missing, and words of our prompt are copied
    f"```\npython\nCODE\n{GOOD}\n```",                           # CODE, the empty place in our prompt, was left in
    f"```python\n{GOOD}",                                         # the last mark is missing. Cut answers are found by their length, not here
    f"I am done.</think>\n{GOOD}",                                # no mark at all, only the end of the thinking
    "1. Write it:\n   ```python\n   def add(a, b): return a + b\n   ```",  # a block inside a list, moved to the right
], ids=["stray mark", "no first mark", "CODE left in", "no last mark", "after thinking", "moved to the right"])
def test_pick_program_in_untidy_answers(answer):
    """Seen in the first trial (Dec 27) or in public answers of the same base model. The old rule lost a complete program each time."""
    assert rt.pick_program(answer, "add") == GOOD


def test_pick_program_when_the_model_goes_on_with_another_question():
    """Every LeetCode program is a class with the name Solution. Only the asked method tells which one is ours."""
    ours, other = (f"class Solution:\n    def {name}(self, x):\n        return x" for name in ("asked", "other"))
    answer = f"```python\n{ours}\n```\nNext question ...\n```python\n{other}\n```"
    assert rt.pick_program(answer, "Solution().asked") == ours
    assert rt.pick_program(answer, "Solution().other") == rt.pick_program(answer, "Solution().missing") == other


def test_only_a_shown_example_is_visible():
    shown = make_tasks.pieces("matrix = [[1,2,3],[4,5,6]], root = [1,null,2]")
    assert make_tasks.pieces("[[1, 2, 3], [4, 5, 6]], [1, None, 2]") == shown
    assert make_tasks.pieces("[[1, 2], [3, 4], [5, 6]], [1, None, 2]") != shown  # the same numbers in another shape
    question = make_tasks.squeeze('fix("a  b") gives "a-b", and join([1,  2]) gives 12')
    assert make_tasks.squeeze("fix('a  b')") in question and make_tasks.squeeze("join([1, 2])") in question
    assert make_tasks.squeeze("fix('a b')") not in question  # the spaces are the point of that question


def test_lists_and_rules_belong_together():
    """Every rule in words stands in the question of a task that we use, and each list names a task only once."""
    lists = {n: make_tasks.names(ROOT / f"lists/{n}.csv") for n in ("trial", "trial2", "leetcode", "known_bad", "leave_out")}
    for name, ids in lists.items():
        assert len(ids) == len(set(ids)), name
    study = set(lists["leetcode"])
    assert not study & {*lists["trial"], *lists["trial2"], *lists["leave_out"]} and not {*lists["trial"]} & {*lists["trial2"]}
    assert not {*lists["known_bad"]} & {*study, *lists["trial"], *lists["trial2"], *lists["leave_out"]}
    assert {f"leetcode/{task}" for task in special_rules.RULES} <= {*study, *lists["trial"], *lists["trial2"], *lists["known_bad"]}


def test_special_rules():
    ok = lambda task, call: special_rules.allowed(task, f"assert candidate({call}) == 1")
    assert ok("single-number", "nums=[2, 1, 2]") and not ok("single-number", "nums=[1, 1, 2, 2]")
    assert ok("second-minimum-node-in-a-binary-tree", "root=tree_node([2, 2, 5, None, None, 5, 7])")
    assert not ok("second-minimum-node-in-a-binary-tree", "root=tree_node([1, 2, 3])") and not ok("second-minimum-node-in-a-binary-tree", "root=tree_node([2, 2])")
    assert ok("binary-tree-upside-down", "root=tree_node([1, 2, 3, 4, 5])") and not ok("binary-tree-upside-down", "root=tree_node([1, None, 3])")
    assert ok("the-time-when-the-network-becomes-idle", "edges=[[0, 1], [2, 1]], patience=[0, 2, 1]")
    assert not ok("the-time-when-the-network-becomes-idle", "edges=[[0, 1], [2, 3]], patience=[0, 2, 1, 1]")
    assert ok("snakes-and-ladders", "board=[[-1, -1], [-1, 3]]") and not ok("snakes-and-ladders", "board=[[1, -1], [-1, 3]]")  # 4 is the last square
    assert ok("count-mentions-per-user", "numberOfUsers=2, events=[['OFFLINE', '10', '0'], ['OFFLINE', '70', '0'], ['OFFLINE', '71', '1']]")
    assert not ok("count-mentions-per-user", "numberOfUsers=2, events=[['OFFLINE', '10', '0'], ['OFFLINE', '69', '0']]")
    assert ok("replace-elements-in-an-array", "nums=[1, 2], operations=[[1, 3], [3, 1]]") and not ok("replace-elements-in-an-array", "nums=[1, 2], operations=[[1, 2]]")
    assert ok("a-task-without-such-a-rule", "x=1")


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


def test_forbidden_tests_change_only_the_raw_label():
    """A test with an input that the question forbids never decides our label. The raw label shows what it would have done."""
    task = dict(TASK, checks=TASK["checks"] + [["forbidden", "assert candidate(None, 1) == 0"]])  # the question says: two numbers
    programs = [GOOD, "def add(a, b): return (a or 0) + b if a else 0 if a is None else b", "def add(a, b): return abs(a) + abs(b)", "def add(a, b): return 0"]
    results = rt.run_in_box([rt.job_for(i, task, p) for i, p in enumerate(programs)])
    assert [rt.both(r, task) for r in results] == [("right", "silent bug"), ("right", "right"), ("silent bug", "silent bug"),
                                                   ("fails a visible test", "fails a visible test")]
    assert outcomes(programs) == [ours for ours, raw in (rt.both(r, task) for r in results)]  # the same as without the forbidden test
    assert rt.settle("right", {"right", "only too slow or too big"}) == "right"  # repeated only because the raw label was doubtful
    assert rt.settle("silent bug", {"silent bug"}) == "silent bug" and rt.settle("silent bug", {"silent bug", "right"}) == "changes from run to run"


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


def broken(constraints, call, text="", starter=""):
    """Which lines does this test break? `starter` names the inputs with their types, as in LeetCode's starter code."""
    question = f"{text}\nExample 1:\nConstraints:\n\n{constraints}\n\nUse this starter code:\ndef f(self, {starter}) -> int:"
    return [line for line, _ in limits.breaks_a_rule(f"assert candidate({call}) == 1", limits.rules(question))]


@pytest.mark.parametrize("constraints, starter, good, bad", [
    # equal lengths
    ("n == a.length == b.length", "a: List[int], b: List[int]", "a=[1, 2], b=[3, 4]", "a=[1, 2], b=[3]"),
    ("m == grid.length\nn == grid[i].length\n1 <= m * n <= 4", "grid: List[List[int]]", "grid=[[1, 2], [3, 4]]", "grid=[[1, 2], [3]]"),
    ("edges.length == n - 1\nnums.length == n", "edges: List[List[int]], nums: List[int]", "edges=[[0, 1]], nums=[5, 6]", "edges=[[0, 1]], nums=[5, 6, 7]"),
    # limits that depend on the input
    ("1 <= k <= nums.length", "nums: List[int], k: int", "nums=[1, 2], k=2", "nums=[1, 2], k=3"),
    ("m == grid.length\nn == grid[i].length\n1 <= m * n <= 4", "grid: List[List[int]]", "grid=[[1, 2], [3, 4]]", "grid=[[1, 2, 3], [4, 5, 6]]"),
    ("0 <= x, y < n", "n: int, x: int, y: int", "n=2, x=0, y=1", "n=2, x=0, y=2"),
    ("max(plants[i]) <= capacity <= 10^9", "plants: List[int], capacity: int", "plants=[1, 5], capacity=5", "plants=[1, 6], capacity=5"),
    # letters
    ("s consists of lowercase English letters.", "s: str", "s='abc'", "s='aBc'"),
    ("s consists of only lowercase English letters and digits.", "s: str", "s='a1'", "s='a 1'"),
    ("s[i] is either '0' or '1'.", "s: str", "s='0110'", "s='012'"),
    ("s[i] is a digit from '1' to '9'.", "s: str", "s='19'", "s='109'"),
    ("c[i] is either -2, -1, or an integer in the range [1, 9].", "c: List[int]", "c=[-2, 9]", "c=[0]"),
    ("p contains only lowercase English letters and exactly one '*'", "p: str", "p='a*b'", "p='a*b*'"),
    ("num does not contain any leading zeros.", "num: str", "num='0'", "num='01'"),
    # unique, sorted, even, the same letters
    ("All the values of nums are unique.", "nums: List[int]", "nums=[2, 1]", "nums=[2, 1, 2]"),
    ("All queries[i] are unique.", "queries: List[List[int]]", "queries=[[1, 1], [1, 2]]", "queries=[[1, 2], [1, 2]]"),
    ("points consists of distinct coordinates.", "points: List[List[int]]", "points=[[1, 1], [1, 2]]", "points=[[1, 2], [1, 2]]"),
    ("There are no repeated edges.", "edges: List[List[int]]", "edges=[[0, 1], [0, 2]]", "edges=[[0, 1], [0, 1]]"),
    ("Both a and b are sorted in non-decreasing order.", "a: List[int], b: List[int]", "a=[1, 1], b=[2]", "a=[1, 1], b=[2, 1]"),
    ("arr.length is even.", "arr: List[int]", "arr=[1, 2]", "arr=[1]"),
    ("n == a.length\nn is a multiple of 4.", "a: List[int]", "a=[1, 2, 3, 4]", "a=[1, 2, 3]"),
    ("t is a permutation of s.", "s: str, t: str", "s='ab', t='ba'", "s='ab', t='bb'"),
    # trees, the kind of number, and a place that needs a neighbour
    ("The number of nodes in the tree is in the range [1, 2].", "root: Optional[TreeNode]", "root=tree_node([1, None, 2])", "root=tree_node([])"),
    ("The number of nodes in the tree is n.\n2 <= n <= 9", "root: Optional[TreeNode]", "root=tree_node([1, 2])", "root=tree_node([1])"),
    ("-5 <= Node.val <= 5", "root: Optional[TreeNode]", "root=tree_node([5, None, None, 9])", "root=tree_node([1, None, 9])"),  # that first 9 has no parent
    ("All the values in the tree are unique.", "root: Optional[TreeNode]", "root=tree_node([1, 2, 3])", "root=tree_node([1, 2, 2])"),
    ("1 <= nums.length <= 9", "nums: List[int]", "nums=[1, 2]", "nums=[1, 2.5]"),
    ("t[i] < t[i+1]", "t: List[int]", "t=[1, 2]", "t=[2, 1]"),
])
def test_limits_read_each_kind_of_rule(constraints, starter, good, bad):
    assert not broken(constraints, good, starter=starter)
    assert broken(constraints, bad, starter=starter)


def test_limits_read_the_text_before_example_1():
    pairs = dict(text="You are given a list where edges[i] = [ai, bi].", starter="n: int, edges: List[List[int]]")
    assert not broken("0 <= ai, bi < n", "n=2, edges=[[0, 1]]", **pairs) and broken("0 <= ai, bi < n", "n=2, edges=[[0, 1], [1, 2]]", **pairs)
    logs = dict(text="where logs[i] = [idi, leavei] says", starter="logs: List[List[int]]")
    assert not broken("leavei are sorted in a strictly increasing order.", "logs=[[7, 1], [0, 2]]", **logs)
    assert broken("leavei are sorted in a strictly increasing order.", "logs=[[7, 1], [0, 1]]", **logs)
    words = dict(text="You are given an array of n strings strs, all of the same length.", starter="strs: List[str]")
    assert not broken("", "strs=['ab', 'cd']", **words) and broken("", "strs=['ab', 'c']", **words)
    tree = dict(text="Given the root of a binary search tree, return its size.", starter="root: Optional[TreeNode]")
    assert not broken("", "root=tree_node([2, 1, 3])", **tree) and broken("", "root=tree_node([1, 2, 3])", **tree)


def test_limits_stay_silent_when_in_doubt():
    """None of these sentences is a rule that we may use, and a line that an example breaks was misread."""
    for text in ("Given an array nums, return true if the array was originally sorted in non-decreasing order.", "The array nums is good if:\nnums.length is even.",
                 "You are given an array nums and want to erase a subarray containing unique elements."):
        assert not broken("", "nums=[3, 1, 1]", text, "nums: List[int]")
    for line in ("s consists of English letters and digits.", "s may contain only digits.", "1 <= q <= 3", "0 <= i < j < s.length", "s is a balanced string."):
        assert not broken(line, "s='a b'", starter="s: str")
    question = "Constraints:\n\n1 <= nums.length <= 2\n1 <= k <= 5\n\nUse this starter code:\ndef f(self, nums: List[int], k: int) -> int:"
    trusted = limits.trusted_rules(question, ["assert candidate(nums=[1, 2, 3], k=1) == 1"])
    assert not limits.breaks_a_rule("assert candidate(nums=[1, 2, 3], k=5) == 1", trusted)
    assert limits.breaks_a_rule("assert candidate(nums=[1, 2, 3], k=6) == 1", trusted)


def test_limits_run_only_plain_formulas():
    """The text of a question comes from the internet and ends up in eval(). Anything but a small formula must be refused."""
    for formula in ("1 <= k <= 10 ** 9", "all(0 <= a[i][0] < len(b) for i in range(len(a)))", "s[0] not in ['0', 0] or len(s) == 1", "n % 2 == 0"):
        assert limits.compiled(formula)
    for trick in ("().__class__", "nums.pop() == 1", "nums.length == 1", "__import__('os') == 1", "open('x') == 1", "eval('1') == 1", "(lambda: 1)() == 1",
                  "2 ** 65 < 3", "9 ** 9 ** 9 > 1", "2 ** k < 3", "2 ** 'a' == 1", "f'{k}' == '1'", "len(*nums) == 1", "{1: 2} == 1", "k is 1", "(k := 5) == 5", "1 if k else 2"):
        assert limits.compiled(trick) is None, trick
    assert not broken("open('/tmp/limits_test', 'w') == 1", "k=1", starter="k: int") and not Path("/tmp/limits_test").exists()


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
