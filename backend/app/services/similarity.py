import re
from difflib import SequenceMatcher
STOP={"the","and","for","this","that","with","from","will","are","you","your","now","into","its","our","has","have","was","were","stock","share","shares"}
def normalize(text):
    return " ".join(re.findall(r"[a-z0-9]+", (text or "").lower()))
def tokens(text):
    return {w for w in normalize(text).split() if len(w)>2 and w not in STOP}
def similarity(a,b):
    na,nb=normalize(a),normalize(b)
    ta,tb=tokens(a),tokens(b)
    if not na or not nb:return 0.0
    jac=len(ta&tb)/len(ta|tb) if ta|tb else 0.0
    seq=SequenceMatcher(None,na,nb).ratio()
    # Hybrid lexical similarity; robust to small wording changes without claiming semantic certainty.
    return round(0.55*jac+0.45*seq,3)
def common_signals(posts):
    counts={}
    for p in posts:
        for s in (p.signals or []):
            name=s.get("name")
            if name: counts[name]=counts.get(name,0)+1
    return sorted(counts,key=counts.get,reverse=True)[:5]

def extract_ticker(text):
    match=re.search(r"(?:ticker|symbol)\s*[:=\-]?\s*\$?([A-Z][A-Z0-9.]{1,9})\b",text or "",re.I)
    if match:
        candidate=match.group(1).upper()
        if candidate not in {"THE","THIS","THAT","NOW","BUY","STOCK","SHARES","IS","TO","UP","ON","IN","AT","BY","OR","AN","AS","OF"}: return candidate
    match=re.search(r"\$([A-Z][A-Z0-9.]{1,9})\b",text or "")
    return match.group(1).upper() if match else ""
