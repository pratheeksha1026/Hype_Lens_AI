def score_risk(content, market):
    # Transparent prototype heuristic; weights are configurable indicators, not calibrated probabilities.
    score=int(content.get("score",0))
    if market.get("status")=="available":
        if market.get("volume_signal")=="unusual": score+=10
        if market.get("price_signal")=="unusual": score+=8
    score=min(100,score)
    level="Low" if score<20 else "Moderate" if score<40 else "Elevated" if score<65 else "High"
    explanation=f"{level} indicative risk screening level. Score {score}/100 reflects configured content and available market indicators only; it is not a probability of fraud."
    return {"score":score,"level":level,"explanation":explanation}
