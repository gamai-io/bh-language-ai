#!/usr/bin/env python3
"""Regenerate README.md from the Hugging Face API, so the index cannot silently rot.

    python3 tools/index_models.py            # rewrites README.md
    python3 tools/index_models.py --check     # exit 1 when README is stale

The token is only needed for rate limits; every card read here is public.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import pathlib
import re
import sys
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[1]
API = "https://huggingface.co/api"
WEB = "https://huggingface.co"


def get(url: str) -> dict:
    with urllib.request.urlopen(url, timeout=60) as response:
        return json.loads(response.read())


def title(kind: str, repo: str) -> str:
    prefix = "datasets/" if kind == "dataset" else ""
    try:
        with urllib.request.urlopen("%s/%sBH-Language-AI/%s/raw/main/README.md" % (WEB, prefix, repo),
                                    timeout=60) as response:
            text = response.read().decode("utf-8")
    except Exception:
        return ""
    match = re.search(r"^#\s+(.+)$", text, re.M)
    if not match:
        return ""
    value = re.sub(r"[✅\s]+(OBJAVLJEN|PRODUKCIJA|DRAFT|WIP)", "", match.group(1))
    return re.sub(r"\s+", " ", value).strip(" —-|")


def collect() -> dict:
    models = [m["id"].split("/", 1)[1] for m in get("%s/models?author=BH-Language-AI&limit=200" % API)]
    datasets = [d["id"].split("/", 1)[1] for d in get("%s/datasets?author=BH-Language-AI&limit=200" % API)]
    out = {"models": [], "datasets": []}
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        futures = {pool.submit(title, "model", name): ("models", name) for name in models}
        futures.update({pool.submit(title, "dataset", name): ("datasets", name) for name in datasets})
        for future, (kind, name) in futures.items():
            out[kind].append({"name": name, "title": future.result()})
    for kind in out:
        out[kind].sort(key=lambda item: item["name"])
    return out


def render(index: dict) -> str:
    lines = ["# BH-Language-AI — the model and dataset index, on GitHub", "",
             "The Bosnian language work is published on Hugging Face, not here: weights do not belong in a git",
             "repository and a pointer that rots is worse than none. This repository is the **index**: every model",
             "and dataset with a one-line description, so a reader can find them from GitHub.", "",
             "*Generated from the Hugging Face API; `tools/index_models.py` regenerates it.*", "",
             "## Organisations and accounts", "", "| where | what |", "|---|---|",
             "| [BH-Language-AI](https://huggingface.co/BH-Language-AI) | %d models, %d datasets: the Bosnian LLM, "
             "agent, vision and speech line |" % (len(index["models"]), len(index["datasets"])),
             "| [renatoschust](https://huggingface.co/renatoschust) | the GAMA line: GGUF builds, LoRA adapters, "
             "agent datasets |", "", "## Models (%d)" % len(index["models"]), "", "| model | what it is |",
             "|---|---|"]
    for row in index["models"]:
        lines.append("| [`%s`](https://huggingface.co/BH-Language-AI/%s) | %s |"
                     % (row["name"], row["name"], row["title"] or "—"))
    lines += ["", "## Datasets (%d)" % len(index["datasets"]), "", "| dataset | what it is |", "|---|---|"]
    for row in index["datasets"]:
        lines.append("| [`%s`](https://huggingface.co/datasets/BH-Language-AI/%s) | %s |"
                     % (row["name"], row["name"], row["title"] or "—"))
    lines += ["", "## What these are not", "",
              "- Not a benchmark result: the cards report training, not measured quality. The measured work lives in",
              "  [`agentmujo-training`](https://github.com/gamai-io/agentmujo-training) and",
              "  [`agent-authz-bench`](https://github.com/gamai-io/agent-authz-bench).",
              "- Not independently evaluated: the Bosnian evaluation set (BCS, 90 items) was written by the guard's",
              "  author and is labelled a development set in",
              "  [`gamai-guard/docs/BCS_EVAL.md`](https://github.com/gamai-io/gamai-guard/blob/main/docs/BCS_EVAL.md).",
              "- Not a service: weights are published; no hosted endpoint, no SLA.", "",
              "## Licence", "",
              "Per card. Most are Apache-2.0 or the base model's licence carried through; the `bh-*` fine-tunes "
              "inherit their base.", ""]
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    fresh = render(collect())
    current = (ROOT / "README.md").read_text(encoding="utf-8") if (ROOT / "README.md").exists() else ""
    if args.check:
        if fresh != current:
            print("README.md is stale: run python3 tools/index_models.py")
            return 1
        print("index matches the Hugging Face organisation")
        return 0
    (ROOT / "README.md").write_text(fresh, encoding="utf-8")
    print("README.md rewritten")
    return 0


if __name__ == "__main__":
    sys.exit(main())
