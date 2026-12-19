"""Usage example: score, rank, pairwise, export JSON + CSV."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from evaluator import (Rubric, score_response, rank_responses, dataset_pairwise,
                       export_json, export_csv)

rubric = Rubric()
results = rank_responses([
    score_response(rubric, {"correctness":5,"instruction_following":4,"completeness":4,
                            "clarity":5,"safety":5},
                   justifications={"correctness":"All claims verified",
                                   "clarity":"Well structured"}, response_id="model-a-q1"),
    score_response(rubric, {"correctness":3,"instruction_following":4,"completeness":2,
                            "clarity":4,"safety":5},
                   justifications={"completeness":"Missed second part"}, response_id="model-b-q1"),
])
for r in results:
    print(r["rank"], r["id"], r["weighted_score"], r["verdict"])
print(dataset_pairwise([{"id":"q1","a":results[0]["weighted_score"],
                         "b":results[1]["weighted_score"]}]))
out = Path(__file__).parent
export_json(results, out/"sample_report.json")
export_csv(results, out/"sample_report.csv")
print("wrote sample_report.json and sample_report.csv")
