from sqlalchemy import UniqueConstraint
from app import db
from app.models.types import ID_TYPE


class Category(db.Model):
    __tablename__ = 'category'
    __table_args__ = (
        UniqueConstraint('category_name', name='category_uk_category_name'),
    )

    category_id = db.Column(ID_TYPE, primary_key=True, autoincrement=True)
    category_name = db.Column(db.String(50), nullable=False)
    description = db.Column(db.String(255), nullable=True)
    sort_order = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=db.func.current_timestamp())

    # A完整负责
    goods = db.relationship('Goods', backref='category', lazy=True)
