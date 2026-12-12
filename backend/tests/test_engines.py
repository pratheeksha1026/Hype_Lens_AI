from app.services.nlp_engine import analyze_post
from app.services.risk_engine import score_risk
def test_hype_detected():
    r=analyze_post("Guaranteed profit, double money in 3 days! Buy immediately!!")
    assert r["score"]>0 and r["signals"]
def test_neutral_no_patterns():
    r=analyze_post("The company released its quarterly report today for investors.")
    assert r["score"]==0
def test_missing_market_does_not_add_score():
    c={"score":0}; m={"status":"unavailable"}
    assert score_risk(c,m)["score"]==0
def test_market_available_normal_no_extra():
    c={"score":12}; m={"status":"available","price_signal":"not_unusual","volume_signal":"not_unusual"}
    assert score_risk(c,m)["score"]==12
