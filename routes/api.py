"""
API 路由定义
"""
import logging
from datetime import datetime
from flask import Blueprint, jsonify, request, current_app
from flask_login import login_required, current_user
from models.models import User, CrawlerConfig, CrawlerTask

logger = logging.getLogger(__name__)

# 创建 API 蓝图
api_bp = Blueprint('api', __name__)

# ==================== 系统状态 ====================

@api_bp.route('/status', methods=['GET'])
def system_status():
    """系统状态检查"""
    return jsonify({
        "status": "running",
        "timestamp": datetime.now().isoformat(),
        "version": "1.0.0",
        "message": "爬虫管理系统运行正常"
    })

# ==================== 用户管理 ====================

@api_bp.route('/users', methods=['GET'])
@login_required
def get_users():
    """获取用户列表（仅管理员）"""
    if not current_user.is_admin:
        return jsonify({"error": "权限不足"}), 403
    
    users = User.query.all()
    return jsonify({
        "users": [
            {
                "id": user.id,
                "username": user.username,
                "email": user.email,
                "is_admin": user.is_admin,
                "created_at": user.created_at.isoformat() if user.created_at else None
            }
            for user in users
        ]
    })

@api_bp.route('/users/<int:user_id>', methods=['GET'])
@login_required
def get_user(user_id):
    """获取用户信息"""
    user = User.query.get_or_404(user_id)
    
    # 只能查看自己的信息，除非是管理员
    if current_user.id != user_id and not current_user.is_admin:
        return jsonify({"error": "权限不足"}), 403
    
    return jsonify({
        "id": user.id,
        "username": user.username,
        "email": user.email,
        "is_admin": user.is_admin,
        "created_at": user.created_at.isoformat() if user.created_at else None
    })

# ==================== 爬虫配置管理 ====================

@api_bp.route('/configs', methods=['GET'])
@login_required
def get_configs():
    """获取爬虫配置列表"""
    # 普通用户只能看到自己的配置，管理员可以看到所有配置
    if current_user.is_admin:
        configs = CrawlerConfig.query.all()
    else:
        configs = CrawlerConfig.query.filter_by(user_id=current_user.id).all()
    
    return jsonify({
        "configs": [
            {
                "id": config.id,
                "name": config.name,
                "description": config.description,
                "user_id": config.user_id,
                "created_at": config.created_at.isoformat() if config.created_at else None,
                "updated_at": config.updated_at.isoformat() if config.updated_at else None
            }
            for config in configs
        ]
    })

@api_bp.route('/configs', methods=['POST'])
@login_required
def create_config():
    """创建爬虫配置"""
    data = request.json
    
    if not data or not data.get('name'):
        return jsonify({"error": "配置名称不能为空"}), 400
    
    try:
        config = CrawlerConfig(
            name=data['name'],
            description=data.get('description', ''),
            start_urls=data.get('start_urls', ''),
            allowed_domains=data.get('allowed_domains', ''),
            max_depth=data.get('max_depth', 3),
            max_pages=data.get('max_pages', 100),
            user_agent=data.get('user_agent', ''),
            respect_robots_txt=data.get('respect_robots_txt', True),
            delay_between_requests=data.get('delay_between_requests', 1.0),
            timeout=data.get('timeout', 30),
            user_id=current_user.id
        )
        
        from models.database import db
        db.session.add(config)
        db.session.commit()
        
        logger.info(f"用户 {current_user.username} 创建了爬虫配置: {config.name}")
        
        return jsonify({
            "status": "success",
            "message": "配置创建成功",
            "config_id": config.id
        }), 201
        
    except Exception as e:
        logger.error(f"创建配置失败: {e}")
        return jsonify({"error": f"创建配置失败: {str(e)}"}), 500

@api_bp.route('/configs/<int:config_id>', methods=['GET'])
@login_required
def get_config(config_id):
    """获取爬虫配置详情"""
    config = CrawlerConfig.query.get_or_404(config_id)
    
    # 权限检查：只能查看自己的配置，除非是管理员
    if config.user_id != current_user.id and not current_user.is_admin:
        return jsonify({"error": "权限不足"}), 403
    
    return jsonify({
        "id": config.id,
        "name": config.name,
        "description": config.description,
        "start_urls": config.start_urls,
        "allowed_domains": config.allowed_domains,
        "max_depth": config.max_depth,
        "max_pages": config.max_pages,
        "user_agent": config.user_agent,
        "respect_robots_txt": config.respect_robots_txt,
        "delay_between_requests": config.delay_between_requests,
        "timeout": config.timeout,
        "user_id": config.user_id,
        "created_at": config.created_at.isoformat() if config.created_at else None,
        "updated_at": config.updated_at.isoformat() if config.updated_at else None
    })

@api_bp.route('/configs/<int:config_id>', methods=['PUT'])
@login_required
def update_config(config_id):
    """更新爬虫配置"""
    config = CrawlerConfig.query.get_or_404(config_id)
    
    # 权限检查：只能修改自己的配置，除非是管理员
    if config.user_id != current_user.id and not current_user.is_admin:
        return jsonify({"error": "权限不足"}), 403
    
    data = request.json
    
    if data.get('name'):
        config.name = data['name']
    if 'description' in data:
        config.description = data['description']
    if 'start_urls' in data:
        config.start_urls = data['start_urls']
    if 'allowed_domains' in data:
        config.allowed_domains = data['allowed_domains']
    if 'max_depth' in data:
        config.max_depth = data['max_depth']
    if 'max_pages' in data:
        config.max_pages = data['max_pages']
    if 'user_agent' in data:
        config.user_agent = data['user_agent']
    if 'respect_robots_txt' in data:
        config.respect_robots_txt = data['respect_robots_txt']
    if 'delay_between_requests' in data:
        config.delay_between_requests = data['delay_between_requests']
    if 'timeout' in data:
        config.timeout = data['timeout']
    
    try:
        from models.database import db
        db.session.commit()
        
        logger.info(f"用户 {current_user.username} 更新了爬虫配置: {config.name}")
        
        return jsonify({
            "status": "success",
            "message": "配置更新成功"
        })
        
    except Exception as e:
        logger.error(f"更新配置失败: {e}")
        return jsonify({"error": f"更新配置失败: {str(e)}"}), 500

@api_bp.route('/configs/<int:config_id>', methods=['DELETE'])
@login_required
def delete_config(config_id):
    """删除爬虫配置"""
    config = CrawlerConfig.query.get_or_404(config_id)
    
    # 权限检查：只能删除自己的配置，除非是管理员
    if config.user_id != current_user.id and not current_user.is_admin:
        return jsonify({"error": "权限不足"}), 403
    
    # 检查是否有任务关联
    tasks = CrawlerTask.query.filter_by(config_id=config_id).count()
    if tasks > 0:
        return jsonify({
            "error": "该配置下存在任务，无法删除",
            "task_count": tasks
        }), 400
    
    try:
        from models.database import db
        db.session.delete(config)
        db.session.commit()
        
        logger.info(f"用户 {current_user.username} 删除了爬虫配置: {config.name}")
        
        return jsonify({
            "status": "success",
            "message": "配置删除成功"
        })
        
    except Exception as e:
        logger.error(f"删除配置失败: {e}")
        return jsonify({"error": f"删除配置失败: {str(e)}"}), 500

# ==================== 爬虫任务管理 ====================

@api_bp.route('/tasks', methods=['GET'])
@login_required
def get_tasks():
    """获取爬虫任务列表"""
    # 普通用户只能看到自己的任务，管理员可以看到所有任务
    if current_user.is_admin:
        tasks = CrawlerTask.query.order_by(CrawlerTask.created_at.desc()).all()
    else:
        tasks = CrawlerTask.query.filter_by(user_id=current_user.id).order_by(CrawlerTask.created_at.desc()).all()
    
    return jsonify({
        "tasks": [
            {
                "id": task.id,
                "name": task.name,
                "status": task.status,
                "progress": task.progress,
                "config_id": task.config_id,
                "user_id": task.user_id,
                "pages_crawled": task.pages_crawled,
                "created_at": task.created_at.isoformat() if task.created_at else None,
                "started_at": task.started_at.isoformat() if task.started_at else None,
                "completed_at": task.completed_at.isoformat() if task.completed_at else None
            }
            for task in tasks
        ]
    })

@api_bp.route('/tasks', methods=['POST'])
@login_required
def create_task():
    """创建爬虫任务"""
    data = request.json
    
    if not data or not data.get('name') or not data.get('config_id'):
        return jsonify({"error": "任务名称和配置ID不能为空"}), 400
    
    # 检查配置是否存在且有权限
    config = CrawlerConfig.query.get(data['config_id'])
    if not config:
        return jsonify({"error": "配置不存在"}), 404
    
    if config.user_id != current_user.id and not current_user.is_admin:
        return jsonify({"error": "权限不足"}), 403
    
    try:
        task = CrawlerTask(
            name=data['name'],
            config_id=data['config_id'],
            user_id=current_user.id,
            status='pending',
            progress=0
        )
        
        from models.database import db
        db.session.add(task)
        db.session.commit()
        
        logger.info(f"用户 {current_user.username} 创建了爬虫任务: {task.name}")
        
        # 异步执行任务（这里只是模拟，实际应该使用 Celery 或 APScheduler）
        # 在实际应用中，这里应该将任务推送到任务队列
        
        return jsonify({
            "status": "success",
            "message": "任务创建成功",
            "task_id": task.id
        }), 201
        
    except Exception as e:
        logger.error(f"创建任务失败: {e}")
        return jsonify({"error": f"创建任务失败: {str(e)}"}), 500

@api_bp.route('/tasks/<int:task_id>', methods=['GET'])
@login_required
def get_task(task_id):
    """获取爬虫任务详情"""
    task = CrawlerTask.query.get_or_404(task_id)
    
    # 权限检查：只能查看自己的任务，除非是管理员
    if task.user_id != current_user.id and not current_user.is_admin:
        return jsonify({"error": "权限不足"}), 403
    
    return jsonify({
        "id": task.id,
        "name": task.name,
        "status": task.status,
        "progress": task.progress,
        "config_id": task.config_id,
        "user_id": task.user_id,
        "pages_crawled": task.pages_crawled,
        "data_collected": task.data_collected,
        "error_message": task.error_message,
        "created_at": task.created_at.isoformat() if task.created_at else None,
        "started_at": task.started_at.isoformat() if task.started_at else None,
        "completed_at": task.completed_at.isoformat() if task.completed_at else None
    })

@api_bp.route('/tasks/<int:task_id>/start', methods=['POST'])
@login_required
def start_task(task_id):
    """启动爬虫任务"""
    task = CrawlerTask.query.get_or_404(task_id)
    
    # 权限检查：只能启动自己的任务，除非是管理员
    if task.user_id != current_user.id and not current_user.is_admin:
        return jsonify({"error": "权限不足"}), 403
    
    # 检查任务状态
    if task.status == 'running':
        return jsonify({"error": "任务已经在运行中"}), 400
    
    if task.status == 'completed':
        return jsonify({"error": "任务已经完成，无法重新启动"}), 400
    
    try:
        # 更新任务状态
        from models.database import db
        from datetime import datetime
        task.status = 'running'
        task.started_at = datetime.utcnow()
        task.progress = 10  # 开始进度设为10%
        db.session.commit()
        
        logger.info(f"用户 {current_user.username} 启动了爬虫任务: {task.name}")
        
        # 在实际应用中，这里应该调用爬虫执行逻辑
        # 例如：crawler.scheduler.schedule_task(task.id)
        
        # 这里模拟调度器执行任务
        if current_app.config.get('SCHEDULER'):
            current_app.config['SCHEDULER'].run_crawler_task(task.config_id, task.user_id)
        
        return jsonify({
            "status": "success",
            "message": "任务启动成功",
            "task_id": task.id
        })
        
    except Exception as e:
        logger.error(f"启动任务失败: {e}")
        return jsonify({"error": f"启动任务失败: {str(e)}"}), 500

@api_bp.route('/tasks/<int:task_id>/stop', methods=['POST'])
@login_required
def stop_task(task_id):
    """停止爬虫任务"""
    task = CrawlerTask.query.get_or_404(task_id)
    
    # 权限检查：只能停止自己的任务，除非是管理员
    if task.user_id != current_user.id and not current_user.is_admin:
        return jsonify({"error": "权限不足"}), 403
    
    # 检查任务状态
    if task.status != 'running':
        return jsonify({"error": "任务未在运行中"}), 400
    
    try:
        # 更新任务状态
        from models.database import db
        task.status = 'cancelled'
        task.progress = 0
        db.session.commit()
        
        logger.info(f"用户 {current_user.username} 停止了爬虫任务: {task.name}")
        
        # 在实际应用中，这里应该停止正在运行的爬虫进程
        
        return jsonify({
            "status": "success",
            "message": "任务停止成功",
            "task_id": task.id
        })
        
    except Exception as e:
        logger.error(f"停止任务失败: {e}")
        return jsonify({"error": f"停止任务失败: {str(e)}"}), 500

@api_bp.route('/tasks/<int:task_id>', methods=['DELETE'])
@login_required
def delete_task(task_id):
    """删除爬虫任务"""
    task = CrawlerTask.query.get_or_404(task_id)
    
    # 权限检查：只能删除自己的任务，除非是管理员
    if task.user_id != current_user.id and not current_user.is_admin:
        return jsonify({"error": "权限不足"}), 403
    
    try:
        from models.database import db
        db.session.delete(task)
        db.session.commit()
        
        logger.info(f"用户 {current_user.username} 删除了爬虫任务: {task.name}")
        
        return jsonify({
            "status": "success",
            "message": "任务删除成功"
        })
        
    except Exception as e:
        logger.error(f"删除任务失败: {e}")
        return jsonify({"error": f"删除任务失败: {str(e)}"}), 500

# ==================== 调度器管理 ====================

@api_bp.route('/scheduler/jobs', methods=['GET'])
@login_required
def get_scheduler_jobs():
    """获取调度器任务列表（仅管理员）"""
    if not current_user.is_admin:
        return jsonify({"error": "权限不足"}), 403
    
    scheduler = current_app.config.get('SCHEDULER')
    if not scheduler:
        return jsonify({"error": "调度器未初始化"}), 500
    
    try:
        jobs = scheduler.get_all_jobs()
        return jsonify({
            "jobs": jobs,
            "count": len(jobs)
        })
    except Exception as e:
        logger.error(f"获取调度器任务失败: {e}")
        return jsonify({"error": f"获取调度器任务失败: {str(e)}"}), 500

@api_bp.route('/scheduler/start', methods=['POST'])
@login_required
def start_scheduler():
    """启动调度器（仅管理员）"""
    if not current_user.is_admin:
        return jsonify({"error": "权限不足"}), 403
    
    scheduler = current_app.config.get('SCHEDULER')
    if not scheduler:
        return jsonify({"error": "调度器未初始化"}), 500
    
    try:
        scheduler.start()
        return jsonify({
            "status": "success",
            "message": "调度器启动成功"
        })
    except Exception as e:
        logger.error(f"启动调度器失败: {e}")
        return jsonify({"error": f"启动调度器失败: {str(e)}"}), 500

@api_bp.route('/scheduler/stop', methods=['POST'])
@login_required
def stop_scheduler():
    """停止调度器（仅管理员）"""
    if not current_user.is_admin:
        return jsonify({"error": "权限不足"}), 403
    
    scheduler = current_app.config.get('SCHEDULER')
    if not scheduler:
        return jsonify({"error": "调度器未初始化"}), 500
    
    try:
        scheduler.stop()
        return jsonify({
            "status": "success",
            "message": "调度器停止成功"
        })
    except Exception as e:
        logger.error(f"停止调度器失败: {e}")
        return jsonify({"error": f"停止调度器失败: {str(e)}"}), 500

# ==================== 数据统计 ====================

@api_bp.route('/stats', methods=['GET'])
@login_required
def get_stats():
    """获取系统统计信息"""
    # 普通用户只能看到自己的统计，管理员可以看到所有统计
    if current_user.is_admin:
        total_configs = CrawlerConfig.query.count()
        total_tasks = CrawlerTask.query.count()
        running_tasks = CrawlerTask.query.filter_by(status='running').count()
        completed_tasks = CrawlerTask.query.filter_by(status='completed').count()
    else:
        total_configs = CrawlerConfig.query.filter_by(user_id=current_user.id).count()
        total_tasks = CrawlerTask.query.filter_by(user_id=current_user.id).count()
        running_tasks = CrawlerTask.query.filter_by(user_id=current_user.id, status='running').count()
        completed_tasks = CrawlerTask.query.filter_by(user_id=current_user.id, status='completed').count()
    
    return jsonify({
        "stats": {
            "total_configs": total_configs,
            "total_tasks": total_tasks,
            "running_tasks": running_tasks,
            "completed_tasks": completed_tasks,
            "user": {
                "id": current_user.id,
                "username": current_user.username,
                "is_admin": current_user.is_admin
            }
        }
    })

# ==================== 工具函数 ====================

@api_bp.route('/tools/validate-url', methods=['POST'])
@login_required
def validate_url():
    """验证URL格式"""
    data = request.json
    url = data.get('url', '').strip()
    
    if not url:
        return jsonify({"valid": False, "message": "URL不能为空"})
    
    # 简单的URL验证
    import re
    url_pattern = re.compile(
        r'^(https?://)?'  # http:// or https://
        r'([a-zA-Z0-9-]+\.)+[a-zA-Z]{2,}'  # domain
        r'(:[0-9]+)?'  # port
        r'(/.*)?$'  # path
    )
    
    if url_pattern.match(url):
        return jsonify({"valid": True, "message": "URL格式正确"})
    else:
        return jsonify({"valid": False, "message": "URL格式不正确"})

@api_bp.route('/tools/extract-domain', methods=['POST'])
@login_required
def extract_domain():
    """提取URL的域名"""
    data = request.json
    url = data.get('url', '').strip()
    
    if not url:
        return jsonify({"error": "URL不能为空"}), 400
    
    try:
        import tldextract
        extracted = tldextract.extract(url)
        domain = f"{extracted.domain}.{extracted.suffix}"
        
        return jsonify({
            "original_url": url,
            "domain": domain,
            "subdomain": extracted.subdomain,
            "tld": extracted.suffix,
            "full_domain": f"{extracted.subdomain}.{domain}" if extracted.subdomain else domain
        })
    except Exception as e:
        logger.error(f"提取域名失败: {e}")
        return jsonify({"error": f"提取域名失败: {str(e)}"}), 500