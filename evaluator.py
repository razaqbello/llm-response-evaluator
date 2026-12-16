"""Rubric-based scoring and pairwise ranking for LLM responses."""
from dataclasses import dataclass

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

def score_response(rubric: Rubric, scores: dict, pass_threshold: float = 3.5) -> dict:
    """Weighted score from 1-5 criterion scores."""
    total = sum(rubric.weights()[k] * scores[k] for k in rubric.weights())
    return {"weighted_score": round(total, 2),
            "verdict": "pass" if total >= pass_threshold else "review",
            "scores": scores}

def pairwise_winner(score_a: float, score_b: float, tie_margin: float = 0.1) -> str:
    if abs(score_a - score_b) <= tie_margin:
        return "tie"
    return "A" if score_a > score_b else "B"

def cohens_kappa(rater1: list, rater2: list) -> float:
    """Inter-rater agreement for reviewer calibration."""
    n = len(rater1)
    agree = sum(1 for a, b in zip(rater1, rater2) if a == b) / n
    labels = set(rater1) | set(rater2)
    expected = sum((rater1.count(l)/n) * (rater2.count(l)/n) for l in labels)
    return round((agree - expected) / (1 - expected), 3) if expected < 1 else 1.0

def flag_unsupported_claims(response: str, source_facts: list) -> list:
    """Simple flag: sentences with numbers not present in source facts."""
    import re
    flags = []
    for sentence in re.split(r"(?<=[.!?])\s+", response):
        for num in re.findall(r"\d+(?:\.\d+)?%?", sentence):
            if not any(num in fact for fact in source_facts):
                flags.append({"sentence": sentence.strip(), "value": num})
    return flags
