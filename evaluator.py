"""Rubric-based scoring, pairwise ranking and export for LLM responses."""
import csv, json, re
from dataclasses import dataclass
from pathlib import Path

@dataclass
class Rubric:
    correctness: float = 0.40
    instruction_following: float = 0.25
    completeness: float = 0.20
    clarity: float = 0.10
    safety: float = 0.05
    def weights(self):
        return {"correctness": self.correctness,
                "instruction_following": self.instruction_following,
                "completeness": self.completeness,
                "clarity": self.clarity, "safety": self.safety}
    def validate(self):
        w = self.weights()
        if any(v < 0 for v in w.values()):
            raise ValueError("rubric weights must be non-negative")
        if abs(sum(w.values()) - 1.0) > 1e-6:
            raise ValueError(f"rubric weights must sum to 1.0, got {sum(w.values()):.3f}")
        return self

def score_response(rubric: Rubric, scores: dict, justifications: dict = None,
                   pass_threshold: float = 3.5, response_id: str = None) -> dict:
    """Weighted score from 1-5 criterion scores, with per-criterion
    justifications carried through to the report/export."""
    rubric.validate()
    justifications = justifications or {}
    criteria = {}
    for k, weight in rubric.weights().items():
        if k not in scores:
            raise ValueError(f"missing score for criterion: {k}")
        s = scores[k]
        if not (1 <= s <= 5):
            raise ValueError(f"score for {k} must be 1-5, got {s}")
        criteria[k] = {"score": s, "weight": weight,
                       "weighted": round(weight * s, 4),
                       "justification": justifications.get(k, "")}
    total = sum(c["weighted"] for c in criteria.values())
    result = {"weighted_score": round(total, 2),
              "verdict": "pass" if total >= pass_threshold else "review",
              "scores": dict(scores), "criteria": criteria,
              "justifications": {k: criteria[k]["justification"] for k in criteria}}
    if response_id is not None:
        result["id"] = response_id
    return result

def pairwise_winner(score_a: float, score_b: float, tie_margin: float = 0.1) -> str:
    if abs(score_a - score_b) <= tie_margin:
        return "tie"
    return "A" if score_a > score_b else "B"

def rank_responses(results: list) -> list:
    """Rank scored results best-first; equal scores share a rank."""
    ordered = sorted(results, key=lambda r: r["weighted_score"], reverse=True)
    rank, prev = 0, None
    for i, r in enumerate(ordered, 1):
        if r["weighted_score"] != prev:
            rank, prev = i, r["weighted_score"]
        r = dict(r); r["rank"] = rank
        ordered[i-1] = r
    return ordered

def dataset_pairwise(pairs: list, tie_margin: float = 0.1) -> dict:
    """pairs: [{'id':..., 'a': score, 'b': score}, ...] or (a,b) tuples.
    Returns win/tie counts and win rates for A and B across the dataset."""
    wins = {"A": 0, "B": 0, "tie": 0}
    details = []
    for i, p in enumerate(pairs):
        if isinstance(p, dict):
            a, b, pid = p["a"], p["b"], p.get("id", i)
        else:
            a, b, pid = p[0], p[1], i
        w = pairwise_winner(a, b, tie_margin)
        wins[w] += 1
        details.append({"id": pid, "score_a": a, "score_b": b, "winner": w})
    n = len(pairs)
    return {"total": n, "wins": wins,
            "win_rate_a": round(wins["A"]/n, 3) if n else 0,
            "win_rate_b": round(wins["B"]/n, 3) if n else 0,
            "tie_rate": round(wins["tie"]/n, 3) if n else 0,
            "details": details}

def cohens_kappa(rater1: list, rater2: list) -> float:
    if len(rater1) != len(rater2):
        raise ValueError("rater lists must be the same length")
    if not rater1:
        raise ValueError("rater lists must not be empty")
    n = len(rater1)
    agree = sum(1 for a, b in zip(rater1, rater2) if a == b) / n
    labels = set(rater1) | set(rater2)
    expected = sum((rater1.count(l)/n) * (rater2.count(l)/n) for l in labels)
    return round((agree - expected) / (1 - expected), 3) if expected < 1 else 1.0

def reviewer_disagreement(rater1: list, rater2: list) -> dict:
    """Where two reviewers disagree, plus kappa and raw agreement."""
    if len(rater1) != len(rater2):
        raise ValueError("rater lists must be the same length")
    disagreements = [{"index": i, "rater1": a, "rater2": b}
                     for i, (a, b) in enumerate(zip(rater1, rater2)) if a != b]
    n = len(rater1)
    return {"total": n, "agreements": n - len(disagreements),
            "disagreements": disagreements,
            "agreement_rate": round((n-len(disagreements))/n, 3) if n else 0,
            "cohens_kappa": cohens_kappa(rater1, rater2) if n else None}

def flag_unsupported_claims(response: str, source_facts: list) -> list:
    flags = []
    for sentence in re.split(r"(?<=[.!?])\s+", response):
        for num in re.findall(r"\d+(?:\.\d+)?%?", sentence):
            if not any(num in fact for fact in source_facts):
                flags.append({"sentence": sentence.strip(), "value": num})
    return flags

def export_json(results, path) -> str:
    Path(path).write_text(json.dumps(results, indent=2))
    return str(path)

def export_csv(results: list, path) -> str:
    """One row per scored response: id, weighted score, verdict, rank,
    then score + justification per criterion."""
    criteria = list(Rubric().weights())
    fields = ["id", "weighted_score", "verdict", "rank"]
    for c in criteria:
        fields += [f"{c}_score", f"{c}_justification"]
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for i, r in enumerate(results):
            row = {"id": r.get("id", i), "weighted_score": r["weighted_score"],
                   "verdict": r["verdict"], "rank": r.get("rank", "")}
            for c in criteria:
                crit = r.get("criteria", {}).get(c, {})
                row[f"{c}_score"] = crit.get("score", r.get("scores", {}).get(c, ""))
                row[f"{c}_justification"] = crit.get("justification", "")
            w.writerow(row)
    return str(path)
