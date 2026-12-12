from datetime import datetime, timezone
from .extensions import db

def utcnow():
    return datetime.now(timezone.utc)

class User(db.Model):
    id=db.Column(db.Integer,primary_key=True)
    username=db.Column(db.String(40),unique=True,nullable=False)
    email=db.Column(db.String(120),unique=True,nullable=False)
    password_hash=db.Column(db.String(128),nullable=False)
    created_at=db.Column(db.DateTime,default=utcnow,nullable=False)
    analyses=db.relationship("Analysis",backref="owner",cascade="all, delete-orphan")

class Analysis(db.Model):
    id=db.Column(db.Integer,primary_key=True)
    user_id=db.Column(db.Integer,db.ForeignKey("user.id"),nullable=False,index=True)
    stock_symbol=db.Column(db.String(20),default="")
    submitted_text=db.Column(db.Text,nullable=False)
    risk_level=db.Column(db.String(20),nullable=False)
    risk_score=db.Column(db.Integer,nullable=False)
    detected_signals=db.Column(db.JSON,nullable=False,default=list)
    financial_verification_results=db.Column(db.JSON,nullable=False,default=dict)
    explanation=db.Column(db.Text,nullable=False)
    created_at=db.Column(db.DateTime,default=utcnow,nullable=False)

class CommunityPost(db.Model):
    __tablename__="community_posts"
    id=db.Column(db.Integer,primary_key=True)
    user_id=db.Column(db.Integer,db.ForeignKey("user.id"),nullable=False,index=True)
    title=db.Column(db.String(180),nullable=False)
    stock_symbol=db.Column(db.String(20),default="",index=True)
    content=db.Column(db.Text,nullable=False)
    platform=db.Column(db.String(40),default="Other")
    description=db.Column(db.Text,default="")
    image_path=db.Column(db.String(255))
    ocr_text=db.Column(db.Text,default="")
    risk_score=db.Column(db.Integer,nullable=False,default=0)
    risk_level=db.Column(db.String(20),nullable=False,default="Low")
    signals=db.Column(db.JSON,nullable=False,default=list)
    explanation=db.Column(db.Text,default="")
    created_at=db.Column(db.DateTime,default=utcnow,nullable=False,index=True)
    author=db.relationship("User")
    comments=db.relationship("CommunityComment",backref="post",cascade="all, delete-orphan")
    confirmations=db.relationship("CommunityConfirmation",backref="post",cascade="all, delete-orphan")
    reports=db.relationship("CommunityReport",backref="post",cascade="all, delete-orphan")

class CommunityComment(db.Model):
    __tablename__="community_comments"
    id=db.Column(db.Integer,primary_key=True)
    post_id=db.Column(db.Integer,db.ForeignKey("community_posts.id"),nullable=False,index=True)
    user_id=db.Column(db.Integer,db.ForeignKey("user.id"),nullable=False)
    body=db.Column(db.String(2000),nullable=False)
    created_at=db.Column(db.DateTime,default=utcnow,nullable=False)
    author=db.relationship("User")

class CommunityConfirmation(db.Model):
    __tablename__="community_confirmations"
    id=db.Column(db.Integer,primary_key=True)
    post_id=db.Column(db.Integer,db.ForeignKey("community_posts.id"),nullable=False)
    user_id=db.Column(db.Integer,db.ForeignKey("user.id"),nullable=False)
    created_at=db.Column(db.DateTime,default=utcnow,nullable=False)
    __table_args__=(db.UniqueConstraint("post_id","user_id",name="uq_confirmation_user_post"),)

class CommunityReport(db.Model):
    __tablename__="community_reports"
    id=db.Column(db.Integer,primary_key=True)
    post_id=db.Column(db.Integer,db.ForeignKey("community_posts.id"),nullable=False,index=True)
    user_id=db.Column(db.Integer,db.ForeignKey("user.id"),nullable=False)
    reason=db.Column(db.String(50),nullable=False)
    details=db.Column(db.String(1000),default="")
    created_at=db.Column(db.DateTime,default=utcnow,nullable=False)
    __table_args__=(db.UniqueConstraint("post_id","user_id",name="uq_report_user_post"),)

class CommunityCampaign(db.Model):
    __tablename__="community_campaigns"
    id=db.Column(db.Integer,primary_key=True)
    stock_symbol=db.Column(db.String(20),default="",index=True)
    label=db.Column(db.String(180),default="Potentially Related Promotions")
    created_at=db.Column(db.DateTime,default=utcnow,nullable=False)
    updated_at=db.Column(db.DateTime,default=utcnow,nullable=False)

class CommunityCampaignPost(db.Model):
    __tablename__="community_campaign_posts"
    id=db.Column(db.Integer,primary_key=True)
    campaign_id=db.Column(db.Integer,db.ForeignKey("community_campaigns.id"),nullable=False,index=True)
    post_id=db.Column(db.Integer,db.ForeignKey("community_posts.id"),nullable=False,unique=True)
    similarity=db.Column(db.Float,nullable=False,default=0)
    campaign=db.relationship("CommunityCampaign",backref=db.backref("members",cascade="all, delete-orphan"))
    post=db.relationship("CommunityPost")

class CommunityAlert(db.Model):
    __tablename__="community_alerts"
    id=db.Column(db.Integer,primary_key=True)
    campaign_id=db.Column(db.Integer,db.ForeignKey("community_campaigns.id"),nullable=False,index=True)
    message=db.Column(db.String(500),nullable=False)
    threshold=db.Column(db.Integer,nullable=False)
    created_at=db.Column(db.DateTime,default=utcnow,nullable=False)
    campaign=db.relationship("CommunityCampaign")
