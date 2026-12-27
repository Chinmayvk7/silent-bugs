# Which tasks we use, and why

All lists were fixed on Dec 26, 2026, before any of our two models had answered a single question. On Dec 28, after the first trial but
before any question of the study was asked, we deleted more forbidden tests, dropped eight LeetCode tasks, repaired 18 texts and added a second trial.

| File | What it holds |
|---|---|
| `trial.csv`, `trial2.csv` | 20 and 40 tasks that only test the pipeline. They never enter the results |
| `leave_out.csv` | 193 tasks that we do not use, each with the reason. Most are near-copies of public RL training questions |
| `known_bad.csv` | 29 short tasks whose public tests are wrong, too narrow, or never check anything. Both models still answer them, in a separate group: they show how much of a "gap" broken tests can fake |
| `leetcode.csv` | the 492 LeetCode tasks that we use |
| `leetcode_pool.csv` | the verdict on every usable LeetCode task (2,695), made on Dec 26. Before we draw more tasks from it, the newer checks below must run again |
| `text_repairs.csv` | lost powers in the text of 18 questions, with the wrong and the right words |

**How a LeetCode task becomes "clean"**
1. Lost powers are repaired (`105` was `10^5`), and hidden tests with an input that the question forbids are deleted. `limits.py` reads the usual rules, `special_rules.py` holds 38 that it cannot read.
2. An accepted solution by *another* person ([kamyu104/LeetCode-Solutions](https://github.com/kamyu104/LeetCode-Solutions), MIT license) must give the expected answer on every test that is left. The expected answers come from somebody else's program, so a mistake that only one of them made shows up.
3. Tasks with several right answers, with decimal answers, with fewer than 10 hidden tests left, or with tests that accept a program that does nothing are not used.

**How they were chosen.** 500 at first: the 346 tasks of our first random draw that are clean and no near-copy. It held every problem from 2025 and random Easy and Medium ones. Then 154 random clean Easy and Medium tasks (seed 20261226). Eight of the 500 left on Dec 28: four had fewer than 10 allowed hidden tests, three have several right answers, one has decimal answers.

**The second trial.** 40 tasks in random order: 18 short ones that left the study as near-copies, and 22 clean LeetCode tasks that were never drawn.

**How near-copies were found.** Text overlap, and behaviour: our reference program passes all tests of an RL training question that has the same function name or a similar text.
