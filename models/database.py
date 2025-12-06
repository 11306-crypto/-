# /app/models/database.py
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate

# 创建 SQLAlchemy 实例
db = SQLAlchemy()
migrate = Migrate()

def init_db():
    """初始化数据库，创建所有表"""
    # 导入所有模型以确保它们被注册到 SQLAlchemy
    from .models import User, CrawlerConfig, CrawlerTask
    
    # 创建所有表
    db.create_all()
    print("✅ 数据库表创建完成")