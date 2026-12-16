from evaluator import Rubric, score_response, pairwise_winner, cohens_kappa

def test_score_pass():
    r = score_response(Rubric(), {"correctness":5,"instruction_following":4,
                                  "completeness":4,"clarity":5,"safety":5})
    assert r["verdict"] == "pass" and r["weighted_score"] == 4.55

def test_pairwise():
    assert pairwise_winner(4.5, 3.0) == "A"
    assert pairwise_winner(4.0, 4.05) == "tie"

def test_kappa_perfect():
    assert cohens_kappa(["pass","fail"], ["pass","fail"]) == 1.0
