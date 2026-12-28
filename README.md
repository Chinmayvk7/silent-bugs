# silent-bugs

**Question:** do better-trained coding models leave bugs that reviewers miss, and why?

A *silent bug* is a program that passes every test you can see and is still wrong.

We compare two public models that differ only in training: the base model, and the same model after 2,000 steps of
reinforcement learning on code tests. Both get exactly the same prompt. See `models.json`.

What we expect, and how we decide, was written down before the real run: `PREDICTIONS.md`.

## Run it, in this order

| Step | Command | What it does |
|---|---|---|
| 0 | `uv sync`, then `uv run pytest -q` | installs everything and checks our own code. Docker must be running |
| 1 | `uv run make_tasks.py` | downloads the tasks, repairs lost powers, splits the tests into visible, hidden and forbidden ones |
| 2 | `uv run known_answers.py` | checks the checker: programs with a known truth must get the right verdict |
| 3 | `uv run practice.py && uv run run_tests.py practice && uv run gate1.py practice` | a full practice run with fake answers. No GPU, no cost |
| 4 | `uv run modal setup` (only once), then `uv run modal run sample.py` | real answers from both models on a rented GPU |
| 5 | `uv run run_tests.py trial && uv run gate1.py trial` | runs the programs, prints the Gate 1 numbers and a price forecast |
| 6 | `uv run read_answers.py trial` | makes a page with 5 answers from every pile, to read yourself |

The first trial failed Gate 1 (`LOG.md`, day 5). Its repeat has 40 fresh tasks: the same steps 4 to 6 with `--run trial2` and `trial2`. It passed.
The real run comes in three portions, `round1a` to `round1c`: again steps 4 to 6, with these names.

## Files

| File | Job |
|---|---|
| `make_tasks.py`, `limits.py`, `special_rules.py`, `lists/` | which tasks we use, with a reason for every task that we leave out |
| `prompts.py` | the exact text each model sees |
| `sample.py`, `worker.py` | ask a model for answers. `worker.py` works on any GPU machine, `sample.py` starts it on Modal |
| `run_tests.py`, `box.py`, `Dockerfile.box` | run the programs in a container with no network and no access to your files |
| `known_answers.py`, `tests/` | check our own code |
| `gate1.py`, `read_answers.py` | numbers, and a page to read |
| `LOG.md`, `COSTS.csv` | what we did and decided, and every dollar spent |

## Rules

- Model programs run only in the locked box, never directly on the laptop.
- Keys live in `.env`, which git ignores. Never in code, chat or screenshots.
- For runs longer than half an hour, use `uv run modal run --detach sample.py ...`, so that a sleeping laptop does not stop them.
  To fetch the answers afterwards: `uv run modal run sample.py --run NAME --only fetch`.
