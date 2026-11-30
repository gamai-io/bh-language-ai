# Changelog

## 0.1.0 — 2026-11-30

- First index of the [BH-Language-AI](https://huggingface.co/BH-Language-AI) organisation: 39 models and 45
  datasets, each with a one-line description taken from its card.
- `tools/index_models.py` regenerates the README from the Hugging Face API; CI fails when the file is stale, so the
  index cannot drift from the organisation it points at.
- States what the models are not: not a benchmark result, not independently evaluated, not a service.
