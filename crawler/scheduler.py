# /app/crawler/scheduler.py
"""
爬虫调度器
"""
import logging
import json
from datetime import datetime
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger
import threading
import time

logger = logging.getLogger(__name__)

class CrawlerScheduler:
    def __init__(self, app):
        self.app = app
        self.scheduler = BackgroundScheduler()
        self.running = False
        self.jobs = {}
        logger.info("初始化爬虫调度器")
    
    def start(self):
        """启动调度器"""
        if not self.running:
            try:
                self.scheduler.start()
                self.running = True
                logger.info("✅ 爬虫调度器已启动")
                
                # 添加示例任务：每30分钟检查一次待处理任务
                self.add_job(
                    job_id='check_pending_tasks',
                    func=self._check_pending_tasks,
                    trigger=IntervalTrigger(minutes=30),
                    name='检查待处理任务'
                )
                
                # 添加示例任务：每天凌晨2点清理旧数据
                self.add_job(
                    job_id='cleanup_old_data',
                    func=self._cleanup_old_data,
                    trigger=CronTrigger(hour=2, minute=0),
                    name='清理旧数据'
                )
                
            except Exception as e:
                logger.error(f"❌ 启动调度器失败: {e}")
                self.running = False
    
    def stop(self):
        """停止调度器"""
        if self.running:
            try:
                self.scheduler.shutdown()
                self.running = False
                logger.info("⏹️ 爬虫调度器已停止")
            except Exception as e:
                logger.error(f"停止调度器失败: {e}")
    
    def add_job(self, job_id, func, trigger, name=None, **kwargs):
        """添加任务"""
        try:
            job = self.scheduler.add_job(
                func=func,
                trigger=trigger,
                id=job_id,
                name=name or job_id,
                **kwargs
            )
            self.jobs[job_id] = job
            logger.info(f"✅ 已添加任务: {name or job_id} (ID: {job_id})")
            return job
        except Exception as e:
            logger.error(f"添加任务失败: {e}")
            return None
    
    def remove_job(self, job_id):
        """移除任务"""
        try:
            if job_id in self.jobs:
                self.scheduler.remove_job(job_id)
                del self.jobs[job_id]
                logger.info(f"已移除任务: {job_id}")
                return True
        except Exception as e:
            logger.error(f"移除任务失败: {e}")
        return False
    
    def get_job_status(self, job_id):
        """获取任务状态"""
        if job_id in self.jobs:
            job = self.jobs[job_id]
            return {
                'id': job.id,
                'name': job.name,
                'next_run_time': str(job.next_run_time) if job.next_run_time else None,
                'trigger': str(job.trigger),
                'running': job.pending
            }
        return None
    
    def get_all_jobs(self):
        """获取所有任务"""
        jobs = []
        for job in self.scheduler.get_jobs():
            jobs.append({
                'id': job.id,
                'name': job.name,
                'next_run_time': str(job.next_run_time) if job.next_run_time else None,
                'trigger': str(job.trigger)
            })
        return jobs
    
    def _check_pending_tasks(self):
        """检查待处理任务（示例函数）"""
        try:
            with self.app.app_context():
                # 这里应该检查数据库中的待处理任务
                # 暂时记录日志
                logger.info("📋 检查待处理爬虫任务...")
                current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                return f"已检查待处理任务 - {current_time}"
        except Exception as e:
            logger.error(f"检查待处理任务失败: {e}")
            return f"检查失败: {str(e)}"
    
    def _cleanup_old_data(self):
        """清理旧数据（示例函数）"""
        try:
            with self.app.app_context():
                logger.info("🧹 清理过期数据...")
                current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                return f"已清理旧数据 - {current_time}"
        except Exception as e:
            logger.error(f"清理旧数据失败: {e}")
            return f"清理失败: {str(e)}"
    
    def run_crawler_task(self, config_id, user_id):
        """运行爬虫任务"""
        try:
            with self.app.app_context():
                logger.info(f"🚀 开始运行爬虫任务 - 配置ID: {config_id}, 用户ID: {user_id}")
                
                # 模拟爬虫任务执行
                import random
                import time as t
                
                # 模拟执行时间
                t.sleep(random.uniform(0.5, 2.0))
                
                # 模拟成功或失败
                success = random.random() > 0.2  # 80%成功率
                
                if success:
                    result = {
                        "status": "completed",
                        "pages_crawled": random.randint(10, 100),
                        "data_size": random.randint(1000, 10000),
                        "message": "爬虫任务执行成功"
                    }
                    logger.info(f"✅ 爬虫任务完成: {result}")
                else:
                    result = {
                        "status": "failed",
                        "error": "模拟错误: 网络请求超时",
                        "message": "爬虫任务执行失败"
                    }
                    logger.error(f"❌ 爬虫任务失败: {result}")
                
                return result
        except Exception as e:
            logger.error(f"运行爬虫任务异常: {e}")
            return {
                "status": "error",
                "error": str(e),
                "message": "爬虫任务执行异常"
            }
    
    def schedule_crawler(self, config_id, user_id, cron_expression=None):
        """调度爬虫任务"""
        try:
            if cron_expression:
                # 使用cron表达式调度
                trigger = CronTrigger.from_crontab(cron_expression)
                job_name = f"crawler_config_{config_id}_cron"
            else:
                # 默认每天运行一次
                trigger = CronTrigger(hour=3, minute=0)
                job_name = f"crawler_config_{config_id}_daily"
            
            job_id = f"crawler_job_{config_id}_{user_id}_{int(datetime.now().timestamp())}"
            
            job = self.add_job(
                job_id=job_id,
                func=self.run_crawler_task,
                trigger=trigger,
                name=job_name,
                args=[config_id, user_id]
            )
            
            if job:
                return {
                    "status": "scheduled",
                    "job_id": job_id,
                    "next_run_time": str(job.next_run_time) if job.next_run_time else None,
                    "message": "爬虫任务已成功调度"
                }
            else:
                return {
                    "status": "error",
                    "message": "调度爬虫任务失败"
                }
        except Exception as e:
            logger.error(f"调度爬虫任务异常: {e}")
            return {
                "status": "error",
                "error": str(e),
                "message": "调度爬虫任务异常"
            }