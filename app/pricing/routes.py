from decimal import Decimal
from flask import render_template
from flask_wtf import FlaskForm
from wtforms import DecimalField, SelectField, SubmitField
from wtforms.validators import InputRequired, NumberRange, StopValidation

from . import pricing_bp
from .service import estimate_price, PricingUnavailable


def _finite_price(form, field):
    if field.data is not None and not field.data.is_finite():
        raise StopValidation('请输入有效的有限原价。')


class PricingForm(FlaskForm):
    original_price = DecimalField('商品原价（元）', validators=[
        InputRequired(), _finite_price,
        NumberRange(min=Decimal('0.01'), max=Decimal('999999.99'),
                                    message='请输入 0.01 至 999999.99 元之间的原价。')])
    condition = SelectField('新旧程度', choices=[
        ('new', '全新'), ('like_new', '几乎全新'),
        ('used', '轻微使用'), ('old', '明显使用')])
    submit = SubmitField('获取参考价格')


@pricing_bp.route('/', methods=['GET', 'POST'])
def estimate():
    form = PricingForm()
    prediction = None
    error = None
    if form.validate_on_submit():
        try:
            prediction = estimate_price(form.original_price.data, form.condition.data)
        except PricingUnavailable as exc:
            error = str(exc)
    return render_template('pricing/estimate.html', form=form,
                           prediction=prediction, error=error)
