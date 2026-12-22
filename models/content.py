from datetime import datetime

from extensions import db


class AboutContent(db.Model):
    __tablename__ = 'about_content'

    id = db.Column(db.Integer, primary_key=True)
    content = db.Column(db.Text, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class FooterContent(db.Model):
    __tablename__ = 'footer_content'

    id = db.Column(db.Integer, primary_key=True)
    brand_name = db.Column(db.String(200), nullable=True)
    tagline = db.Column(db.Text, nullable=True)
    phone = db.Column(db.String(50), nullable=True)
    email = db.Column(db.String(200), nullable=True)
    hours = db.Column(db.String(200), nullable=True)
    copyright = db.Column(db.String(300), nullable=True)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
