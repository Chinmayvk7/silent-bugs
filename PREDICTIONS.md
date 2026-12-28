# Predictions, written before the real run

Published on December 28, 2026. Later changes get a date and a reason at the bottom of this page.

**What I had already seen when I published this**
- Two small trials with 60 tasks and 240 answers from each model, and how many of these answers were right, wrong or silent bugs. The 60 tasks are not in the study.
- Public answers of the base model and of an older RL run to 128 *other* questions. I used them to repair my script and to guess how many silent bugs to expect.
- Public answers of other models, for example GPT-4 and DeepSeek-Coder, some of them to questions that are in the study. They gave me the idea for H3.
- **Not seen:** any answer of my two models to a question of the study, and any judgement by a reviewer.

## The question

Do AI reviewers miss more bugs in code from a better-trained model? And if they do, why?

I only look at **silent bugs**: programs that pass the tests shown in the question and are still wrong. If reviewers miss more of them for one model, there can be four reasons:

1. **Wrong label.** The test was broken and the program was right.
2. **Harder tasks.** The better model solves the easy tasks, so its bugs sit on the hard ones.
3. **Subtler bugs.** On the same task, only the sneaky bugs are left.
4. **The look.** The same bug sits in code that looks more convincing.

## What I compare

- **Two models as authors.** `Olmo-3-1025-7B` (the base model) and `Olmo-3.1-7B-RL-Zero-Code` (the same model after 2,000 steps of reinforcement learning, RL, on code tests). Only this training lies between them. Both get exactly the same prompt, the one that ships with the RL model.
- **Four AI models as reviewers:** DeepSeek, Gemini, gpt-oss and GLM. They read the code and never run it. I will add their exact versions and the exact reviewer prompt here, with a date, before the first reviewer runs. I choose the prompt only with programs of other models.
- **911 tasks:** 317 from MBPP+, 102 from HumanEval+ and 492 from LeetCode. HumanEval+ and LeetCode carry the main number, because their labels are cleaner. The folder `lists/` names every task, and the reason for every task that I left out.
- **37 tasks with bad tests, as a separate group.** 29 short tasks whose public tests are wrong or check nothing, and 8 LeetCode tasks that I took out after the first trial. Both models answer them, but only for H3.

## What I predict

### H1. There is a gap
**Reviewers miss a larger share of silent bugs from the RL model than from the base model.**

I expect this, but I also expect the gap to be smaller than the 18 points in the closest study with people, for the reasons under "against it".

- *For it, on code:* on the same tasks, AI judges accepted more failed patches from stronger coding agents ([2609.34198](https://arxiv.org/abs/2609.34198)).
- *For it, on other tasks:* in maths, knowledge and language, mistakes of stronger models are harder for AI checkers to detect ([2509.17995](https://arxiv.org/abs/2509.17995)).
- *For it, with people:* after RL, people accepted 48% of a model's wrong programs, before it 30% ([2409.12822](https://arxiv.org/abs/2409.12822)).
- *Against it:* that model was paid for passing only the two simplest tests. When it was paid for passing all tests, the effect was much smaller (same paper, appendix). My RL model is closer to that second case.
- *Against it:* in a similar comparison the gap fell from 40 to 17 points once broken labels were removed ([2610.41713](https://arxiv.org/abs/2610.41713)). I remove them from the start.

### H2. The bug matters more than the look
**If there is a gap, the kind of bug explains more of it than the look of the code.**

My reason: in training, the model earns nothing for a program that fails the training tests. So loud bugs, which tests catch easily, get trained away. A bug that the tests do not touch earns the full reward, just like a right program. After many steps mostly such bugs are left, and they sit in rare cases that a reader overlooks too. The look of the code is never part of the reward.

- *What I believed first, and corrected before any result:* that the model was paid for the *share* of tests passed. The public [training log](https://wandb.ai/ai2-llm/Olmo-3-7B-RL-Zero/runs/9m37ux43) says all or nothing: a reward only if at least 99% of the tests pass. The name of the prompt, the base model and the number of steps match my RL model. Ai2 has not confirmed to me that this log belongs to exactly this model.
- *Against it:* in a study of detectors that read a model's inner state, near misses explained only 8% of a similar gap ([2612.01106](https://arxiv.org/abs/2612.01106)).
- *How I decide:* the first look with natural pairs shows only a direction. The swap test (below) decides.

### H3. Broken tests alone can fake a gap
**Before cleaning, the share of "silent bugs" that are really right programs with a broken test is higher for the RL model than for the base model.**

My reason: a broken test can only spoil a program that is right, and the RL model writes more right programs. A good reviewer says "this is fine", and that would be counted as a missed bug.

- *This is not a blind guess any more.* I wrote H3 on December 26. In the second trial, 6 of 19 raw silent bugs of the base model and 11 of 24 of the RL model came only from tests with a forbidden input.
- *How I decide:* H3 holds if the difference between the two shares is above zero with its whole 95% interval.

### H4. The RL model is worse at seeing its own bugs (exploratory)
**When each model judges its own silent bugs and the other model's bugs on the same tasks, the RL model misses more of its own.**

I am less sure here. This part comes later, and I will not make a firm claim from it.

- *My reason:* the blind spot that let the bug pass may also hide it from the same model as a reader.
- *Against it:* RL on tests also taught models to report bugs in code that was right ([2610.18755](https://arxiv.org/abs/2610.18755)). A model that complains about everything also finds its own bugs. So I count false alarms too.

## Definitions

- **Shown test:** its example stands in the question. All other tests are hidden.
- **Forbidden test:** a hidden test whose input breaks a rule of its own question. In my first 500 LeetCode tasks these are 3,761 of 48,013 public hidden tests (7.8%). They never count for my label. I keep them, to show the main number with the public tests as they are, too.
- **Silent bug:** a program that passes every shown test, but gives a wrong answer or crashes on at least one hidden test. The input must obey the rules of the question. A second, independent solution must confirm the expected answer: for LeetCode another person's accepted solution, for MBPP+ and HumanEval+ a solution by an AI from another family, and a person decides when the two differ. Three runs with different shuffles must agree.
- **The program in an answer:** I cut the answer at every code mark and take the last piece that is valid Python and defines the asked function. If none does, the last piece that defines anything. The rule is the same for both models. I repaired it after the first trial.
- **Not silent bugs, but reported:** programs that are only too slow, answers that hit the length limit, programs that do not load, and programs whose verdict changes from run to run.
- **Missed**, in three ways:
  - (a) The reviewer's plain verdict: approve or reject.
  - (b) Its score for "this is wrong" (0 to 100) lies below a *shared* cut-off. There is one cut-off per reviewer, set so that it wrongly flags 10% of right programs of both models together. **H1 is decided on this one.**
  - (c) The same with an *own* cut-off for each reviewer and author.
  - Cut-offs always come from tasks that are not being scored at that moment.
- **Four numbers for each author, always together:** silent bugs per 100 answers, the share of them that is missed, the share of right programs that is flagged, and the bugs that get through per 100 answers.

## How the answers are made

- 4 answers per task from each model. Then 12 more, only for tasks where one of the models gave a silent bug.
- Temperature 1.0, as in the RL training. At most 16,384 tokens per answer. Of four limits (4,096, 8,192, 12,288 and 16,384) this is the shortest one that keeps at least 95% of the finished trial answers of both models.
- **Check against a published number.** On all 164 HumanEval+ tasks, others measured 42.1% for the base model and 82.0% for my RL run 50 steps earlier ([2610.01133](https://arxiv.org/abs/2610.01133)). If I land outside 32-52% or 77-87%, I stop and look for my mistake first.
- **Check of the format.** At least 80% of the answers of both models must finish and contain a program that loads. The first trial failed: 72% for the base model, partly because my script missed 6 finished programs. I repaired the script and repeated the trial with 40 fresh tasks: 128 of 160 base answers (exactly 80%) and 154 of 160 RL answers (96%) were usable.
- **The base model loses more answers, so I do two things.** I print the loss next to every result. And I repeat the main number on tasks where neither model lost any of its first 4 answers.

## Analysis

1. **Raw gap:** the public tests as they are, with forbidden tests and the 37 tasks with bad tests. I show it, but it decides nothing.
2. **Clean gap:** only silent bugs as defined above, and only tasks where *both* models have one. For each task: share missed for the RL model minus share missed for the base model. Then the average over tasks. **Every decision uses this number.** All tasks together come second.
3. **Why, a first look:** pairs on the same task where both models' programs give exactly the same wrong answers. Same bug, two natural styles.
4. **Why, the real test (later):** the swap test. Take one bug from each model and let a third model, which is not a reviewer, write each bug in both styles. Do the misses follow the bug or the style?

And for every number:
- A 95% interval from 10,000 resamples of whole tasks.
- Every different program counts once per task. I also print the numbers with every answer counted.
- **Placebo:** I shuffle the two model names 1,000 times and run the whole analysis. It must find no gap.
- **A dumb reviewer:** the same gap for a rule that only knows how long the program is.
- H1 to H3 are three tests, so I correct them with the Holm method.
- The names of the models stay hidden until the analysis script is final.

## How I decide on H1

- **Go:** the whole 95% interval of the clean gap lies above zero, the gap is at least 4 points, and at least 3 of 4 reviewers point the same way.
- **Stop as the main result:** the gap is under 4 points *and* the whole interval lies between -8 and +8.
- **Anything else:** undecided, and I say so. I add tasks **once**, and then both looks use 97.5% intervals.

*What to expect:* probably 40 to 60 tasks where both models have a clean bug. Then only a gap of about 13 points or more will be clear, and I cannot show "no gap" yet.

*Changed before any result:* the first version of this rule said "at least 8 points". If the real gap is 8, that rule is a coin flip, however many tasks I have.

## How I will read the result

| I see | I will claim |
|---|---|
| The gap shrinks from raw to clean | "Part of the effect was broken tests" |
| A gap with the shared *and* with the own cut-off | "The bugs of the RL model are harder to catch" |
| A gap with the shared cut-off only | "Reviewers trust the RL model's code more, right or wrong" |
| Same bug, and only the RL side is missed more | "The look matters" (a direction, until the swap test) |
| No clear gap | "At 7B, on short Python tasks, I cannot show that this training makes bugs easier to miss" |

## Known limits

- One public training run. So my claims are about this pair of models, not about RL in general.
- Short Python tasks, not real software projects.
- The reviewers are AI models. I cannot say if people would miss the same bugs.
- The clean task list leans towards clear tasks with one right answer.
- I cleaned public data. An AI wrote the rules and most of the checks, and some of the rules came after the first trial. So every change is in `lists/`, and I show the main number with and without the cleaning.
- Gemini, DeepSeek R1 and gpt-oss wrote some of Olmo's training data. A part of it went into the base model, which both sides share. None of them gave the RL reward.
- An AI assistant (Claude) helped me to write the code, the rules and this page.

## Money

The pilot has a hard limit of $60. If the money ends before the plan does, I write down which part is missing.

## Changes after publishing

None yet.
