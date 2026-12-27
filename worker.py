"""Ask ONE model for answers. Runs on any machine with a big enough GPU and vLLM (Modal, RunPod, a lab server).

You can stop it and start it again: it keeps every question that has all its answers and asks the others again.
"""
import argparse
import json
import os
import time
import zlib
from pathlib import Path

from prompts import STYLES


def keep_complete(out_path, n, settings):
    """Clean the old answer file. Only questions with all n answers stay. Half lines, doubles and half-done questions go."""
    kept = {}
    for line in open(out_path, encoding="utf-8") if out_path.exists() else []:
        try:
            row = json.loads(line)
        except ValueError:
            continue  # the machine died while it wrote this line
        other = {k: (row.get(k), v) for k, v in settings.items() if row.get(k) != v}
        if other:  # mixing old and new settings would be invisible later
            raise ValueError(f"{out_path} was made with other settings (old, new): {other}. Use another --run name.")
        kept.setdefault(row["id"], {})[row["sample"]] = json.dumps(row) + "\n"
    kept = {i: rows for i, rows in kept.items() if len(rows) == n}
    clean = out_path.with_suffix(".tmp")
    clean.write_text("".join(rows[k] for rows in kept.values() for k in sorted(rows)), encoding="utf-8")
    os.replace(clean, out_path)
    return set(kept)


def run(repo, revision, style, tasks, out_path, n, max_tokens, temperature=1.0, seed=1, minutes=1e9,
        after_save=lambda: None, **engine_settings):
    """tasks = [{"id", "question"}, ...]. Writes one line per answer. Returns speed numbers for the price forecast."""
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    settings = dict(repo=repo, revision=revision, style=style, temperature=temperature, seed=seed, max_tokens=max_tokens, n=n)
    done = keep_complete(out_path, n, settings)
    todo = [t for t in tasks if t["id"] not in done]
    print(f"{repo}: {len(done)} questions already done, {len(todo)} to go", flush=True)
    if not todo:
        return dict(load_seconds=0, answer_seconds=0, tokens=0, left=0)  # do not load the model for nothing
    from vllm import LLM, SamplingParams
    from vllm.sampling_params import RequestOutputKind

    start = time.time()
    llm = LLM(model=repo, revision=revision, tokenizer_revision=revision, seed=seed,
              **{"dtype": "bfloat16", "max_model_len": max_tokens + 3072, "gpu_memory_utilization": 0.92, **engine_settings})
    load_seconds = time.time() - start
    engine, asked = llm.llm_engine, {}
    for t in todo:  # give the GPU all questions at once, so it is never half empty while it waits for one slow answer
        how = SamplingParams(
            n=n,                      # so many different answers to every question
            temperature=temperature,  # some variety. 0 would give the same answer every time
            max_tokens=max_tokens,    # an answer that hits this wall counts as "not finished"
            seed=zlib.crc32(f"{seed}/{t['id']}".encode()),  # every question gets its own luck, not the same dice for all
            stop_token_ids=[100265],  # <|im_end|>. The other end token, <|endoftext|>, is the model's default
            skip_special_tokens=False,
            output_kind=RequestOutputKind.FINAL_ONLY,  # one result per question, when all its answers are ready
        )
        asked[engine.add_request(t["id"], STYLES[style](t["question"]), how)] = asked[t["id"]] = t
    start = saved = time.time()
    tokens, ready = 0, 0
    while engine.has_unfinished_requests() and time.time() - start < minutes * 60:
        for result in engine.step():
            if not result.finished:
                continue
            rows = [dict(id=asked[result.request_id]["id"], sample=a.index, text=a.text, finished=a.finish_reason == "stop",
                         why=a.finish_reason, stopped_by=a.stop_reason, tokens=len(a.token_ids), prompt_tokens=len(result.prompt_token_ids), **settings)
                    for a in result.outputs]
            with open(out_path, "a", encoding="utf-8") as f:  # save every question as soon as it is ready
                f.write("".join(json.dumps(r) + "\n" for r in rows))
            tokens, ready = tokens + sum(r["tokens"] for r in rows), ready + 1
        if time.time() - saved > 60:
            after_save()  # on Modal: save to the cloud disk, once a minute
            saved = time.time()
            print(f"{ready}/{len(todo)} questions, {tokens} tokens, {saved - start:.0f} s", flush=True)
    after_save()
    if ready < len(todo):
        print(f"TIME IS UP: {len(todo) - ready} questions left. Run the same command again to go on.", flush=True)
    return dict(load_seconds=round(load_seconds), answer_seconds=round(time.time() - start), tokens=tokens, left=len(todo) - ready)


if __name__ == "__main__":  # for a rented server; Modal calls run() directly
    p = argparse.ArgumentParser()
    p.add_argument("model", help="a name from models.json, such as base or rl")
    p.add_argument("--tasks", default="data/tasks_trial.jsonl")
    p.add_argument("--run", default="trial")
    p.add_argument("--n", type=int, default=4)
    p.add_argument("--max-tokens", type=int, default=16384)
    a = p.parse_args()
    m = json.load(open("models.json"))[a.model]
    tasks = [json.loads(line) for line in open(a.tasks, encoding="utf-8")]
    out = f"data/answers_{a.run}_{a.model}.jsonl"
    print(run(m["repo"], m["revision"], m["style"], tasks, out, a.n, a.max_tokens))
