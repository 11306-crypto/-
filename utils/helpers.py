"""
辅助函数和工具
"""
import json
import re
import hashlib
import random
import string
from datetime import datetime, timedelta
from urllib.parse import urlparse, urljoin
import logging

logger = logging.getLogger(__name__)

class URLHelper:
    """URL处理辅助类"""
    
    @staticmethod
    def normalize_url(url):
        """标准化URL"""
        if not url:
            return None
        
        url = url.strip()
        
        # 确保URL有协议
        if not url.startswith(('http://', 'https://')):
            url = 'http://' + url
        
        return url
    
    @staticmethod
    def get_domain(url):
        """提取URL的域名"""
        try:
            parsed = urlparse(url)
            return parsed.netloc
        except Exception:
            return None
    
    @staticmethod
    def get_base_url(url):
        """获取URL的基础部分（协议+域名）"""
        try:
            parsed = urlparse(url)
            return f"{parsed.scheme}://{parsed.netloc}"
        except Exception:
            return None
    
    @staticmethod
    def is_same_domain(url1, url2):
        """检查两个URL是否属于同一个域名"""
        domain1 = URLHelper.get_domain(url1)
        domain2 = URLHelper.get_domain(url2)
        
        return domain1 and domain2 and domain1 == domain2
    
    @staticmethod
    def is_valid_url(url):
        """检查URL是否有效"""
        try:
            parsed = urlparse(url)
            return all([parsed.scheme, parsed.netloc])
        except Exception:
            return False
    
    @staticmethod
    def extract_urls_from_text(text):
        """从文本中提取URL"""
        if not text:
            return []
        
        # 使用正则表达式匹配URL
        url_pattern = re.compile(
            r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+'
        )
        
        urls = url_pattern.findall(text)
        
        # 过滤和标准化URL
        valid_urls = []
        for url in urls:
            if URLHelper.is_valid_url(url):
                valid_urls.append(URLHelper.normalize_url(url))
        
        return valid_urls

class TextHelper:
    """文本处理辅助类"""
    
    @staticmethod
    def clean_html(html_text):
        """清理HTML文本，提取纯文本"""
        if not html_text:
            return ""
        
        try:
            # 移除script和style标签
            cleaned = re.sub(r'<script.*?</script>', '', html_text, flags=re.DOTALL)
            cleaned = re.sub(r'<style.*?</style>', '', cleaned, flags=re.DOTALL)
            
            # 移除HTML标签
            cleaned = re.sub(r'<[^>]+>', ' ', cleaned)
            
            # 替换HTML实体
            cleaned = re.sub(r'&nbsp;', ' ', cleaned)
            cleaned = re.sub(r'&amp;', '&', cleaned)
            cleaned = re.sub(r'&lt;', '<', cleaned)
            cleaned = re.sub(r'&gt;', '>', cleaned)
            cleaned = re.sub(r'&quot;', '"', cleaned)
            cleaned = re.sub(r'&#39;', "'", cleaned)
            
            # 合并多个空格和换行
            cleaned = re.sub(r'\s+', ' ', cleaned)
            
            return cleaned.strip()
        except Exception as e:
            logger.error(f"清理HTML文本失败: {e}")
            return html_text
    
    @staticmethod
    def truncate_text(text, max_length=200, suffix="..."):
        """截断文本"""
        if not text:
            return ""
        
        if len(text) <= max_length:
            return text
        
        return text[:max_length - len(suffix)] + suffix
    
    @staticmethod
    def count_words(text):
        """统计文本字数"""
        if not text:
            return 0
        
        # 移除标点符号和多余空格
        cleaned = re.sub(r'[^\w\s]', '', text)
        words = cleaned.split()
        
        return len(words)
    
    @staticmethod
    def extract_keywords(text, max_keywords=10):
        """从文本中提取关键词"""
        if not text:
            return []
        
        # 移除停用词（这里只是简单示例）
        stop_words = {'的', '了', '在', '是', '我', '有', '和', '就', '不', '人', '都', '一', '一个', '上', '也', '很', '到', '说', '要', '去', '你', '会', '着', '没有', '看', '好', '自己', '这'}
        
        # 提取词语
        words = re.findall(r'[\u4e00-\u9fa5]+|[a-zA-Z]+', text.lower())
        
        # 过滤停用词和短词
        filtered_words = [
            word for word in words 
            if word not in stop_words and len(word) > 1
        ]
        
        # 统计词频
        word_counts = {}
        for word in filtered_words:
            word_counts[word] = word_counts.get(word, 0) + 1
        
        # 按词频排序
        sorted_words = sorted(word_counts.items(), key=lambda x: x[1], reverse=True)
        
        # 返回前N个关键词
        return [word for word, count in sorted_words[:max_keywords]]

class SecurityHelper:
    """安全辅助类"""
    
    @staticmethod
    def generate_token(length=32):
        """生成随机令牌"""
        chars = string.ascii_letters + string.digits
        return ''.join(random.choice(chars) for _ in range(length))
    
    @staticmethod
    def hash_string(text, algorithm='sha256'):
        """哈希字符串"""
        if algorithm == 'md5':
            return hashlib.md5(text.encode()).hexdigest()
        elif algorithm == 'sha1':
            return hashlib.sha1(text.encode()).hexdigest()
        elif algorithm == 'sha256':
            return hashlib.sha256(text.encode()).hexdigest()
        else:
            raise ValueError(f"不支持的哈希算法: {algorithm}")
    
    @staticmethod
    def generate_password(length=12):
        """生成随机密码"""
        # 包含大小写字母、数字和特殊字符
        lower = string.ascii_lowercase
        upper = string.ascii_uppercase
        digits = string.digits
        symbols = '!@#$%^&*()_+-=[]{}|;:,.<>?'
        
        # 确保每种类型至少有一个字符
        password = [
            random.choice(lower),
            random.choice(upper),
            random.choice(digits),
            random.choice(symbols)
        ]
        
        # 填充剩余长度
        all_chars = lower + upper + digits + symbols
        password += [random.choice(all_chars) for _ in range(length - 4)]
        
        # 打乱顺序
        random.shuffle(password)
        
        return ''.join(password)
    
    @staticmethod
    def is_strong_password(password):
        """检查密码强度"""
        if len(password) < 8:
            return False
        
        # 检查是否包含大写字母
        if not re.search(r'[A-Z]', password):
            return False
        
        # 检查是否包含小写字母
        if not re.search(r'[a-z]', password):
            return False
        
        # 检查是否包含数字
        if not re.search(r'\d', password):
            return False
        
        # 检查是否包含特殊字符
        if not re.search(r'[!@#$%^&*()_+\-=\[\]{}|;:,.<>?]', password):
            return False
        
        return True

class TimeHelper:
    """时间处理辅助类"""
    
    @staticmethod
    def format_datetime(dt, format_str='%Y-%m-%d %H:%M:%S'):
        """格式化日期时间"""
        if not dt:
            return ""
        
        if isinstance(dt, str):
            try:
                dt = datetime.fromisoformat(dt.replace('Z', '+00:00'))
            except ValueError:
                return dt
        
        return dt.strftime(format_str)
    
    @staticmethod
    def format_timedelta(td):
        """格式化时间间隔"""
        if not td:
            return ""
        
        if isinstance(td, str):
            try:
                # 尝试解析时间间隔字符串
                hours, minutes, seconds = map(float, td.split(':'))
                td = timedelta(hours=hours, minutes=minutes, seconds=seconds)
            except ValueError:
                return td
        
        total_seconds = int(td.total_seconds())
        
        if total_seconds < 60:
            return f"{total_seconds}秒"
        elif total_seconds < 3600:
            minutes = total_seconds // 60
            seconds = total_seconds % 60
            return f"{minutes}分{seconds}秒"
        else:
            hours = total_seconds // 3600
            minutes = (total_seconds % 3600) // 60
            seconds = total_seconds % 60
            return f"{hours}小时{minutes}分{seconds}秒"
    
    @staticmethod
    def time_ago(dt):
        """显示相对时间（例如：3分钟前）"""
        if not dt:
            return ""
        
        now = datetime.utcnow()
        
        if isinstance(dt, str):
            try:
                dt = datetime.fromisoformat(dt.replace('Z', '+00:00'))
            except ValueError:
                return dt
        
        diff = now - dt
        
        if diff.days > 365:
            years = diff.days // 365
            return f"{years}年前"
        elif diff.days > 30:
            months = diff.days // 30
            return f"{months}个月前"
        elif diff.days > 0:
            return f"{diff.days}天前"
        elif diff.seconds > 3600:
            hours = diff.seconds // 3600
            return f"{hours}小时前"
        elif diff.seconds > 60:
            minutes = diff.seconds // 60
            return f"{minutes}分钟前"
        else:
            return "刚刚"

class FileHelper:
    """文件处理辅助类"""
    
    @staticmethod
    def safe_filename(filename):
        """生成安全的文件名"""
        if not filename:
            return ""
        
        # 移除危险字符
        filename = re.sub(r'[^\w\-. ]', '', filename)
        
        # 替换空格为下划线
        filename = filename.replace(' ', '_')
        
        # 限制文件名长度
        if len(filename) > 100:
            name, ext = os.path.splitext(filename)
            filename = name[:100 - len(ext)] + ext
        
        return filename
    
    @staticmethod
    def get_file_extension(filename):
        """获取文件扩展名"""
        if not filename:
            return ""
        
        return os.path.splitext(filename)[1].lower()
    
    @staticmethod
    def is_allowed_file(filename, allowed_extensions):
        """检查文件扩展名是否允许"""
        if not filename:
            return False
        
        ext = FileHelper.get_file_extension(filename)
        return ext in allowed_extensions

class JSONHelper:
    """JSON处理辅助类"""
    
    @staticmethod
    def safe_json_loads(json_str, default=None):
        """安全地解析JSON字符串"""
        if not json_str:
            return default
        
        try:
            return json.loads(json_str)
        except (json.JSONDecodeError, TypeError):
            return default
    
    @staticmethod
    def safe_json_dumps(data, default=None):
        """安全地序列化为JSON字符串"""
        if data is None:
            return default
        
        try:
            return json.dumps(data, ensure_ascii=False, indent=2)
        except (TypeError, ValueError):
            return default

class ValidationHelper:
    """验证辅助类"""
    
    @staticmethod
    def validate_email(email):
        """验证邮箱格式"""
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return re.match(pattern, email) is not None
    
    @staticmethod
    def validate_phone(phone):
        """验证手机号码格式"""
        pattern = r'^1[3-9]\d{9}$'
        return re.match(pattern, phone) is not None
    
    @staticmethod
    def validate_id_card(id_card):
        """验证身份证号码格式"""
        pattern = r'^\d{17}[\dXx]$'
        return re.match(pattern, id_card) is not None

class PaginationHelper:
    """分页辅助类"""
    
    @staticmethod
    def get_pagination_info(page, per_page, total_items):
        """获取分页信息"""
        total_pages = (total_items + per_page - 1) // per_page
        
        return {
            'page': page,
            'per_page': per_page,
            'total_items': total_items,
            'total_pages': total_pages,
            'has_prev': page > 1,
            'has_next': page < total_pages,
            'prev_page': page - 1 if page > 1 else None,
            'next_page': page + 1 if page < total_pages else None,
        }

# 导入os模块（在FileHelper中使用）
import os

# 设置模块级别的导入
__all__ = [
    'URLHelper',
    'TextHelper',
    'SecurityHelper',
    'TimeHelper',
    'FileHelper',
    'JSONHelper',
    'ValidationHelper',
    'PaginationHelper',
]