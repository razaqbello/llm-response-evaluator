# LLM Response Evaluator

A rubric-based toolkit for evaluating and ranking LLM responses, built from hands-on AI data work: response ranking, rubric scoring, and quality assurance for model outputs.

## Problem it solves
Comparing model answers by eye is slow and inconsistent. This toolkit scores each response against a weighted rubric (correctness, instruction following, completeness, clarity, safety), runs pairwise comparisons to pick a winner, and exports structured JSON so evaluation decisions are auditable and repeatable across reviewers.

## What it does
- Weighted rubric scoring with per-criterion justification fields
- Pairwise ranking (A vs B) with win-rate aggregation across a dataset
- Hallucination and unsupported-claim flags for human review
- Inter-rater agreement check (Cohen's kappa) for reviewer calibration
- JSON/CSV export for downstream analysis

## Example
```python
from evaluator import Rubric, score_response, pairwise_winner

rubric = Rubric(correctness=0.4, instruction_following=0.25,
                completeness=0.2, clarity=0.1, safety=0.05)
result = score_response(rubric, {"correctness": 5, "instruction_following": 4,
                                 "completeness": 4, "clarity": 5, "safety": 5})
print(result)  # {'weighted_score': 4.55, 'verdict': 'pass'}
```

## Stack
Python, Claude API, JSON, pytest
