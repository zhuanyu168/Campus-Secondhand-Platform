"""DB4AI inference. Feature order must match sql/db4ai/train.sql."""
from decimal import Decimal

from flask import current_app
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app import db

CONDITION_SCORES = {'new': 1.0, 'like_new': 0.85, 'used': 0.65, 'old': 0.4}


class PricingUnavailable(Exception):
    pass


def estimate_price(original_price, condition):
    if not current_app.config.get('DB4AI_ENABLED'):
        raise PricingUnavailable('参考定价尚未启用，请联系管理员完成模型配置。')
    if db.engine.url.get_backend_name() != 'opengauss':
        raise PricingUnavailable('参考定价需要连接支持 DB4AI 的 openGauss 数据库。')
    try:
        # Normalize original price identically during training and inference.
        result = db.session.execute(text('''
            SELECT PREDICT BY campus_price_v1
                (FEATURES original_price_scaled, condition_score)
            FROM (SELECT CAST(:price AS DOUBLE PRECISION) / 1000.0 AS original_price_scaled,
                         CAST(:condition AS DOUBLE PRECISION) AS condition_score) AS features
        '''), {'price': original_price, 'condition': CONDITION_SCORES[condition]}).scalar_one()
    except SQLAlchemyError as exc:
        db.session.rollback()
        current_app.logger.warning('DB4AI inference failed (%s)', type(exc).__name__)
        raise PricingUnavailable('模型暂不可用，请联系管理员检查训练结果及 DB4AI 支持情况。') from exc
    try:
        price = Decimal(str(result))
        price = price.quantize(Decimal('0.01'))
        if not price.is_finite() or price <= 0 or price > Decimal('99999999.99'):
            raise ValueError('invalid prediction')
        return price
    except (ValueError, ArithmeticError) as exc:
        raise PricingUnavailable('模型未给出有效价格，请由卖家自行定价。') from exc
