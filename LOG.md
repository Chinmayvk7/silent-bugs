# Log

One entry a day, newest on top. Three lines are enough.

## Day 5, evening
- Did: published the predictions (`PREDICTIONS.md`), before any question of the study was asked.
- Next:
- Decided, and why: three sentences got sharper while the page was written. No result of the study exists yet.
  - **The extra number for lost answers.** The old wording was "tasks where both models have usable answers". In the second trial that is true for 40 of 40 tasks,
    so it would filter nothing. New: tasks where neither model lost any of its first 4 answers (17 of 40 in the trial).
  - **H3 now has a pass mark:** the whole 95% interval of the difference must lie above zero.
  - **H1 now names a size:** we expect a gap smaller than the 18 points of the closest study with people.

## Day 5, after the second trial
- Did: the second trial, 40 fresh tasks, 160 answers per model, both on an H200. **Gate 1 passed, but only just.** Usable: 128 of 160 base answers
  (exactly 80%) and 154 of 160 RL answers (96%). The base model loses most on LeetCode Medium: 39 of 60 are usable there, for the RL model 54 of 60.
- Broke, and how I fixed it: our own rules promise a raw result, with the public tests as they are, next to the clean one. But the last repair
  *deleted* the forbidden tests, so the raw result could not be computed any more. Now they stay, in a group of their own.
- Next:
- Decided, and why: after the second trial, before any question of the study was asked. The same for both models.
  - **Two labels for every answer.** `outcome` ignores the forbidden tests, `raw` counts them. Our own label cannot change: the same tests in the same
    order, in all 1,062 tasks, and the forbidden ones run last. The eight LeetCode tasks that left the study join the 29 short ones with bad tests. Both
    models answer them, but only for the raw result.
  - **What it shows in the trial** (22 of the 40 tasks are LeetCode, and none of them is in the study, so this is no result): our label finds 13 silent bugs
    for each model. The raw label finds 19 for the base model and 24 for the RL model. The 17 extra ones are right programs that fail only on inputs that the
    question forbids, in 4 tasks. A perfect reviewer, who approves every right program, would seem to miss 6 of 19 bugs of the base model and 11 of 24 of the
    RL model. So the raw tests push the gap towards our own prediction, and the cleaning takes that away.
  - **Repaired texts, checked against LeetCode's own.** 529 of the 530 LeetCode questions that a model can see now have exactly the same powers as the original.
    This check found three questions with lost powers that we had missed (two in explanations, one in a remark of a task that has left the study) and one
    repair that was wrong: LeetCode itself writes "1 + i2". All four are corrected.
  - **Our reading of the answers was checked again.** Three AI readers, who did not know the model, the verdict or our choice, read 40 finished answers drawn at
    random, 20 per model: the script agrees with them in 40 of 40. We had asked for 38. Among the 20 other lost answers they could still cut a program out of 4, all from
    the base model. Each of the 4 fails a visible test. So the script is a little too strict, and it does not touch "right" or "silent bug". The rule stays.
  - **The models lose answers 16 points apart.** So the loss stands next to every result, and we repeat the main number on tasks where both models have usable
    answers. That was our rule for a near miss. We follow it although the trial passed.
  - **The real run in three portions.** With the answer lengths of both trials it should cost about $31 on the H200, and about $27 of December's free credit is
    left. So: `round1a` (all HumanEval+ tasks, the tasks with bad tests, half of LeetCode), `round1b` (the other half), `round1c` (MBPP+, in January). The
    LeetCode tasks are shuffled first, so each half is a fair sample.
  - **Length limit:** 16,384 tokens stays. A limit of 12,288 keeps only 93% of the finished RL answers, and our rule asks for 95%.

## Day 5
- Did:
- Broke, and how I fixed it: **Gate 1 failed.** 72% of the base answers and 91% of the RL answers were usable, we need 80% of both.
  All 29 lost answers were read. Of the 22 lost base answers, 6 were our fault: one stray ``` shifted all marks after it, a mark was
  missing, or the word CODE from our own prompt stood inside the program. The other 16 are the base model's own: no program at all,
  broken code, a wrong name, another question. All 7 lost RL answers are the model's own too.
- Next:
- Decided, and why: all of it after the first trial, but before any question of the study was asked. The same for both models.
  - **Reading rule:** we look at the text between every two neighbouring marks, not at pairs of marks. We take the last piece that is
    valid Python and defines the asked function or method. Four AI readers, who did not know the model, the verdict or our choice, read
    80 answers: the new rule agrees with them in 79, the old one in 75. On 9,001 public answers of the base model and of an older RL run
    it finds 63 programs more and loses none. It helps almost only the base model, because the RL model keeps the form anyway.
  - **The first trial still counts as failed.** With the new rule the base model reaches exactly 80% (79% if the tasks were mixed like in
    round 1), but the rule was built with these answers. So we repeat the trial with 40 fresh tasks (`lists/trial2.csv`). The prompt and
    the 80% mark stay. The RL model practised near-copies of 18 of the 40, so we read only the usable share there, not "right".
  - **Rule for a near miss,** written before the second trial has an answer: a model that is really at 80% passes an 80% test only about
    half the time. So if the base model lands between 70% and 80%, less than 20 points behind the RL model, we go on only if our script
    reads at least 38 of 40 answers rightly. Then the loss stands next to every result, and we repeat the main number on tasks where both
    models have usable answers. This makes passing easier. I see no direction in which it pushes the gap.
  - **Length limit:** 16,384 tokens, not 12,288. The rule is the old one, but the trial had few LeetCode tasks. Mixed like round 1, a
    limit of 12,288 keeps only 92% of the finished RL answers.
  - **Forbidden tests:** one of the two "silent bugs" of the trial was a right program. The test broke a rule that the question gives in
    words. `limits.py` now reads such rules, and `special_rules.py` holds 38 more, written by hand. Of our 45,893 hidden LeetCode tests
    another 1,651 are gone (3.6%), from 153 of the 500 tasks. This probably makes a gap smaller: the RL model has more right programs, so
    a broken test had more chances to turn one of them into a fake bug.
  - **Eight LeetCode tasks are out, 492 stay.** Four have fewer than 10 allowed hidden tests left. Three have several right answers, one
    has decimal answers. The first check had missed them.
  - **Tests in the wrong group:** 41 hidden tests counted as visible, because the search for examples ignored brackets and spaces. A
    program that fails only there is a silent bug, not a visible failure.
  - **Broken questions:** 18 LeetCode texts had lost a power, for example "a box is bulky from 104" instead of 10^4. Repaired, see
    `lists/text_repairs.csv`.

## Day 4
- Did:
- Broke, and how I fixed it:
- Next:
- Decided, and why: made the GPU runs cheaper before the first one. No answer had been seen, and nothing here changes what the models are asked.
  - Reserve 2 processor cores and 16 GiB instead of 4 and 32. We pay for them, and the GPU does the work.
  - One trial with a limit of 16,384 tokens instead of two (4,096 first). The long one also shows what a shorter limit would do.
  - `gate1.py` prints the length limit for round 1. The rule is older than any answer: the smallest limit that keeps 95% of the finished
    answers of both models.
  - Big runs may use an H200. Both models always run on the same kind of GPU.
  - A sleeping laptop cannot kill a long run: `--detach`, one model per command. Modal's own message says that it keeps only the last
    started function alive, so two models in one detached command could lose one. The bill now stays on the cloud disk too.
  - Not done, because it would change the answers: compressed models, "be brief" in the prompt, a shorter limit for one model only.

## Day 3
- Did:
- Broke, and how I fixed it:
- Next:
- Decided, and why: the kit was repaired before the first real model answered. All of this was fixed without seeing any result.
  - **Tasks:** left out near-copies of RL training questions. 29 short tasks with wrong or dead tests became their own group.
    A LeetCode task stays only if a second person's solution agrees with all of its tests. Reason: a broken test turns a right
    program into a fake "silent bug" that every reviewer "misses".
  - **Box:** the program and the tests now live in two separate rooms, and the clock counts processor time. Reason: a right
    program that used a name such as `results` was called wrong, and a busy laptop made good programs "too slow".
  - **Same rules for both models:** we test the last block that defines the asked function, not simply the last block. An
    answer that hit the length limit is its own group. Reason: the old rule is the one that the RL model was trained on.
  - **Prompt:** one line break removed, so it is exactly the text that ships with the RL model. Temperature 1.0 instead of 0.8:
    the RL model was trained at 1.0, and the published scores that we compare with use it too.
  - **Repeats:** a silent bug counts only if it shows up three times out of three.

## Day 1
- Did:
- Broke, and how I fixed it:
- Next:
