import os

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'zepto-inv-secret-2024-xK9mPq')

    # MySQL connection
    MYSQL_HOST     = 'localhost'
    MYSQL_USER     = 'YOUR_MYSQL_USERNAME'
    MYSQL_PASSWORD = 'YOUR_MYSQL_PASSWORD'
    MYSQL_DB       = 'zepto_inventory'
    MYSQL_CURSORCLASS = 'DictCursor'

    # Session
    SESSION_COOKIE_HTTPONLY = True
    PERMANENT_SESSION_LIFETIME = 3600   # 1 hour

    # Upload folder (if needed later)
    UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), 'static', 'uploads')
