# LLM Response Evaluator

A rubric-based toolkit for evaluating and ranking LLM responses, built from hands-on AI data work: response ranking, rubric scoring, and quality assurance for model outputs.

## Problem it solves
Comparing model answers by eye is slow and inconsistent. This toolkit scores each response against a weighted rubric, records why each criterion got its score, runs pairwise comparisons across a dataset, and exports structured JSON/CSV so evaluation decisions are auditable and repeatable across reviewers.

## What it does
- Weighted rubric scoring (correctness, instruction following, completeness, clarity, safety) with **per-criterion justifications** and input validation (weights must sum to 1.0, scores must be 1–5)
- Pairwise ranking (A vs B) with a tie margin, **dataset-level win rates**, and shared-rank handling for tied responses
- **JSON and CSV export** (one row per response: score, verdict, rank, per-criterion score + justification)
- Hallucination / unsupported-claim flags for human review
- Reviewer calibration: Cohen's kappa plus a disagreement report listing exactly where two reviewers differ

## Installation
```bash
git clone https://github.com/razaqbello/llm-response-evaluator
cd llm-response-evaluator
pip install -r requirements.txt   # pytest, for tests; the toolkit itself is stdlib-only
```

## Example
```python
from evaluator import Rubric, score_response, rank_responses, export_json, export_csv

result = score_response(
    Rubric(),
    {"correctness": 5, "instruction_following": 4, "completeness": 4,
     "clarity": 5, "safety": 5},
    justifications={"correctness": "All claims verified"},
    response_id="model-a-q1")
print(result["weighted_score"], result["verdict"])  # 4.55 pass
export_json([result], "report.json")
export_csv(rank_responses([result]), "report.csv")
```
Run `python examples/example.py` for a full worked example; sample outputs are in `examples/sample_report.json` and `examples/sample_report.csv`.

## Verified results
- Unit tests: 20 passed locally (`python -m pytest -q`), covering scoring boundaries, justifications, validation errors, pairwise ties (including the exact tie-margin boundary), dataset win rates, tied ranks, reviewer disagreement, and JSON/CSV export contents.
- GitHub Actions runs the tests and the example on every push.

## Stack
Python (stdlib only), JSON, CSV, pytest, GitHub Actions
