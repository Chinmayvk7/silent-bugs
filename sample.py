"""Step 2. Get answers from the models on a rented GPU at Modal (modal.com). Nothing to install there, nothing to shut down.

First try:  uv run modal run sample.py                       20 trial tasks, 4 answers each, both models
Later:      uv run modal run sample.py --run short           all short tasks
Each model gets its own GPU, so they run at the same time.

Laptop asleep or offline? Modal stops a normal run. With --detach it goes on, but only for ONE model per command:
            uv run modal run --detach sample.py --models base        the same in a second window with --models rl
            uv run modal run sample.py --only fetch                  later: brings the answers of both to this laptop
"""
import csv
import datetime
import json
import sys
import time
import zlib
from pathlib import Path

import modal

# Price per second from modal.com/pricing (Dec 27, 2026). H200 costs almost twice as much as the A100 but should be more than
# twice as fast when it is full, so it is for the big runs. Always the same GPU for both models.
GPUS = {"A100-80GB": 0.000747, "H200": 0.001386, "B200": 0.002081, "H100": 0.001192, "L40S": 0.000553}
CORES, MEMORY = 2, 16  # we pay for what we reserve, or for what we use if that is more. So reserve little
CPU_AND_MEMORY = CORES * 0.0000131 + MEMORY * 0.00000222

app = modal.App("silent-bugs")
disk = modal.Volume.from_name("silent-bugs", create_if_missing=True)  # a cloud folder that stays after the run
image = (
    modal.Image.debian_slim(python_version="3.12")
    .uv_pip_install("vllm==0.35.0", "transformers==5.25.1", "hf-xet")  # both fixed: Olmo 3 runs through transformers
    .run_commands("vllm download-kernels || true")  # saves some minutes at every start
    .env({"HF_HUB_CACHE": "/disk/models"})  # download each model once, then reuse it
    .add_local_python_source("worker", "prompts")
)


@app.function(image=image, gpu="A100-80GB", cpu=CORES, memory=MEMORY * 1024, volumes={"/disk": disk},
              timeout=60 * 60, retries=0, scaledown_window=2)  # if Modal takes the machine away, it starts again by itself
def ask(name, model, tasks, run, n, max_tokens, minutes, gpu):
    import worker

    start = time.time()
    seed = zlib.crc32(run.encode()) % 100000  # another run name gives other answers, the same name gives the same ones
    info = worker.run(model["repo"], model["revision"], model["style"], tasks,
                      f"/disk/answers/answers_{run}_{name}.jsonl", n, max_tokens, seed=seed, minutes=minutes, after_save=disk.commit)
    if info["tokens"]:  # the bill stays on the cloud disk too, so it survives when the laptop is gone
        seconds, price = round(time.time() - start), GPUS[gpu] + CPU_AND_MEMORY
        bill = dict(name=name, run=run, gpu=gpu, started=round(start), seconds=seconds, price_per_second=price,
                    dollars=round(seconds * price, 2), **info)
        with open(f"/disk/answers/speed_{run}_{name}.jsonl", "a") as f:
            f.write(json.dumps(bill) + "\n")
    disk.commit()


@app.function(image=image, cpu=4, memory=8 * 1024, volumes={"/disk": disk}, timeout=30 * 60)
def download(model):  # no GPU, some cents: tests the image, the cloud disk and the download
    import transformers
    import vllm
    from huggingface_hub import snapshot_download

    snapshot_download(model["repo"], revision=model["revision"])
    disk.commit()
    return f"{model['repo']} is on the cloud disk. vllm {vllm.__version__}, transformers {transformers.__version__}"


def fetch(run, name):
    """Copy the answers and the bill of one model to this laptop. Costs nothing, and you can repeat it."""
    Path("data").mkdir(exist_ok=True)
    try:
        data = b"".join(disk.read_file(f"answers/answers_{run}_{name}.jsonl"))
    except FileNotFoundError:
        return print(f"{name}: no answer is on the cloud disk yet")
    Path(f"data/answers_{run}_{name}.jsonl").write_bytes(data)
    count = data.count(b"\n")
    print(f"{name}: {count} answers on this laptop")
    book = Path("data/speed.jsonl")
    known = book.read_text().splitlines() if book.exists() else []
    try:
        bills = b"".join(disk.read_file(f"answers/speed_{run}_{name}.jsonl")).decode().splitlines()
    except FileNotFoundError:  # the first run of this model is still going, or it broke
        return print(f"{name}: no bill yet, so this run is not finished")
    for line in bills:
        if line in known:
            continue  # written down before
        bill = json.loads(line)
        with open(book, "a") as f:
            f.write(line + "\n")
        with open("COSTS.csv", "a", newline="") as f:
            day = datetime.date.fromtimestamp(bill["started"])
            csv.writer(f).writerow([day, f"Modal {bill['gpu']}", f"{run} / {name}", f"{bill['dollars']:.2f}"])
        print(f"{name}: {bill['tokens']} tokens in {bill['seconds']} s, about ${bill['dollars']:.2f} of credit"
              + (f". {bill['left']} questions left: start the same command again" if bill["left"] else ""))


@app.local_entrypoint()
def main(run: str = "trial", models: str = "base,rl", n: int = 4, max_tokens: int = 16384, gpu: str = "A100-80GB",
         tasks: str = "", minutes: int = 45, limit: int = 0, only: str = ""):
    known, names = json.load(open("models.json")), models.split(",")
    if only == "download":
        return print(*download.map([known[name] for name in names]), sep="\n")
    if only == "fetch":
        return [fetch(run, name) for name in names] and None
    if len(names) > 1 and {"--detach", "-d"} & set(sys.argv):  # Modal keeps only the last started model alive
        sys.exit("With --detach, start one model per command: --models base, and in a second window --models rl")
    questions = [{k: t[k] for k in ("id", "question")}
                 for t in map(json.loads, open(tasks or f"data/tasks_{run}.jsonl", encoding="utf-8"))]
    questions = questions[:limit or None]
    price = GPUS[gpu] + CPU_AND_MEMORY
    print(f"{len(questions)} questions x {n} answers x {len(names)} models on {gpu}, "
          f"at most ${len(names) * (minutes + 15) * 60 * price:.2f}")  # 15 minutes to load the model and to save
    paid = ask.with_options(gpu=gpu, timeout=(minutes + 15) * 60)
    calls = [paid.spawn(name, known[name], questions, run, n, max_tokens, minutes, gpu) for name in names]
    for name, call in zip(names, calls):
        try:
            call.get()
        except Exception as e:  # an error in one model must not stop the other one
            print(f"{name} FAILED ({type(e).__name__}: {e}). Finished questions are safe on the cloud disk: --only fetch")
            continue
        fetch(run, name)
        print(f"{name}: {len(questions) * n} answers wanted")
    print(f"Next: uv run run_tests.py {run}")
