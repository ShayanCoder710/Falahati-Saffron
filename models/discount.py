from datetime import datetime

from extensions import db


class Discount(db.Model):
    __tablename__ = 'discount'

    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey('product.id'), nullable=True)
    title = db.Column(db.String(200), nullable=True)
    min_quantity = db.Column(db.Integer, nullable=False, default=1)
    max_quantity = db.Column(db.Integer, nullable=True)
    max_items = db.Column(db.Integer, nullable=True)
    percent = db.Column(db.Integer, nullable=False, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    product = db.relationship(
        'Product',
        backref=db.backref('discounts', lazy='select', cascade='all, delete-orphan'),
    )
