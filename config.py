# config.py - MySQL专用配置

import os

# 基础配置
DEBUG = os.getenv('DEBUG', 'False').lower() == 'true'
TESTING = False
SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')

# ✅ 只配置 MySQL，不配置 SQLite
SQLALCHEMY_DATABASE_URI = os.getenv('DATABASE_URL', '')

# ✅ MySQL 专用引擎配置
SQLALCHEMY_ENGINE_OPTIONS = {
    'pool_recycle': 280,
    'pool_pre_ping': True,
    'pool_size': 10,
    'max_overflow': 20,
    'connect_args': {
        'connect_timeout': 10,  # MySQL 支持
        'charset': 'utf8mb4'
    }
}

# 不配置 SQLite 相关
SQLALCHEMY_TRACK_MODIFICATIONS = False

# 会话配置
SESSION_TYPE = 'redis'
SESSION_PERMANENT = False
SESSION_USE_SIGNER = True
SESSION_COOKIE_SECURE = False
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = 'Lax'

# 文件上传配置
MAX_CONTENT_LENGTH = 16 * 1024 * 1024
UPLOAD_FOLDER = 'data/uploads'
ALLOWED_EXTENSIONS = {'txt', 'csv', 'json'}

# 爬虫配置
CRAWLER_SETTINGS = {
    'default_delay': (1.0, 3.0),
    'max_concurrent': 5,
    'timeout': 30,
    'max_retries': 3,
    'user_agents': [
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
    ]
}