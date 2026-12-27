# Log

One entry a day, newest on top. Three lines are enough.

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
