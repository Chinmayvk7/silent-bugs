"""LeetCode writes the rules for every input under "Constraints". This file repairs those lines and reads them.

Two uses, both in make_tasks.py:
  repair(question)       "1 <= n <= 105" was "1 <= n <= 10^5" before somebody lost the little ^. The model must see the real rule.
  breaks_a_rule(...)     a hidden test with an input that the question forbids is deleted: it would punish right programs.
"""
import ast
import re

# Powers that lost their little hat: 105 was 10^5, 231 was 2^31. No real rule in the data uses one of these as a plain number.
LOST = r"(?<![\d.^\w])(10)(100|1\d|2[0-2]|[2-9])(?![\d\w])|(?<![\d.^\w])(2)(10|16|20|28|30|31|32|53|63)(?![\d\w])"


def repair(question):
    """Put the lost ^ back. Only under "Constraints", and in "modulo 109 + 7", so no example is touched."""
    question = re.sub(r"\b109( ?\+ ?7)\b", r"10^9\1", question)
    before, sign, after = question.rpartition("Constraints")
    if not sign:
        return question
    rules, starter, code = after.partition("Use this starter")
    lines = [line if re.match(r"\s*(Note|Example)", line) else
             re.sub(LOST, lambda m: f"{m[1] or m[3]}^{m[2] or m[4]}", line) for line in rules.split("\n")]
    return before + sign + "\n".join(lines) + starter + code


def number(text):
    """'2 * 10^4' -> 20000. None if it is not a plain number."""
    text = text.replace(",", "").replace("\xa0", " ").strip()
    if not re.fullmatch(r"-?\d+(\^\d+)?(\s*\*\s*\d+(\^\d+)?)?(\s*-\s*1)?", text):
        return None
    return eval(re.sub(r"(\d+)\^(\d+)", r"(\1**\2)", text))  # only digits, ^, * and - can get here


def rules(question):
    """[(name, lowest, highest)] from lines such as '1 <= nums[i], k <= 10^5'."""
    found = []
    for line in question.rpartition("Constraints")[2].split("Use this starter")[0].split("\n"):
        m = re.fullmatch(r"\s*(-?[\d,^* ]+?)\s*<=\s*(.+?)\s*<=\s*(-?[\d,^* \-]+?)\s*", line.replace("\xa0", " "))
        if m and None not in (number(m[1]), number(m[3])):
            for name in re.split(r"\s*(?:,|==|<=)\s*", m[2]):
                if re.fullmatch(r"\w+(\[\w+\])*(\.length)?", name):
                    found.append((name, number(m[1]), number(m[3])))
    return found


def values(name, inputs):
    """All numbers that the rule talks about: 'nums.length' -> [len(nums)], 'nums[i]' -> every number in nums."""
    length = name.endswith(".length")
    name = name.removesuffix(".length")
    level = [inputs[name.split("[")[0]]] if name.split("[")[0] in inputs else []
    for place in re.findall(r"\[(\w+)\]", name):  # [i] means every place, [0] means only the first one
        lists = [x for x in level if isinstance(x, (list, str))]
        level = [x[int(place)] for x in lists if len(x) > int(place)] if place.isdigit() else [y for x in lists for y in x]
    if length:
        return [len(x) for x in level if isinstance(x, (list, str))]
    return [x for x in level if isinstance(x, int) and not isinstance(x, bool)]


def trusted_rules(question, shown_checks):
    """Drop a rule that an example in the question itself breaks: then we misread it."""
    return [r for r in rules(question) if not any(breaks_a_rule(c, [r]) for c in shown_checks)]


def breaks_a_rule(check, found):
    call = next(n for n in ast.walk(ast.parse(check)) if isinstance(n, ast.Call) and getattr(n.func, "id", "") == "candidate")
    try:
        inputs = {k.arg: ast.literal_eval(k.value) for k in call.keywords}
    except ValueError:  # trees and linked lists: we cannot read those
        return False
    return any(not low <= x <= high for name, low, high in found for x in values(name, inputs))
