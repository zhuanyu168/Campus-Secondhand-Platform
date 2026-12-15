"""Runs on SQLite or the restored openGauss test database, never rebuilds the latter."""
from datetime import datetime
from decimal import Decimal
from io import BytesIO
from pathlib import Path
from secrets import token_hex

import pytest
from sqlalchemy import text

from app import db
from app.models import AdminLog, Favorite, Goods, OrderInfo, Review
from tests.conftest import create_user, create_category, create_goods, login_user


def test_trade_with_image_and_review(client, app):
    seller, buyer = create_user(), create_user()
    category = create_category()
    assert category.category_id and buyer.user_id and seller.user_id
    login_user(client, seller)
    picture = next(Path("data/handoff/uploads").rglob("*.png")).read_bytes()
    data = dict(title="课程回归教材", category_id=category.category_id, price="18.80",
                original_price="48.00", condition_level="used", region="北区",
                images=(BytesIO(picture), "book.png"))
    assert client.post("/publish", data=data).status_code == 302
    goods = Goods.query.filter_by(seller_id=seller.user_id).one()
    assert goods.goods_id and goods.price == Decimal("18.80")
    image, = goods.images
    assert image.image_id and image.is_main == 1
    path = Path(app.config["UPLOAD_FOLDER"]) / image.image_url.removeprefix("/static/uploads/")
    assert path.read_bytes() == picture

    client.get("/auth/logout")
    resp = client.post("/auth/login", data=dict(username=buyer.username, password="password123"))
    assert resp.status_code == 302
    assert client.get("/admin/dashboard").status_code == 403
    item = {"goods_id": goods.goods_id}
    client.post("/favorite/add", data=item)
    assert Favorite.query.filter_by(user_id=buyer.user_id, **item).one().favorite_id
    client.post("/favorite/add", data=item)
    assert Favorite.query.filter_by(user_id=buyer.user_id, **item).count() == 1
    client.post("/favorite/remove", data=item)
    assert Favorite.query.filter_by(user_id=buyer.user_id, **item).count() == 0
    client.post("/order/create", data=item)
    order = OrderInfo.query.filter_by(**item).one()
    assert order.order_id and order.status == "pending" and goods.status == "sold"
    client.post(f"/order/{order.order_id}/cancel")
    assert order.status == "cancelled" and goods.status == "on_sale"
    client.post("/order/create", data=item)
    order = OrderInfo.query.filter_by(status="pending", **item).one()
    login_user(client, seller)
    client.post(f"/order/{order.order_id}/confirm")
    assert order.status == "confirmed"
    login_user(client, buyer)
    client.post(f"/order/{order.order_id}/complete")
    assert order.status == "completed"
    client.post("/review/create", data=dict(order_id=order.order_id, rating=5, content="满意"))
    review = Review.query.filter_by(order_id=order.order_id).one()
    assert review.review_id and review.rating == 5 and review.content == "满意"


def test_admin_audit_and_trigger(client):
    admin, user = create_user(role="admin"), create_user()
    old = datetime(2001, 1, 1)
    user.updated_at = old
    db.session.commit()
    login_user(client, admin)
    client.post(f"/admin/user/{user.user_id}/ban")
    db.session.refresh(user)
    assert user.status == "banned"
    log = AdminLog.query.filter_by(admin_id=admin.user_id, target_id=user.user_id).one()
    assert log.log_id and log.action == "ban_user"
    if db.engine.url.get_backend_name() == "opengauss":
        assert user.updated_at > old
        assert db.session.scalar(text("SHOW timezone")) == "Asia/Shanghai"
        assert db.session.scalar(text("SELECT current_database()")) == "campus_secondhand_og_test"
        print(db.session.scalar(text("SELECT version()")))


def test_case_wildcards_decimal_pagination(client):
    seller, cat = create_user(), create_category()
    prefix = "Book" + token_hex(4)
    for i in range(13):
        create_goods(seller, cat, title=f"{prefix}%_{i:02}", price=Decimal("19.99"))
    create_goods(seller, cat, title=prefix + "XXother", price=Decimal("19.99"))
    create_goods(seller, cat, title=prefix + "%_higher", price=Decimal("20.00"))
    args = dict(q=prefix.lower() + "%_", min_price="19.99", max_price="19.99", sort="price_asc")
    first, second = [client.get("/", query_string=dict(args, page=n)).get_data(as_text=True)
                     for n in (1, 2)]
    assert first.index(prefix + "%_12") < first.index(prefix + "%_01")
    assert prefix + "%_00" not in first and prefix + "%_00" in second
    assert prefix + "%_01" not in second
    assert prefix + "XXother" not in first + second and prefix + "%_higher" not in first + second


def test_pricing_disabled(client, app, monkeypatch):
    monkeypatch.setitem(app.config, "DB4AI_ENABLED", False)
    page = client.post("/pricing/", data=dict(original_price="99", condition="used"))
    assert "参考定价尚未启用" in page.get_data(as_text=True)


def test_registration_case_and_unique(client):
    name = "Case" + token_hex(4)
    data = dict(username=name, password="pass123456", confirm_password="pass123456",
                real_name="同学", student_id=token_hex(6), phone="13800001111", region="北区")
    assert client.post("/auth/register", data=data).status_code == 302
    client.get("/auth/logout")
    assert "已被注册" in client.post("/auth/register", data=data).get_data(as_text=True)
    login = dict(username=name.lower(), password=data["password"])
    assert client.post("/auth/login", data=login).status_code == 200
    with client.session_transaction() as session:
        assert "user_id" not in session
    assert client.get("/admin/dashboard").status_code == 302


def test_failed_upload_rolls_back(client, monkeypatch):
    seller, cat = create_user(), create_category()
    login_user(client, seller)

    def fail(*args):
        raise OSError("simulated disk failure")

    import pytest
    monkeypatch.setattr("app.goods.routes.save_upload_file", fail)
    with pytest.raises(OSError, match="simulated disk failure"):
        client.post("/publish", data=dict(title="回滚检查", category_id=cat.category_id,
                    price="10", condition_level="used", region="北区",
                    images=(BytesIO(b"image"), "sample.png")))
    assert Goods.query.filter_by(seller_id=seller.user_id).count() == 0


def test_pricing_page_result(client, monkeypatch):
    def predict(price, condition):
        assert price == Decimal("299.00") and condition == "used"
        return Decimal("148.20")

    monkeypatch.setattr("app.pricing.routes.estimate_price", predict)
    page = client.post("/pricing/", data=dict(original_price="299.00", condition="used"))
    assert "¥148.20" in page.get_data(as_text=True)


@pytest.mark.parametrize('value', ['sNaN', 'NaN', 'Infinity', '-Infinity'])
def test_pricing_rejects_nonfinite_input(client, monkeypatch, value):
    def unexpected_prediction(*args):
        pytest.fail('Invalid input must not reach DB4AI inference')

    monkeypatch.setattr('app.pricing.routes.estimate_price', unexpected_prediction)
    page = client.post('/pricing/', data=dict(original_price=value, condition='used'))
    assert page.status_code == 200
    assert '请输入有效的有限原价' in page.get_data(as_text=True)
