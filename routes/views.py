# routes/views.py
from flask import Blueprint, render_template, jsonify, request, redirect, url_for, flash
from flask_login import login_required, current_user, login_user, logout_user
from models.database import db
from models.models import User, CrawlerConfig, CrawlerTask, CrawledPage
import json

views_bp = Blueprint('views', __name__)

@views_bp.route('/')
@login_required
def index():
    """主页/控制面板"""
    # 添加一些调试信息
    print(f"当前用户: {current_user.username if current_user.is_authenticated else '未登录'}")
    return render_template('index.html')

@views_bp.route('/login', methods=['GET', 'POST'])
def login():
    """登录页面"""
    # 如果用户已经登录，重定向到首页
    if current_user.is_authenticated:
        return redirect(url_for('views.index'))
    
    if request.method == 'POST':
        # 获取表单数据
        username = request.form.get('username')
        password = request.form.get('password')
        remember = True if request.form.get('remember') else False
        
        # 调试：打印接收到的数据
        print(f"尝试登录 - 用户名: {username}, 密码长度: {len(password) if password else 0}")
        
        # 验证数据
        if not username or not password:
            flash('请输入用户名和密码', 'error')
            return render_template('login.html')
        
        # 查找用户
        user = User.query.filter_by(username=username).first()
        
        # 调试：检查用户是否存在
        if user:
            print(f"找到用户: {user.username}, 密码哈希: {user.password_hash[:20]}...")
            print(f"验证密码: {user.check_password(password)}")
        else:
            print(f"用户不存在: {username}")
        
        # 验证用户和密码
        if user and user.check_password(password):
            # 登录成功
            login_user(user, remember=remember)
            next_page = request.args.get('next')
            
            # 安全重定向
            if not next_page or not next_page.startswith('/'):
                next_page = url_for('views.index')
                
            flash('登录成功！', 'success')
            print(f"登录成功，重定向到: {next_page}")
            return redirect(next_page)
        else:
            flash('用户名或密码错误', 'error')
            print("登录失败：用户名或密码错误")
    
    return render_template('login.html')

@views_bp.route('/logout')
def logout():
    """登出"""
    logout_user()
    flash('已成功登出', 'success')
    return redirect(url_for('views.login'))

@views_bp.route('/configs')
@login_required
def configs():
    """配置管理页面"""
    # 从数据库获取所有配置
    configs = CrawlerConfig.query.all()
    return render_template('configs.html', configs=configs)

@views_bp.route('/tasks')
@login_required
def tasks():
    """任务管理页面"""
    tasks = CrawlerTask.query.order_by(CrawlerTask.start_time.desc()).all()
    return render_template('tasks.html', tasks=tasks)

# 🔥 添加缺失的 results 路由 🔥
@views_bp.route('/results')
@login_required
def results():
    """数据浏览页面"""
    # 获取分页参数
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    
    # 构建查询
    query = CrawledPage.query
    
    # 应用过滤条件
    keyword = request.args.get('keyword')
    domain = request.args.get('domain')
    is_relevant = request.args.get('is_relevant')
    
    if keyword:
        query = query.filter(CrawledPage.keywords_found.contains(keyword))
    if domain:
        query = query.filter(CrawledPage.domain.contains(domain))
    if is_relevant in ['true', 'false']:
        query = query.filter(CrawledPage.is_relevant == (is_relevant == 'true'))
    
    # 排序和分页
    pagination = query.order_by(CrawledPage.crawled_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    # 获取所有不重复的域名用于筛选
    domains = db.session.query(CrawledPage.domain).distinct().all()
    
    return render_template('results.html', 
                         pagination=pagination, 
                         domains=[d[0] for d in domains if d[0]])

@views_bp.route('/analysis/domains')
@login_required
def analysis_domains():
    """域名分析页面"""
    return render_template('analysis_domains.html')

@views_bp.route('/analysis/keywords')
@login_required
def analysis_keywords():
    """关键词分析页面"""
    return render_template('analysis_keywords.html')

@views_bp.route('/analysis/trends')
@login_required
def analysis_trends():
    """趋势分析页面"""
    return render_template('analysis_trends.html')

# 添加一个简单的状态页面
@views_bp.route('/stats')
@login_required
def stats():
    """系统状态页面"""
    return render_template('stats.html')