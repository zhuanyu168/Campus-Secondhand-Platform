import os
import json
from pathlib import Path
from sqlalchemy.engine import URL
from datetime import timedelta


class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key-change-in-production'
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or \
        'mysql+pymysql://root:@localhost:3306/campus_secondhand'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {'pool_pre_ping': True}
    DB4AI_ENABLED = os.environ.get('DB4AI_ENABLED', '0') == '1'

    UPLOAD_FOLDER = os.path.join(
        os.path.dirname(os.path.abspath(__file__)), 'static', 'uploads'
    )
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024  # 5MB
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}

    WTF_CSRF_ENABLED = True
    PERMANENT_SESSION_LIFETIME = timedelta(days=7)


def opengauss_url(path):
    target = json.loads(Path(path).read_text(encoding="utf-8"))["target"]
    return URL.create(
        "opengauss+psycopg2", username=target["user"], password=target["password"],
        host=target["host"], port=int(target["port"]), database=target["database"],
        query={"sslmode": target.get("sslmode", "disable")},
    )
