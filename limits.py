"""LeetCode writes the rules for every input under "Constraints". This file repairs those lines and reads them.

Two uses, both in make_tasks.py:
  repair(question)       "1 <= n <= 105" was "1 <= n <= 10^5" before somebody lost the little ^. The model must see the real rule.
  breaks_a_rule(...)     a hidden test with an input that the question forbids does not count for our label: it would punish right programs.

How we read a rule: we turn the line into one line of Python, and Python checks it on the input of the test.
  "0 <= ai < n"  (with "edges[i] = [ai, bi]")   ->   all(0 <= edges[i][0] < n for i in range(len(edges)))
  "s consists of digits and '?'"                ->   only(s, '0-9\\?')
When in doubt, the test stays: a word that we do not know stops the check, and a line that an example breaks is dropped.
"""
import ast
import functools
import itertools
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


# ---- 1. From a line of the question to a line of Python ----
SHORTER = [  # first make the line shorter. TREES holds the node values of every tree and linked list of the input
    (r"(The )?number of (the )?nodes? in (the|both) trees?\b", "TREES[i].length"),
    (r"Node\.val", "TREES[i][j]"),
    (r"(\S+) is in the range \[(.+), (.+)\]", r"\2 <= \1 <= \3"),
    (r"(?m)(\S+) is n$", r"\1 == n"),
]
NAME = r"\w+(?:\[\w+\])*(?:\.length)?"                       # nums   grid[i][j]   s.length
NAMES = rf"(?:Both )?({NAME}(?:(?:, and |, | and ){NAME})*)"  # s and t   a, b, and c
SENTENCES = [  # a whole sentence and the same in Python, for every input {x} that it names. If x is starti, {all} is the whole column
    (rf"(?:All|The)(?: the)? \w+ (?:of|in) {NAMES} are (?:unique|distinct)", "unique({all})"),
    (r"All (\w+)(?:\[i\])? are (?:unique|distinct)", "unique({all})"),
    (rf"{NAMES} (?:consists of|contains) distinct \w+", "unique({all})"),
    (r"There are no (?:repeated|duplicate) (\w+)", "unique({all})"),
    (r".*(?:the tree|(TREES)\[i\]\[j\]) (?:is|are) unique", "unique(TREES[i])"),
    (rf"{NAMES} (?:is|are) sorted in a strictly increasing order", "sorted(set({all})) == {all}"),
    (rf"{NAMES} (?:is|are) sorted in (?:ascending|non-decreasing) order", "sorted({all}) == {all}"),
    (r"(\w+) is a permutation of (\w+)", r"sorted({x}) == sorted(\2)"),
    (rf"{NAMES} is even", "{x} % 2 == 0"),
    (rf"{NAMES} is a multiple of (\d+)", r"{x} % \2 == 0"),
    (rf"{NAMES} is either ([-\d, ]+?), or an integer in the range \[(\d+), (\d+)\]", r"{x} in [\2] or \3 <= {x} <= \4"),
    (rf"{NAMES} (?:have no|does not (?:have|contain) any) leading zeros.*", "{x}[0] not in ['0', 0] or len({x}) == 1"),
    (r"(\w+) contains .*exactly one '(.)'", r"count({x}, '\2') == 1"),
    # These two stand before Example 1. There we only read sentences that start with "Given" or "You are given"
    (r"Given the (root)(?: node)? of a [Bb]inary [Ss]earch [Tt]ree\b.*", "sorted(TREES[i]) == TREES[i]"),
    (r"You are given .*strings (\w+), all of the same length", "len({x}[0]) == len({x}[i])"),
]


def letters(text):
    """"lowercase English letters and '#'" -> 'a-z\\#'.  Empty if a word is left that we do not know ("letters" alone: small or capital?)."""
    small_words = "only|of|in|the|either|or|and|an?|English|alphabet|characters?|inclusive" + ("|letters?" if "case" in text else "")
    text = re.sub(r"((lowercase|English|letters|digits?|from) )*'(\w)' (to|through) '(\w)'", r"[\3-\5]", text)  # a digit from '1' to '9'
    text = re.sub("'([^']+)'", lambda m: f"[{re.escape(m[1])}]", text)
    for word, same in ("lower ?case", "[a-z]"), ("upper ?case", "[A-Z]"), ("digits?", "[0-9]"):
        text = re.sub(word, same, text)
    return "" if re.sub(rf"\[.*?\]|\b({small_words})\b|[\s,.()]", "", text) else "".join(re.findall(r"\[(.*?)\]", text))


def meanings(text, inputs):
    """Names that the question itself defines: 'edges[i] = [ai, bi]' -> ai is edges[i][0].  'n == nums.length' -> n is nums.length."""
    found = []
    for whole, items in re.findall(r"(\w+(?:\[\w\])?) ==? \[([a-zA-Z][\w, ]*)\]", text):
        found += [(item, f"{whole}[{k}]") for k, item in enumerate(items.split(", ")) if whole.split("[")[0] in inputs]
    sizes = re.findall(r"(?:^|<= )([a-z]) ==? (\S+\.length)(?! [-+*/])", text, flags=re.M)
    backwards = re.findall(r"(\S+\.length) ==? ([a-z])( - 1)?(?= <|$)", text, flags=re.M)  # nums.length == n   edges.length == n - 1
    sizes += [(n, f"({size} + 1)" if minus else size) for size, n, minus in backwards]
    found += [(n, size.replace("[i]", "[0]")) for n, size in sizes]
    return {name: meaning for name, meaning in reversed(found) if name not in inputs}  # reversed: the first meaning wins


def to_python(text, means):
    """'0 <= ai' -> '0 <= edges[i][0]'.  's.length' -> 'len(s)'.  '10^5' -> '10**5'."""
    text = re.sub(r"(?<!['\w])[a-zA-Z]\w*(?!['\w+])", lambda m: means.get(m[0], m[0]), text)
    text = re.sub(r"max\((\w+)\[i\]\)", r"max(\1)", text)
    text = re.sub(r"(\w+(?:\[[^\]]*\])*)\.length", r"len(\1)", text)
    return re.sub(r"(?<![<>=!])=(?!=)", "==", text.replace("^", "**"))


def conditions(line, means):
    """One line of the question -> the same in Python, once for every input that it names."""
    names = lambda text: [to_python(name, means) for name in re.findall(NAME, text or "TREES") if name != "and"]
    column = lambda name: re.sub(r"^(\w+)\[i\](\[\d\])$", r"[x\2 for x in \1]", name)
    for pattern, same in SENTENCES:
        if m := re.fullmatch(pattern, line):
            return [m.expand(same).format(x=name, all=column(name)) for name in names(m[1])]
    m = re.fullmatch(rf"{NAMES} (?:only )?(?:consists?|contains?|is) (.+)", line)
    if m and letters(m[2]):
        return [f"only({name}, {letters(m[2])!r})" for name in names(m[1])]
    parts = [[part] if "(" in part or "<" not in line else part.split(",") for part in re.split("(<=|==|<)", line)]
    lines = [" ".join(part.strip() for part in choice) for choice in itertools.product(*parts)]  # '0 <= ai, bi < n': once for ai, once for bi
    return [to_python(line, means) for line in lines]


def everywhere(condition):
    """'nums[i] < 5' -> 'all(nums[i] < 5 for i in range(len(nums)))'"""
    lists = {place: re.search(rf"(\w+(?:\[[^\]]*\])*?)\[{place}\b", condition) for place in "ij"}  # the list that each place is in
    loops = "".join(f" for {place} in range(len({m[1]}))" for place, m in lists.items() if m)
    return f"all({condition}{loops})" if loops else condition


def rules(question):
    """[(line of the question, the same in Python)]"""
    text, _, end = question.replace("\xa0", " ").rpartition("Constraints")
    end, _, code = end.partition("Use this starter")
    inputs = dict(re.findall(r"(\w+): ([\w\[\]]+)", code))
    text = text.split("Example 1")[0]
    lines = [*end.split("\n"), *re.findall(r"(?:Given|You are given) .*?(?=[.:] |\n|$)", text)]
    short = "\n".join(line.strip(" .:") for line in lines)
    for pattern, new in SHORTER:
        short = re.sub(pattern, new, short)
    means = meanings(text + "\n" + short, inputs)
    found = [(f"{name}: {kind}", f"only({name}, '0-9-')") for name, kind in inputs.items() if "int" in kind]  # 62.5 is no int
    found += [(line.strip(), everywhere(c)) for line, same in zip(lines, short.split("\n")) for c in conditions(same, means)]
    return [rule for rule in found if compiled(rule[1])]


# ---- 2. Check it on the input of a test ----
def only(x, allowed):
    """Does x (a word, a number, or a list of them) use only these letters?"""
    return all(only(y, allowed) for y in x) if isinstance(x, list) else bool(re.fullmatch(f"[{allowed}]*", str(x)))


WORDS = dict(unique=lambda x: len({str(y) for y in x}) == len(x), only=only, count=str.count, len=len, min=min, max=max, all=all, range=range,
             sorted=sorted, set=set)  # a condition may call these, nothing else
FORMULA = (ast.Expression, ast.Compare, ast.Eq, ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE, ast.In, ast.NotIn, ast.BinOp, ast.operator,
           ast.UnaryOp, ast.unaryop, ast.BoolOp, ast.boolop, ast.Name, ast.Load, ast.Store, ast.Constant, ast.Subscript, ast.List, ast.ListComp,
           ast.GeneratorExp, ast.comprehension, ast.Call)  # nothing else may stand in a condition


@functools.cache
def compiled(condition):
    """The condition, ready to run. None if it is more than a plain formula: the text is from the internet, so we look before we run."""
    try:
        parts = list(ast.walk(ast.parse(condition, mode="eval")))
    except SyntaxError:
        return None
    plain = all(isinstance(p, FORMULA) for p in parts)
    known = all(getattr(p.func, "id", "") in WORDS for p in parts if isinstance(p, ast.Call))
    small = all(getattr(p.right, "value", None) in range(65) for p in parts if isinstance(p, ast.BinOp) and isinstance(p.op, ast.Pow))  # no 9**9**9
    return compile(condition, "rule", "eval") if plain and known and small else None


def nodes(values):
    """The values of a tree from left to right. A value without a parent, like 9 in [5, None, None, 9], never gets into the tree."""
    kept, places = [], ["b"]  # a place is the way from the root to it, as a word: a = left, c = right, and a last b
    for value in values:
        way = places.pop(0) if places else ""
        if way and value is not None:
            kept.append((way, value))
            places += [way[:-1] + "ab", way[:-1] + "cb"]
    return [value for way, value in sorted(kept)]


def raw_inputs(check):
    """What the test puts in, as it is written, and which inputs are trees or lists: {'root': [1, None, 2], 'k': 3}, {'root': 'tree_node'}"""
    tree = ast.parse(check.replace("Ellipsis", "'...'"))  # one public test has the input [200, 1, 2, 3, Ellipsis, 198]
    call = next(n for n in ast.walk(tree) if isinstance(n, ast.Call) and getattr(n.func, "id", "") == "candidate")
    made = {k.arg: k.value.func.id for k in call.keywords if isinstance(k.value, ast.Call)}  # tree_node([1, None, 2]) or list_node([1, 2])
    return {k.arg: ast.literal_eval(k.value.args[0] if k.arg in made else k.value) for k in call.keywords}, made


def inputs_of(check):
    """The same for our rules: a tree becomes its values from left to right, and TREES holds every tree and linked list."""
    inputs, made = raw_inputs(check)
    inputs.update({name: nodes(inputs[name]) for name, maker in made.items() if maker == "tree_node"})
    return {**inputs, "TREES": [inputs[name] for name in made]}


def holds(condition, inputs):
    """True or False. None if Python cannot compute it: then we misread the line and have no objection."""
    try:
        return bool(eval(compiled(condition), {"__builtins__": {}, **WORDS, **inputs}))
    except (NameError, TypeError, IndexError):  # a word that we do not know, or a place that does not exist
        return None


def trusted_rules(question, shown_checks):
    """Drop a line that an example in the question itself breaks: then we misread it."""
    found = rules(question)
    misread = {line for check in shown_checks for line, _ in breaks_a_rule(check, found)}
    return [rule for rule in found if rule[0] not in misread]


def breaks_a_rule(check, found):
    """The rules that this test breaks. An empty list means: the test is fine."""
    try:
        inputs = inputs_of(check)
    except ValueError:  # an input that we cannot read
        return []
    return [(line, condition) for line, condition in found if holds(condition, inputs) is False]
