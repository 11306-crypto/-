"""
表单验证器
"""
import re
from urllib.parse import urlparse
from flask import flash

class Validator:
    """验证器基类"""
    
    @staticmethod
    def validate_required(field_name, value):
        """验证必填字段"""
        if not value or not str(value).strip():
            return f"{field_name}不能为空"
        return None
    
    @staticmethod
    def validate_length(field_name, value, min_length=None, max_length=None):
        """验证字段长度"""
        if value is None:
            return None
        
        value_str = str(value).strip()
        
        if min_length is not None and len(value_str) < min_length:
            return f"{field_name}至少需要{min_length}个字符"
        
        if max_length is not None and len(value_str) > max_length:
            return f"{field_name}不能超过{max_length}个字符"
        
        return None
    
    @staticmethod
    def validate_email(email):
        """验证邮箱格式"""
        if not email:
            return "邮箱不能为空"
        
        email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if not re.match(email_pattern, email):
            return "邮箱格式不正确"
        
        return None
    
    @staticmethod
    def validate_username(username):
        """验证用户名"""
        # 检查是否为空
        error = Validator.validate_required("用户名", username)
        if error:
            return error
        
        # 检查长度
        error = Validator.validate_length("用户名", username, min_length=3, max_length=50)
        if error:
            return error
        
        # 检查格式（只允许字母、数字、下划线）
        if not re.match(r'^[a-zA-Z0-9_]+$', username):
            return "用户名只能包含字母、数字和下划线"
        
        # 检查是否以字母开头
        if not re.match(r'^[a-zA-Z]', username):
            return "用户名必须以字母开头"
        
        return None
    
    @staticmethod
    def validate_password(password, confirm_password=None):
        """验证密码"""
        # 检查是否为空
        error = Validator.validate_required("密码", password)
        if error:
            return error
        
        # 检查长度
        if len(password) < 6:
            return "密码至少需要6个字符"
        
        if len(password) > 100:
            return "密码不能超过100个字符"
        
        # 检查密码强度（可选）
        # 至少包含一个字母和一个数字
        if not re.search(r'[a-zA-Z]', password) or not re.search(r'\d', password):
            return "密码应包含字母和数字"
        
        # 检查确认密码
        if confirm_password is not None and password != confirm_password:
            return "两次输入的密码不一致"
        
        return None
    
    @staticmethod
    def validate_url(url, require_scheme=True):
        """验证URL格式"""
        if not url:
            return "URL不能为空"
        
        # 基本的URL格式检查
        try:
            result = urlparse(url)
            
            if require_scheme and not result.scheme:
                return "URL必须包含协议（如http://或https://）"
            
            if not result.netloc and not result.path:
                return "URL格式不正确"
            
            # 检查是否包含有效域名
            if result.netloc and '.' not in result.netloc:
                return "URL必须包含有效的域名"
            
        except Exception:
            return "URL格式不正确"
        
        return None
    
    @staticmethod
    def validate_url_list(urls_string):
        """验证URL列表（逗号分隔）"""
        if not urls_string:
            return "URL列表不能为空"
        
        urls = [url.strip() for url in urls_string.split(',') if url.strip()]
        
        if not urls:
            return "至少需要提供一个URL"
        
        for url in urls:
            error = Validator.validate_url(url, require_scheme=True)
            if error:
                return f"URL '{url}' 格式不正确: {error}"
        
        return None
    
    @staticmethod
    def validate_domain_list(domains_string):
        """验证域名列表（逗号分隔）"""
        if not domains_string:
            return None  # 允许为空
        
        domains = [domain.strip() for domain in domains_string.split(',') if domain.strip()]
        
        for domain in domains:
            # 简单的域名格式检查
            if not re.match(r'^[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$', domain):
                return f"域名 '{domain}' 格式不正确"
        
        return None
    
    @staticmethod
    def validate_integer(field_name, value, min_value=None, max_value=None):
        """验证整数"""
        if value is None or value == '':
            return None
        
        try:
            int_value = int(value)
        except ValueError:
            return f"{field_name}必须是整数"
        
        if min_value is not None and int_value < min_value:
            return f"{field_name}不能小于{min_value}"
        
        if max_value is not None and int_value > max_value:
            return f"{field_name}不能大于{max_value}"
        
        return None
    
    @staticmethod
    def validate_float(field_name, value, min_value=None, max_value=None):
        """验证浮点数"""
        if value is None or value == '':
            return None
        
        try:
            float_value = float(value)
        except ValueError:
            return f"{field_name}必须是数字"
        
        if min_value is not None and float_value < min_value:
            return f"{field_name}不能小于{min_value}"
        
        if max_value is not None and float_value > max_value:
            return f"{field_name}不能大于{max_value}"
        
        return None
    
    @staticmethod
    def validate_cron_expression(cron_expr):
        """验证Cron表达式"""
        if not cron_expr:
            return None  # 允许为空
        
        # 简单的Cron表达式验证
        parts = cron_expr.strip().split()
        
        if len(parts) != 5:
            return "Cron表达式必须是5个字段（分 时 日 月 周）"
        
        # 验证每个字段
        for i, part in enumerate(parts):
            if part == '*':
                continue
            
            # 检查范围格式
            if '/' in part:
                # 处理步长
                step_part = part.split('/')[0]
                if step_part != '*' and '-' not in step_part:
                    return f"第{i+1}个字段格式不正确"
            elif '-' in part:
                # 处理范围
                range_parts = part.split('-')
                if len(range_parts) != 2:
                    return f"第{i+1}个字段格式不正确"
            elif ',' in part:
                # 处理列表
                list_parts = part.split(',')
                for item in list_parts:
                    if not item.isdigit():
                        return f"第{i+1}个字段格式不正确"
            else:
                # 单个值
                if not part.isdigit():
                    return f"第{i+1}个字段格式不正确"
        
        return None

class FormValidator:
    """表单验证器"""
    
    @staticmethod
    def validate_login_form(username, password):
        """验证登录表单"""
        errors = []
        
        # 验证用户名
        error = Validator.validate_required("用户名", username)
        if error:
            errors.append(error)
        
        # 验证密码
        error = Validator.validate_required("密码", password)
        if error:
            errors.append(error)
        
        return errors
    
    @staticmethod
    def validate_register_form(username, email, password, confirm_password):
        """验证注册表单"""
        errors = []
        
        # 验证用户名
        error = Validator.validate_username(username)
        if error:
            errors.append(error)
        
        # 验证邮箱
        error = Validator.validate_email(email)
        if error:
            errors.append(error)
        
        # 验证密码
        error = Validator.validate_password(password, confirm_password)
        if error:
            errors.append(error)
        
        return errors
    
    @staticmethod
    def validate_config_form(name, start_urls, allowed_domains, max_depth, max_pages, 
                            delay_between_requests, timeout):
        """验证爬虫配置表单"""
        errors = []
        
        # 验证配置名称
        error = Validator.validate_required("配置名称", name)
        if error:
            errors.append(error)
        
        error = Validator.validate_length("配置名称", name, max_length=100)
        if error:
            errors.append(error)
        
        # 验证起始URL
        error = Validator.validate_url_list(start_urls)
        if error:
            errors.append(error)
        
        # 验证允许的域名
        error = Validator.validate_domain_list(allowed_domains)
        if error:
            errors.append(error)
        
        # 验证最大深度
        error = Validator.validate_integer("最大深度", max_depth, min_value=1, max_value=10)
        if error:
            errors.append(error)
        
        # 验证最大页面数
        error = Validator.validate_integer("最大页面数", max_pages, min_value=1, max_value=10000)
        if error:
            errors.append(error)
        
        # 验证请求间隔
        error = Validator.validate_float("请求间隔", delay_between_requests, min_value=0, max_value=60)
        if error:
            errors.append(error)
        
        # 验证超时时间
        error = Validator.validate_integer("超时时间", timeout, min_value=1, max_value=300)
        if error:
            errors.append(error)
        
        return errors
    
    @staticmethod
    def validate_task_form(name, config_id):
        """验证爬虫任务表单"""
        errors = []
        
        # 验证任务名称
        error = Validator.validate_required("任务名称", name)
        if error:
            errors.append(error)
        
        error = Validator.validate_length("任务名称", name, max_length=100)
        if error:
            errors.append(error)
        
        # 验证配置ID
        error = Validator.validate_required("配置", config_id)
        if error:
            errors.append(error)
        
        try:
            config_id_int = int(config_id)
            if config_id_int <= 0:
                errors.append("配置ID无效")
        except ValueError:
            errors.append("配置ID必须是数字")
        
        return errors
    
    @staticmethod
    def validate_profile_form(email, current_password, new_password, confirm_password):
        """验证个人资料表单"""
        errors = []
        
        # 验证邮箱
        error = Validator.validate_email(email)
        if error:
            errors.append(error)
        
        # 如果提供了当前密码，则验证新密码
        if current_password or new_password or confirm_password:
            if not current_password:
                errors.append("请输入当前密码")
            else:
                error = Validator.validate_password(new_password, confirm_password)
                if error:
                    errors.append(error)
        
        return errors

def flash_errors(errors):
    """将错误列表显示为Flash消息"""
    for error in errors:
        flash(error, 'error')