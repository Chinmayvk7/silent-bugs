# Which tasks we use, and why

All lists were fixed on Dec 26, 2026, before any of our two models had answered a single question.

| File | What it holds |
|---|---|
| `trial.csv` | 20 tasks that only test the pipeline. They never enter the results |
| `leave_out.csv` | 185 tasks that we do not use, each with the reason. Most are near-copies of public RL training questions |
| `known_bad.csv` | 29 short tasks whose public tests are wrong, too narrow, or never check anything. Both models still answer them, in a separate group: they show how much of a "gap" broken tests can fake |
| `leetcode.csv` | the 500 LeetCode tasks that we use |
| `leetcode_pool.csv` | the verdict on every usable LeetCode task (2,695) |

**How a LeetCode task becomes "clean"**
1. Lost powers in the rules are repaired (`105` was `10^5`), and hidden tests with an input that the rules forbid are deleted (`limits.py`).
2. An accepted solution by *another* person ([kamyu104/LeetCode-Solutions](https://github.com/kamyu104/LeetCode-Solutions), MIT license) must give the expected answer on every test that is left. The expected answers come from somebody else's program, so a mistake that only one of them made shows up.
3. Tasks with several right answers, with decimal answers, with fewer than 10 hidden tests left, or with tests that accept a program that does nothing are not used.

**How the 500 were chosen.** First the 346 tasks of our first random draw that are clean and no near-copy. It held every problem from 2025 and random Easy and Medium ones. Then 154 random clean Easy and Medium tasks (seed 20261226).

**How near-copies were found.** Text overlap, and behaviour: our reference program passes all tests of an RL training question that has the same function name or a similar text.
