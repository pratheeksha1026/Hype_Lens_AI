import re
try:
    import spacy
    NLP = spacy.load("en_core_web_sm")
except Exception:
    NLP = None

RULES = [
 ("Unrealistic profit promise", r"\b(guaranteed|risk[- ]free|sure[- ]shot)\b.{0,60}\b(profit|return|double|triple|money)\b|\b(double|triple)\b.{0,30}\b(in|within)\b.{0,20}\b(day|week)s?\b", 24,
  "Absolute or extraordinary returns are not credible without independently verifiable evidence."),
 ("Urgency / pressure", r"\b(buy now|buy immediately|act fast|before it'?s too late|last chance|don'?t miss out|limited time)\b", 16,
  "Urgency can pressure readers to act before checking evidence."),
 ("Unverified / insider claim", r"\b(insider news|insider information|secret tip|leaked news|confirmed breakout|confirmed news)\b", 18,
  "Claims of privileged or confirmed information require independent source verification."),
 ("Manipulative / crowd language", r"\b(everyone is buying|golden opportunity|multibagger|all investors|massive buying|big players are entering)\b", 14,
  "Crowd and promotional language can encourage herd behavior."),
 ("Certainty language", r"\b(100% sure|cannot lose|no risk|sure profit|guaranteed returns)\b", 18,
  "Investments carry risk; certainty language deserves scrutiny."),
 ("Promotional amplification", r"\b(rocket|to the moon|upper circuit|operator stock)\b", 8,
  "Promotional terms are contextual indicators, not proof of wrongdoing.")
]
def analyze_post(text, prior_posts=None):
    normalized = " ".join(text.lower().split())
    signals, raw_score = [], 0
    for label, pattern, weight, explanation in RULES:
        matches = list(re.finditer(pattern, normalized, re.I))
        if matches:
            evidences=[]
            for m in matches[:3]:
                evidences.append(normalized[max(0,m.start()-40):min(len(normalized),m.end()+40)])
            signals.append({"name":label,"weight":weight,"explanation":explanation,"evidence":evidences})
            raw_score += weight
    exclamations=len(re.findall(r"!{2,}", text))
    if exclamations:
        signals.append({"name":"Emphatic punctuation","weight":4,"explanation":"Repeated punctuation may amplify emotional pressure.","evidence":["Repeated exclamation marks found."]})
        raw_score += 4
    repeated=False
    if prior_posts:
        # Simple normalized similarity proxy; transparent and intentionally conservative.
        tokens=set(re.findall(r"\b[a-z]{3,}\b",normalized))
        for old in prior_posts:
            old_tokens=set(re.findall(r"\b[a-z]{3,}\b"," ".join(str(old).lower().split())))
            union=tokens|old_tokens
            if union and len(tokens&old_tokens)/len(union)>=0.8:
                repeated=True; break
    if repeated:
        signals.append({"name":"Repeated promotion similarity","weight":8,"explanation":"This post is highly similar to a prior post in the user's available history; similarity is not proof of coordinated promotion.","evidence":["Similarity threshold ≥ 0.80 against available history."]})
        raw_score += 8
    score=min(85,raw_score)
    return {"score":score,"signals":signals,"summary":(
      f"Detected {len(signals)} content indicator(s). Review the evidence and verify claims independently."
      if signals else "No configured language indicators were detected. This does not establish that the post is accurate or safe."),
      "nlp_backend":"spaCy available" if NLP else "pattern-based fallback"}
