# models/models.py
from datetime import datetime
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from .database import db

class User(db.Model, UserMixin):
    """用户模型"""
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    is_admin = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def set_password(self, password):
        """设置密码哈希"""
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        """验证密码"""
        return check_password_hash(self.password_hash, password)

class CrawlerConfig(db.Model):
    """爬虫配置模型"""
    __tablename__ = 'crawler_configs'
    
    id = db.Column(db.Integer, primary_key=True)
    config_name = db.Column(db.String(100), unique=True, nullable=False)
    config_type = db.Column(db.String(20), default='seed')
    seed_urls = db.Column(db.JSON)
    max_depth = db.Column(db.Integer, default=2)
    max_pages_total = db.Column(db.Integer, default=100)
    max_pages_per_domain = db.Column(db.Integer, default=5)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class CrawlerTask(db.Model):
    """爬虫任务模型"""
    __tablename__ = 'crawler_tasks'
    
    id = db.Column(db.Integer, primary_key=True)
    config_id = db.Column(db.Integer, db.ForeignKey('crawler_configs.id'))
    task_uuid = db.Column(db.String(36), unique=True, nullable=False)
    status = db.Column(db.String(20), default='pending')
    start_time = db.Column(db.DateTime, nullable=True)
    end_time = db.Column(db.DateTime, nullable=True)
    pages_crawled = db.Column(db.Integer, default=0)
    pages_failed = db.Column(db.Integer, default=0)
    domains_crawled = db.Column(db.Integer, default=0)
    progress = db.Column(db.Float, default=0.0)
    error_message = db.Column(db.Text)
    
    # 关系
    config = db.relationship('CrawlerConfig', backref='tasks')

class CrawledPage(db.Model):
    """爬取结果模型"""
    __tablename__ = 'crawled_pages'
    
    id = db.Column(db.Integer, primary_key=True)
    task_id = db.Column(db.Integer, db.ForeignKey('crawler_tasks.id'))
    url = db.Column(db.String(1000), nullable=False)
    parent_url = db.Column(db.String(1000))
    depth = db.Column(db.Integer, default=0)
    domain = db.Column(db.String(255))
    title = db.Column(db.String(500))
    description = db.Column(db.Text)
    content_snippet = db.Column(db.Text)
    full_content = db.Column(db.Text)
    status_code = db.Column(db.Integer)
    content_type = db.Column(db.String(100))
    content_length = db.Column(db.Integer)
    keywords_found = db.Column(db.JSON)
    is_relevant = db.Column(db.Boolean, default=False)
    crawled_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # 关系
    task = db.relationship('CrawlerTask', backref='pages')