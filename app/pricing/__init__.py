from flask import Blueprint

pricing_bp = Blueprint('pricing', __name__, url_prefix='/pricing')


def init_app(app):
    from . import routes
    app.register_blueprint(pricing_bp)
