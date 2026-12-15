from sqlalchemy import Index, UniqueConstraint
from app import db
from app.models.types import ID_TYPE


class OrderInfo(db.Model):
    __tablename__ = 'order_info'
    __table_args__ = (
        UniqueConstraint('order_no', name='order_info_uk_order_no'),
        Index('order_info_idx_buyer', 'buyer_id'),
        Index('order_info_idx_seller', 'seller_id'),
        Index('order_info_idx_goods', 'goods_id'),
        Index('order_info_idx_status', 'status'),
    )

    order_id = db.Column(ID_TYPE, primary_key=True, autoincrement=True)
    order_no = db.Column(db.String(50), nullable=False)
    buyer_id = db.Column(ID_TYPE, db.ForeignKey('user.user_id', ondelete='CASCADE'),
                         nullable=False)
    seller_id = db.Column(ID_TYPE, db.ForeignKey('user.user_id', ondelete='CASCADE'),
                          nullable=False)
    goods_id = db.Column(ID_TYPE, db.ForeignKey('goods.goods_id', ondelete='CASCADE'),
                         nullable=False)
    status = db.Column(db.Enum('pending', 'confirmed', 'completed', 'cancelled', length=20, native_enum=False, create_constraint=True, name='ck_order_info_status'),
                       default='pending')
    remark = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, default=db.func.current_timestamp())
    updated_at = db.Column(db.DateTime, default=db.func.current_timestamp(),
                           server_onupdate=db.FetchedValue())

    # === 成员B补充区域：OrderInfo relationship ===
    goods = db.relationship('Goods', backref='orders', lazy=True)
    review = db.relationship('Review', back_populates='order', uselist=False, lazy=True)
    # === 成员B补充结束 ===
