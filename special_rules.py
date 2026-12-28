"""Some LeetCode questions have a rule that limits.py cannot read, for example "s is a balanced string". Here each one is a small check.

Written by hand, next to the sentence that it comes from. A hidden test that breaks such a rule does not count for our label, like in limits.py.
"""
import re
from collections import Counter

import limits


def unique(things):
    return len(set(map(str, things))) == len(things)


def one_road_per_pair(roads):
    """[1, 2] and [2, 1] are the same road."""
    return unique([sorted(road[:2]) for road in roads])


def connected(n, roads):
    """Can you walk from place 0 to all n places?"""
    reached, before = {0}, set()
    while reached != before:
        before = set(reached)
        for a, b in roads:
            if a in reached or b in reached:
                reached |= {a, b}
    return len(reached) == n


def tree(values):
    """[1, 2, 3, None, 4] -> every node as [value, left child, right child]. LeetCode writes a tree level by level."""
    nodes, places = [], [([0, None, None], 1)]  # a place for a child: (parent, 1 = left or 2 = right). The first parent is not real
    for value in values:
        if not places:
            break
        parent, side = places.pop(0)
        if value is not None:
            node = parent[side] = [value, None, None]
            nodes.append(node)
            places += [(node, 1), (node, 2)]
    return nodes


def in_turn(nums, operations):
    """Is each old number there, and each new number not there yet, when its turn comes?"""
    now = set(nums)
    for old, new in operations:
        if old not in now or new in now:
            return False
        now = now - {old} | {new}
    return True


RULES = {  # task: (the sentence in the question, a check that says True if the input is allowed)
    "1-bit-and-2-bit-characters": ("Given a binary array bits that ends with 0", lambda bits: bits[-1] == 0),
    "apply-substitutions": ("value is a non-empty string of at most 8 characters", lambda replacements, text: all(1 <= len(v) <= 8 for _, v in replacements)),
    "best-poker-hand": ("No two cards have the same rank and suit", lambda ranks, suits: unique(list(zip(ranks, suits)))),
    "binary-tree-upside-down": ("Every right node in the tree has a sibling",
                                lambda root: all(not right or left and right[1:] == [None, None] for _, left, right in tree(root))),
    "cheapest-flights-within-k-stops": ("There will not be any multiple flights between two cities",
                                        lambda n, flights, src, dst, k: unique([f[:2] for f in flights])),
    "complex-number-multiplication": ("an integer in the range [-100, 100]",
                                      lambda num1, num2: all(abs(int(x)) <= 100 for num in (num1, num2) for x in num[:-1].split("+"))),
    "count-days-spent-together": ("arrival dates are earlier than or equal to their leaving dates", lambda arriveAlice, leaveAlice, arriveBob, leaveBob: (
        arriveAlice <= leaveAlice and arriveBob <= leaveBob and "02-29" not in (arriveAlice, leaveAlice, arriveBob, leaveBob))),  # "a non-leap year"
    "count-mentions-per-user": ("the user id referenced in the OFFLINE event is online at the time the event occurs", lambda numberOfUsers, events: all(
        a is b or a[2] != b[2] or abs(int(a[1]) - int(b[1])) >= 60 for a in events for b in events if a[0] == b[0] == "OFFLINE")),
    "create-binary-tree-from-descriptions": ("The binary tree described by descriptions is valid", lambda descriptions: (
        unique([child for _, child, _ in descriptions]) and unique([(parent, left) for parent, _, left in descriptions])
        and len({parent for parent, _, _ in descriptions} - {child for _, child, _ in descriptions}) == 1)),
    "day-of-the-year": ("a calendar date between Jan 1st, 1900 and Dec 31st, 2019", lambda date: "1900-01-01" <= date <= "2019-12-31"),
    "delete-nodes-from-linked-list-present-in-array": ("at least one node in the linked list that has a value not present in nums",
                                                       lambda nums, head: set(head) - set(nums)),
    "distribute-coins-in-binary-tree": ("The sum of all Node.val is n", lambda root: sum(node[0] for node in tree(root)) == len(tree(root))),
    "find-kth-bit-in-nth-binary-string": ("1 <= k <= 2^n - 1", lambda n, k: 1 <= k <= 2 ** n - 1),
    "is-array-a-preorder-of-some-binary-tree": ("The input is generated such that nodes make a binary tree",
                                                lambda nodes: max(Counter(parent for _, parent in nodes if parent != -1).values(), default=0) <= 2),
    "maximum-binary-tree-ii": ("You are given the root of a maximum binary tree", lambda root, val: val not in [node[0] for node in tree(root)] and all(
        child is None or child[0] < value for value, *children in tree(root) for child in children)),
    "maximum-coins-from-k-consecutive-bags": ("The given segments are non-overlapping",
                                              lambda coins, k: all(a[1] < b[0] for a, b in zip(sorted(coins), sorted(coins)[1:]))),
    "maximum-difference-between-even-and-odd-frequency-i": ("at least one character with an odd frequency and one with an even frequency",
                                                            lambda s: {n % 2 for n in Counter(s).values()} == {0, 1}),
    "min-cost-to-connect-all-points": ("All pairs (xi, yi) are distinct", lambda points: unique(points)),
    "minimize-rounding-error-to-meet-target": ("a real number in the range [0.0, 1000.0]", lambda prices, target: all(float(p) <= 1000 for p in prices)),
    "minimum-time-difference": ('timePoints[i] is in the format "HH:MM"', lambda timePoints: all("00:00" <= t <= "23:59" for t in timePoints)),
    "most-stones-removed-with-same-row-or-column": ("No two stones are at the same coordinate point", lambda stones: unique(stones)),
    "number-of-restricted-paths-from-first-to-last-node": ("There is at most one edge between any two nodes", lambda n, edges: one_road_per_pair(edges)),
    "number-of-senior-citizens": ("The phone numbers and seat numbers of the passengers are distinct",
                                  lambda details: unique([d[:10] for d in details]) and unique([d[13:] for d in details])),
    "partition-to-k-equal-sum-subsets": ("The frequency of each element is in the range [1, 4]", lambda nums, k: max(Counter(nums).values()) <= 4),
    "paths-in-maze-that-lead-to-same-room": ("There are no duplicate corridors", lambda n, corridors: one_road_per_pair(corridors)),
    "replace-elements-in-an-array": ("operations[i][1] will not exist in nums when applying the ith operation", lambda nums, operations: in_turn(nums, operations)),
    "reschedule-meetings-for-maximum-free-time-ii": ("endTime[i] <= startTime[i + 1]",
                                                     lambda eventTime, startTime, endTime: all(a <= b for a, b in zip(endTime, startTime[1:]))),
    "roman-to-integer": ("s is a valid roman numeral in the range [1, 3999]",
                         lambda s: re.fullmatch("M{0,3}(CM|CD|D?C{0,3})(XC|XL|L?X{0,3})(IX|IV|V?I{0,3})", s)),
    "second-minimum-node-in-a-binary-tree": ("root.val == min(root.left.val, root.right.val) for each internal node", lambda root: all(
        left is right is None or left and right and value == min(left[0], right[0]) for value, left, right in tree(root))),
    "shortest-completing-word": ("It is guaranteed an answer exists", lambda licensePlate, words: any(
        not Counter(c for c in licensePlate.lower() if c.isalpha()) - Counter(word) for word in words)),
    "single-number": ("Each element in the array appears twice except for one element", lambda nums: sorted(Counter(nums).values()) == [1] + [2] * (len(nums) // 2)),
    "snakes-and-ladders": ("either -1 or in the range [1, n^2]", lambda board: all(x == -1 or 1 <= x <= len(board) ** 2 for row in board for x in row)
                           and board[-1][0] == board[0][-(len(board) % 2)] == -1),  # "The squares labeled 1 and n^2 are not the starting points"
    "sort-the-students-by-their-kth-score": ("score consists of distinct integers", lambda score, k: unique(sum(score, []))),
    "split-a-string-in-balanced-strings": ("s is a balanced string", lambda s: s.count("L") == s.count("R")),
    "sum-of-digit-differences-of-all-pairs": ("All integers in nums have the same number of digits", lambda nums: len({len(str(x)) for x in nums}) == 1),
    "synonymous-sentences": ("text consists of at most 10 words", lambda synonyms, text: len(text.split(" ")) <= 10 and "" not in text.split(" ")),
    "the-maze-ii": ("Both the ball and the destination exist in an empty space, and they will not be in the same position", lambda maze, start, destination: (
        start != destination and maze[start[0]][start[1]] == maze[destination[0]][destination[1]] == 0)),
    "the-time-when-the-network-becomes-idle": ("Each server can directly or indirectly reach another server",
                                               lambda edges, patience: connected(len(patience), edges)),
}


def allowed(task, check):
    """Does this test keep the rule in words? True for every task without such a rule."""
    return task not in RULES or bool(RULES[task][1](**limits.raw_inputs(check)[0]))
