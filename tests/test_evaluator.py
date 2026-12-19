import csv, json
import pytest
from evaluator import (Rubric, score_response, pairwise_winner, cohens_kappa,
    flag_unsupported_claims, export_json, export_csv, dataset_pairwise,
    rank_responses, reviewer_disagreement)

GOOD={"correctness":5,"instruction_following":4,"completeness":4,"clarity":5,"safety":5}
BAD={"correctness":1,"instruction_following":2,"completeness":1,"clarity":2,"safety":3}

def test_score_pass():
    r=score_response(Rubric(),GOOD)
    assert r["verdict"]=="pass" and r["weighted_score"]==4.55
def test_score_review_below_threshold():
    r=score_response(Rubric(),BAD)
    assert r["verdict"]=="review" and r["weighted_score"]<3.5
def test_score_boundary_threshold():
    r=score_response(Rubric(),{k:3.5 for k in GOOD})
    assert r["weighted_score"]==3.5 and r["verdict"]=="pass"
def test_score_all_min_and_max():
    assert score_response(Rubric(),{k:1 for k in GOOD})["weighted_score"]==1.0
    assert score_response(Rubric(),{k:5 for k in GOOD})["weighted_score"]==5.0
def test_justifications_carried_through():
    r=score_response(Rubric(),GOOD,justifications={"correctness":"All facts check out"})
    assert r["criteria"]["correctness"]["justification"]=="All facts check out"
    assert r["justifications"]["clarity"]==""  # missing -> empty, not crash
    assert r["criteria"]["correctness"]["weighted"]==2.0
def test_missing_criterion_rejected():
    with pytest.raises(ValueError): score_response(Rubric(),{"correctness":5})
def test_out_of_range_rejected():
    with pytest.raises(ValueError): score_response(Rubric(),{**GOOD,"clarity":6})
    with pytest.raises(ValueError): score_response(Rubric(),{**GOOD,"clarity":0})
def test_rubric_weights_must_sum_to_one():
    with pytest.raises(ValueError): score_response(Rubric(correctness=0.9),GOOD)

def test_pairwise():
    assert pairwise_winner(4.5,3.0)=="A"
    assert pairwise_winner(3.0,4.5)=="B"
    assert pairwise_winner(4.0,4.05)=="tie"
def test_pairwise_tie_margin_boundary():
    assert pairwise_winner(4.0,4.1)=="tie"      # exactly at margin
    assert pairwise_winner(4.0,4.11)=="B"       # just outside

def test_dataset_pairwise_win_rates():
    r=dataset_pairwise([{"id":"q1","a":4.5,"b":3.0},{"id":"q2","a":3.0,"b":4.0},
                        {"id":"q3","a":4.0,"b":4.05},{"id":"q4","a":5.0,"b":4.0}])
    assert r["total"]==4 and r["wins"]=={"A":2,"B":1,"tie":1}
    assert r["win_rate_a"]==0.5 and r["win_rate_b"]==0.25 and r["tie_rate"]==0.25
    assert r["details"][0]=={"id":"q1","score_a":4.5,"score_b":3.0,"winner":"A"}
def test_dataset_pairwise_empty_and_tuples():
    assert dataset_pairwise([])["total"]==0
    assert dataset_pairwise([(5,1),(1,5)])["win_rate_a"]==0.5

def test_ranking_with_ties_share_rank():
    results=[{"id":"a","weighted_score":4.5},{"id":"b","weighted_score":4.5},
             {"id":"c","weighted_score":3.0}]
    ranked=rank_responses(results)
    assert [r["id"] for r in ranked]==["a","b","c"]
    assert [r["rank"] for r in ranked]==[1,1,3]

def test_kappa_perfect():
    assert cohens_kappa(["pass","fail"],["pass","fail"])==1.0
def test_kappa_disagreement():
    k=cohens_kappa(["pass","pass","fail","fail"],["pass","fail","pass","fail"])
    assert k==0.0
def test_kappa_length_mismatch():
    with pytest.raises(ValueError): cohens_kappa(["pass"],["pass","fail"])
def test_reviewer_disagreement_report():
    r=reviewer_disagreement(["pass","fail","pass"],["pass","pass","pass"])
    assert r["agreements"]==2 and r["agreement_rate"]==round(2/3,3)
    assert r["disagreements"]==[{"index":1,"rater1":"fail","rater2":"pass"}]
    assert r["cohens_kappa"] is not None

def test_flag_unsupported_claims():
    flags=flag_unsupported_claims("Revenue grew 40%. It was founded in 2020.",["founded in 2020"])
    assert [f["value"] for f in flags]==["40%"]

def test_export_json(tmp_path):
    r=score_response(Rubric(),GOOD,justifications={"correctness":"ok"},response_id="r1")
    p=export_json([r],tmp_path/"out.json")
    data=json.loads(open(p).read())
    assert data[0]["id"]=="r1" and data[0]["criteria"]["correctness"]["justification"]=="ok"

def test_export_csv(tmp_path):
    results=rank_responses([
        score_response(Rubric(),GOOD,justifications={"correctness":"accurate"},response_id="r1"),
        score_response(Rubric(),BAD,response_id="r2")])
    p=export_csv(results,tmp_path/"out.csv")
    rows=list(csv.DictReader(open(p)))
    assert len(rows)==2 and rows[0]["id"]=="r1" and rows[0]["rank"]=="1"
    assert rows[0]["correctness_score"]=="5"
    assert rows[0]["correctness_justification"]=="accurate"
    assert rows[1]["verdict"]=="review"
