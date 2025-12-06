#!/usr/bin/env python3
"""
爬虫可视化应用 - 主文件
"""

import os
import logging
import time
from datetime import datetime
from flask import Flask
from flask_cors import CORS
from flask_login import LoginManager
import pymysql
from urllib.parse import quote_plus

# 创建必要的目录
os.makedirs('logs', exist_ok=True)
os.makedirs('data/exports', exist_ok=True)
os.makedirs('temp', exist_ok=True)

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(f'logs/app_{datetime.now().strftime("%Y%m%d")}.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

def create_app():
    """创建Flask应用"""
    app = Flask(__name__)
    
    # 基础配置
    app.config.from_pyfile('config.py')
    
    # 从环境变量加载敏感配置
    app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')
    
    # 🚀 强制使用 MySQL - 连接容器中的 MySQL
    # 使用 Docker 容器名访问（因为都在同一网络）
    db_host = os.getenv('DB_HOST', '1Panel-mysql-2O8V')  # 使用容器名
    db_port = os.getenv('DB_PORT', '3306')
    db_user = os.getenv('DB_USER', 'crawler_user')  # 使用我们创建的用户
    db_password = os.getenv('DB_PASSWORD', '8TwTm7sZW66FkAca')  # 使用简单密码
    db_name = os.getenv('DB_NAME', 'crawler_db')
    
    # ✅ 关键：对密码进行URL编码
    encoded_password = quote_plus(db_password)
    
    # ✅ 构建支持 caching_sha2_password 的连接字符串
    # 添加多个连接参数以确保兼容性
    mysql_uri = f'mysql+pymysql://{db_user}:{encoded_password}@{db_host}:{db_port}/{db_name}?charset=utf8mb4'
    app.config['SQLALCHEMY_DATABASE_URI'] = mysql_uri
    
    # ✅ 使用正确的引擎配置 - 移除 auth_plugin 参数
    app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {
        'pool_recycle': 280,
        'pool_pre_ping': True,
        'connect_args': {
            'connect_timeout': 10,
        }
    }
    
    logger.info(f"🔌 尝试连接 MySQL: {db_host}:{db_port}/{db_name}")
    
    # 测试 MySQL 连接 - 简化版本
    max_retries = 10
    retry_delay = 5
    
    for attempt in range(max_retries):
        try:
            # ✅ 简化连接，让 pymysql 自动处理认证
            conn = pymysql.connect(
                host=db_host,
                port=int(db_port),
                user=db_user,
                password=db_password,
                database=db_name,
                charset='utf8mb4',
                connect_timeout=10
            )
            conn.close()
            logger.info(f"✅ MySQL 连接成功 (尝试 {attempt + 1}/{max_retries})")
            break
        except pymysql.Error as e:
            error_msg = str(e)
            if attempt < max_retries - 1:
                logger.warning(f"⚠️ MySQL 连接失败，{retry_delay}秒后重试... (错误: {error_msg})")
                time.sleep(retry_delay)
            else:
                logger.error(f"❌ MySQL 连接失败，已达到最大重试次数")
                logger.error(f"最后错误: {error_msg}")
                
                # 提供详细的故障排除建议
                logger.error("""
                🔧 故障排除建议:
                1. 进入 MySQL 容器创建用户和数据库:
                   docker exec -it 1Panel-mysql-2O8V mysql -u root -p
                   
                   在 MySQL 中执行:
                   CREATE DATABASE IF NOT EXISTS crawler_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
                   CREATE USER 'crawler'@'%' IDENTIFIED BY 'CrawlerPass123!';
                   GRANT ALL PRIVILEGES ON crawler_db.* TO 'crawler'@'%';
                   FLUSH PRIVILEGES;
                   
                2. 检查用户权限:
                   SELECT user, host, plugin FROM mysql.user WHERE user = 'crawler';
                """)
                raise RuntimeError(f"无法连接到 MySQL 数据库: {error_msg}")
    
    # 现在导入自定义模块
    from models.database import db, init_db
    from models.models import User, CrawlerConfig, CrawlerTask
    from crawler.high_breadth_crawler import HighBreadthCrawler
    from crawler.scheduler import CrawlerScheduler
    from routes.api import api_bp
    from routes.views import views_bp
    
    # 初始化扩展
    CORS(app)
    db.init_app(app)
    
    # 在应用上下文中初始化数据库
    with app.app_context():
        init_db()
        # 创建默认管理员用户（如果不存在）
        if not User.query.filter_by(username='admin').first():
            admin = User(
                username='admin',
                email='admin@example.com',
                is_admin=True
            )
            admin.set_password('admin123')
            db.session.add(admin)
            db.session.commit()
            logger.info("✅ 默认管理员用户已创建")
    
    # Flask-Login配置
    login_manager = LoginManager()
    login_manager.init_app(app)
    login_manager.login_view = 'views.login'
    
    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))
    
    # 注册蓝图
    app.register_blueprint(api_bp, url_prefix='/api')
    app.register_blueprint(views_bp)
    
    @app.context_processor
    def inject_context():
        """注入全局模板变量"""
        return {
            'current_year': datetime.now().year,
            'app_name': '系统',
            'app_version': '1.0.0'
        }
    
    @app.errorhandler(404)
    def not_found(error):
        """处理404错误"""
        # 暂时返回简单文本，避免模板依赖问题
        return '<h1>404 - 页面未找到</h1><p>访问的页面不存在。</p><a href="/">返回首页</a>', 404

    @app.errorhandler(500)
    def internal_error(error):
        """处理500错误"""
        # 暂时返回简单文本
        return '<h1>500 - 服务器内部错误</h1><p>应用程序遇到了一个错误。</p>', 500
    
    return app

# 创建应用实例
app = create_app()

if __name__ == '__main__':
    # 在开发环境下运行
    app.run(
        host=os.getenv('HOST', '0.0.0.0'),
        port=int(os.getenv('PORT', 9065)),
        debug=os.getenv('DEBUG', 'False').lower() == 'true'
    )