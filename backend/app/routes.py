from flask import Blueprint, request, jsonify, session, current_app, send_from_directory, url_for
from .extensions import db, bcrypt, limiter
from .models import User, Analysis, CommunityPost, CommunityComment, CommunityConfirmation, CommunityReport, CommunityCampaign, CommunityCampaignPost, CommunityAlert
from .services.nlp_engine import analyze_post
from .services.financial_service import get_market_snapshot, verify_claims
from .services.risk_engine import score_risk
from .services.ocr_service import extract_text, validate_image
from .services.similarity import similarity, common_signals, extract_ticker
from sqlalchemy.exc import IntegrityError
import os, uuid, re
api=Blueprint("api",__name__,url_prefix="/api")
def current_user():
    uid=session.get("user_id")
    return db.session.get(User,uid) if uid else None
def auth_required():
    user=current_user()
    if not user: return None, (jsonify({"error":"Authentication required."}),401)
    return user,None
@api.post("/register")
def register():
    data=request.get_json(silent=True) or {}
    username=(data.get("username") or "").strip()
    email=(data.get("email") or "").strip().lower()
    password=data.get("password") or ""
    if len(username)<3 or len(username)>40 or "@" not in email or len(password)<8:
        return jsonify({"error":"Provide username (3–40 chars), valid email, and password (at least 8 chars)."}),400
    if User.query.filter((User.username==username)|(User.email==email)).first():
        return jsonify({"error":"Username or email already registered."}),409
    user=User(username=username,email=email,password_hash=bcrypt.generate_password_hash(password).decode())
    db.session.add(user); db.session.commit()
    session["user_id"]=user.id
    return jsonify({"id":user.id,"username":user.username}),201
@api.post("/login")
@limiter.limit("10 per minute")
def login():
    data=request.get_json(silent=True) or {}
    user=User.query.filter_by(email=(data.get("email") or "").strip().lower()).first()
    if not user or not bcrypt.check_password_hash(user.password_hash,data.get("password") or ""):
        return jsonify({"error":"Invalid credentials."}),401
    session.clear(); session["user_id"]=user.id
    return jsonify({"id":user.id,"username":user.username})
@api.post("/logout")
def logout():
    session.clear(); return jsonify({"message":"Logged out."})
@api.get("/me")
def me():
    user=current_user()
    return jsonify({"authenticated":bool(user),"username":user.username if user else None})
@api.post("/analyze")
@limiter.limit("20 per hour")
def analyze():
    user,err=auth_required()
    if err:return err
    data=request.get_json(silent=True) or {}
    text=(data.get("text") or "").strip(); symbol=(data.get("ticker") or "").strip().upper()
    if len(text)<12:return jsonify({"error":"Enter at least 12 characters of stock-related content."}),400
    if len(text)>5000:return jsonify({"error":"Text must be 5,000 characters or fewer."}),400
    prior=[a.submitted_text for a in Analysis.query.filter_by(user_id=user.id).order_by(Analysis.created_at.desc()).limit(20)]
    content=analyze_post(text,prior)
    market=get_market_snapshot(symbol) if symbol else {"status":"not_requested","message":"No ticker supplied."}
    claims=verify_claims(symbol) if symbol else {"status":"not_requested","explanation":"No ticker supplied."}
    risk=score_risk(content,market)
    explanation=risk["explanation"]+" "+content["summary"]
    record=Analysis(user_id=user.id,stock_symbol=symbol,submitted_text=text,risk_level=risk["level"],risk_score=risk["score"],
       detected_signals=content["signals"],financial_verification_results={"market":market,"claims":claims},explanation=explanation)
    db.session.add(record);db.session.commit()
    return jsonify({"id":record.id,"risk_score":risk["score"],"risk_level":risk["level"],"explanation":explanation,
      "content_analysis":content,"market":market,"claims":claims,"disclaimer":"Educational screening only. Indicators are not proof of fraud, manipulation, or investment advice."})
@api.get("/dashboard")
def dashboard():
    user,err=auth_required()
    if err:return err
    rows=Analysis.query.filter_by(user_id=user.id).all()
    counts={level:sum(1 for a in rows if a.risk_level==level) for level in ["Low","Moderate","Elevated","High"]}
    return jsonify({"total":len(rows),"risk_counts":counts,"recent":[serialize(a) for a in sorted(rows,key=lambda x:x.created_at,reverse=True)[:8]]})
def serialize(a):
    return {"id":a.id,"ticker":a.stock_symbol,"risk_level":a.risk_level,"risk_score":a.risk_score,"created_at":a.created_at.isoformat(),"submitted_text":a.submitted_text,"signals":a.detected_signals,"verification":a.financial_verification_results,"explanation":a.explanation}
@api.get("/history")
def history():
    user,err=auth_required()
    if err:return err
    q=Analysis.query.filter_by(user_id=user.id)
    symbol=request.args.get("symbol","").strip().upper()
    level=request.args.get("risk","").strip()
    if symbol:q=q.filter(Analysis.stock_symbol==symbol)
    if level:q=q.filter(Analysis.risk_level==level)
    return jsonify([serialize(a) for a in q.order_by(Analysis.created_at.desc()).limit(200).all()])
@api.get("/history/<int:analysis_id>")
def history_detail(analysis_id):
    user,err=auth_required()
    if err:return err
    a=Analysis.query.filter_by(id=analysis_id,user_id=user.id).first()
    if not a:return jsonify({"error":"Report not found."}),404
    return jsonify(serialize(a))
@api.delete("/history/<int:analysis_id>")
def delete_history(analysis_id):
    user,err=auth_required()
    if err:return err
    a=Analysis.query.filter_by(id=analysis_id,user_id=user.id).first()
    if not a:return jsonify({"error":"Report not found."}),404
    db.session.delete(a);db.session.commit();return jsonify({"message":"Report deleted."})
@api.get("/financial-data/<symbol>")
def financial_data(symbol):
    return jsonify(get_market_snapshot(symbol))


def _risk_for_text(text, symbol=""):
    content=analyze_post(text, [])
    market=get_market_snapshot(symbol) if symbol else {"status":"not_requested","message":"No ticker supplied."}
    risk=score_risk(content,market)
    return content,risk

def _post_json(p, include_body=False):
    data={"id":p.id,"title":p.title,"ticker":p.stock_symbol,"author":p.author.username if p.author else "Community member",
      "user_id":p.user_id,"platform":p.platform,"description":p.description,"created_at":p.created_at.isoformat(),
      "risk_score":p.risk_score,"risk_level":p.risk_level,"signals":p.signals or [],
      "comments_count":len(p.comments),"confirmations_count":len(p.confirmations),"reports_count":len(p.reports),
      "image_url":url_for("api.community_image",filename=os.path.basename(p.image_path),_external=False) if p.image_path else None}
    if include_body:
      data.update({"content":p.content,"ocr_text":p.ocr_text,"explanation":p.explanation,
       "comments":[{"id":c.id,"body":c.body,"author":c.author.username if c.author else "Member","created_at":c.created_at.isoformat()} for c in sorted(p.comments,key=lambda x:x.created_at)],
       "confirmed_by_me":bool(current_user() and any(c.user_id==current_user().id for c in p.confirmations))})
    return data

@api.post("/analyze-image")
@limiter.limit("10 per hour")
def analyze_image():
    user,err=auth_required()
    if err:return err
    f=request.files.get("image")
    if not f:return jsonify({"error":"Choose an image to analyze."}),400
    try: text=extract_text(f)
    except ValueError as e:return jsonify({"error":str(e)}),400
    symbol=(request.form.get("ticker") or "").strip().upper()
    if len(text)>5000:text=text[:5000]
    if not symbol: symbol=extract_ticker(text)
    content,risk=_risk_for_text(text,symbol)
    market=get_market_snapshot(symbol) if symbol else {"status":"not_requested","message":"No ticker supplied."}
    claims=verify_claims(symbol) if symbol else {"status":"not_requested","explanation":"No ticker supplied."}
    explanation=risk["explanation"]+" "+content["summary"]
    record=Analysis(user_id=user.id,stock_symbol=symbol,submitted_text=text,risk_level=risk["level"],risk_score=risk["score"],
      detected_signals=content["signals"],financial_verification_results={"market":market,"claims":claims},explanation=explanation)
    db.session.add(record);db.session.commit()
    return jsonify({"id":record.id,"ticker":symbol,"extracted_text":text,"risk_score":risk["score"],"risk_level":risk["level"],
      "explanation":explanation,"content_analysis":content,"market":market,"claims":claims,
      "recommended_verification_steps":["Check the issuer's official exchange filings and announcements on NSE/BSE.","Verify whether the person making the recommendation is appropriately registered with the relevant regulator.","Compare promised returns and timelines with independently available company information.","Do not act on urgency, insider-tip claims, or guaranteed-return language; seek independent advice."],
      "disclaimer":"OCR may contain errors. Verify extracted text and all claims independently. Educational screening only."})

@api.post("/community/posts")
@limiter.limit("15 per hour")
def create_community_post():
    user,err=auth_required()
    if err:return err
    title=(request.form.get("title") or "").strip()
    symbol=(request.form.get("ticker") or "").strip().upper()
    content=(request.form.get("content") or "").strip()
    description=(request.form.get("description") or "").strip()
    platform=(request.form.get("platform") or "Other").strip()[:40]
    f=request.files.get("image")
    ocr=""
    if not title or len(title)>180:return jsonify({"error":"A title of up to 180 characters is required."}),400
    if len(content)>5000 or len(description)>2000:return jsonify({"error":"Post text is too long."}),400
    if f and f.filename:
      try: validate_image(f)
      except ValueError as e:return jsonify({"error":str(e)}),400
      try: ocr=extract_text(f)
      except ValueError as e:
        if not content:return jsonify({"error":str(e)}),400
        ocr=""  # Keep manual text usable if OCR is unavailable or unreadable.
      if not content:content=ocr
    if len(content)<12:return jsonify({"error":"Add at least 12 characters of text or upload a readable screenshot."}),400
    if not re.fullmatch(r"[A-Z0-9.^=_-]{0,20}",symbol):return jsonify({"error":"Ticker format is invalid."}),400
    content=content[:5000]
    if not symbol: symbol=extract_ticker(content+" "+ocr)
    analysis_text=(content+" "+ocr).strip()
    signals,risk=_risk_for_text(analysis_text,symbol)
    image_path=None
    if f and f.filename:
      ext={"PNG":".png","JPEG":".jpg","WEBP":".webp"}
      from PIL import Image
      f.stream.seek(0); img=Image.open(f.stream); suffix=ext.get(img.format)
      if not suffix:return jsonify({"error":"Unsupported image format."}),400
      folder=current_app.config["UPLOAD_FOLDER"];os.makedirs(folder,exist_ok=True)
      name=uuid.uuid4().hex+suffix; target=os.path.join(folder,name)
      f.stream.seek(0); img.save(target,format=img.format)
      image_path=target
    post=CommunityPost(user_id=user.id,title=title,stock_symbol=symbol,content=content,platform=platform,
      description=description,image_path=image_path,ocr_text=ocr,risk_score=risk["score"],risk_level=risk["level"],
      signals=signals["signals"],explanation=risk["explanation"]+" "+signals["summary"])
    db.session.add(post);db.session.commit()
    _update_campaign(post)
    return jsonify(_post_json(post,True)),201

def _update_campaign(post):
    candidates=CommunityPost.query.filter(CommunityPost.id!=post.id).order_by(CommunityPost.created_at.desc()).limit(500).all()
    matches=[]
    for other in candidates:
      sim=similarity(post.content+" "+post.ocr_text,other.content+" "+other.ocr_text)
      same_ticker=bool(post.stock_symbol and other.stock_symbol and post.stock_symbol==other.stock_symbol)
      if (sim>=0.25 and same_ticker) or sim>=0.48:
        matches.append((other,sim))
    if not matches:return
    campaign=None
    for other,sim in matches:
      membership=CommunityCampaignPost.query.filter_by(post_id=other.id).first()
      if membership:
        campaign=membership.campaign;break
    if not campaign:
      campaign=CommunityCampaign(stock_symbol=post.stock_symbol,label="Potentially Related Promotions")
      db.session.add(campaign);db.session.flush()
    existing=CommunityCampaignPost.query.filter_by(post_id=post.id).first()
    if not existing:
      db.session.add(CommunityCampaignPost(campaign_id=campaign.id,post_id=post.id,similarity=max(x[1] for x in matches)))
    for other,sim in matches:
      if not CommunityCampaignPost.query.filter_by(post_id=other.id).first():
        db.session.add(CommunityCampaignPost(campaign_id=campaign.id,post_id=other.id,similarity=sim))
    campaign.updated_at=__import__("datetime").datetime.now(__import__("datetime").timezone.utc)
    db.session.flush()
    threshold=int(os.getenv("COMMUNITY_ALERT_THRESHOLD","3"))
    count=CommunityCampaignPost.query.filter_by(campaign_id=campaign.id).count()
    if count>=threshold and not CommunityAlert.query.filter_by(campaign_id=campaign.id).first():
      db.session.add(CommunityAlert(campaign_id=campaign.id,threshold=threshold,
        message=f"Multiple users have submitted potentially related promotional messages for {campaign.stock_symbol or 'an unclassified stock'}."))
    db.session.commit()

@api.get("/community/posts")
def community_posts():
    user,err=auth_required()
    if err:return err
    q=CommunityPost.query
    search=request.args.get("ticker","").strip().upper()
    risk=request.args.get("risk","")
    sort=request.args.get("sort","recent")
    if search:q=q.filter(CommunityPost.stock_symbol.contains(search))
    if risk=="Critical":q=q.filter(CommunityPost.risk_score>=85)
    elif risk:q=q.filter(CommunityPost.risk_level==risk)
    rows=q.all()
    if sort=="discussed":rows.sort(key=lambda p:len(p.comments),reverse=True)
    else:rows.sort(key=lambda p:p.created_at,reverse=True)
    return jsonify([_post_json(p) for p in rows[:200]])

@api.get("/community/posts/<int:post_id>")
def community_post_detail(post_id):
    user,err=auth_required()
    if err:return err
    p=db.session.get(CommunityPost,post_id)
    if not p:return jsonify({"error":"Post not found."}),404
    result=_post_json(p,True)
    related=[]
    membership=CommunityCampaignPost.query.filter_by(post_id=p.id).first()
    if membership:
      for m in membership.campaign.members:
        if m.post_id!=p.id and m.post:
          related.append({"post":_post_json(m.post),"similarity":round(m.similarity*100)})
      result["pattern"]={"label":"Potentially Related Promotions","related_count":len(membership.campaign.members),
        "similarity":max([m.similarity for m in membership.campaign.members] or [0]),
        "platforms":sorted(set(m.post.platform for m in membership.campaign.members if m.post)),
        "common_signals":common_signals([m.post for m in membership.campaign.members if m.post]),
        "related_posts":related,"notice":"Similarity is a screening signal, not proof of coordination or wrongdoing."}
    else:result["pattern"]=None
    return jsonify(result)

@api.post("/community/posts/<int:post_id>/confirm")
def confirm_post(post_id):
    user,err=auth_required()
    if err:return err
    if not db.session.get(CommunityPost,post_id):return jsonify({"error":"Post not found."}),404
    db.session.add(CommunityConfirmation(post_id=post_id,user_id=user.id))
    try:db.session.commit()
    except IntegrityError:db.session.rollback();return jsonify({"error":"You have already confirmed this post."}),409
    return jsonify({"message":"Confirmation recorded."})

@api.post("/community/posts/<int:post_id>/comments")
def comment_post(post_id):
    user,err=auth_required()
    if err:return err
    if not db.session.get(CommunityPost,post_id):return jsonify({"error":"Post not found."}),404
    body=(request.get_json(silent=True) or {}).get("body","").strip()
    if not body or len(body)>2000:return jsonify({"error":"Comment must contain 1–2,000 characters."}),400
    c=CommunityComment(post_id=post_id,user_id=user.id,body=body);db.session.add(c);db.session.commit()
    return jsonify({"id":c.id,"body":c.body,"author":user.username,"created_at":c.created_at.isoformat()}),201

@api.post("/community/posts/<int:post_id>/reports")
def report_post(post_id):
    user,err=auth_required()
    if err:return err
    if not db.session.get(CommunityPost,post_id):return jsonify({"error":"Post not found."}),404
    data=request.get_json(silent=True) or {};reason=(data.get("reason") or "").strip()
    if reason not in {"Suspicious financial promotion","Misleading information","Spam","Abusive content","Other"}:
      return jsonify({"error":"Choose a valid report reason."}),400
    db.session.add(CommunityReport(post_id=post_id,user_id=user.id,reason=reason,details=(data.get("details") or "")[:1000]))
    try:db.session.commit()
    except IntegrityError:db.session.rollback();return jsonify({"error":"You have already reported this post."}),409
    return jsonify({"message":"Report submitted for review."}),201

@api.get("/community/alerts")
def community_alerts():
    user,err=auth_required()
    if err:return err
    alerts=CommunityAlert.query.order_by(CommunityAlert.created_at.desc()).limit(100).all()
    output=[]
    for a in alerts:
      members=a.campaign.members
      posts=[m.post for m in members if m.post]
      output.append({"id":a.id,"message":a.message,"ticker":a.campaign.stock_symbol,
       "related_count":len(posts),"risk_levels":sorted(set(p.risk_level for p in posts)),
       "common_signals":common_signals(posts),"platforms":sorted(set(p.platform for p in posts)),"created_at":a.created_at.isoformat(),
       "posts":[{"id":p.id,"title":p.title} for p in posts]})
    return jsonify(output)

@api.get("/community/images/<path:filename>")
def community_image(filename):
    user,err=auth_required()
    if err:return err
    # UUID-only filenames prevent path traversal and disclosure of original names.
    if not re.fullmatch(r"[a-f0-9]{32}\.(png|jpg|webp)",filename):return jsonify({"error":"Not found."}),404
    return send_from_directory(current_app.config["UPLOAD_FOLDER"],filename)
