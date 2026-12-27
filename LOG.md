# Log

One entry a day, newest on top. Three lines are enough.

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
