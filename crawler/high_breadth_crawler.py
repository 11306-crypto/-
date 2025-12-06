#!/usr/bin/env python3
"""
高广度互联网爬虫
支持配置种子站点，广度优先算法
"""

import asyncio
import aiohttp
import logging
import random
import time
import json
import hashlib
from typing import List, Dict, Set, Tuple, Optional
from urllib.parse import urlparse, urljoin, urldefrag
from collections import deque, defaultdict
import re
from datetime import datetime
import html2text
from bs4 import BeautifulSoup
import tldextract

logger = logging.getLogger(__name__)

class HighBreadthCrawler:
    """高广度爬虫，专注于发现更多域名和站点"""
    
    def __init__(self, config: Dict):
        """
        初始化爬虫
        :param config: 爬虫配置字典
        """
        self.config = config
        self.session_id = f"crawl_{int(time.time())}_{random.randint(1000, 9999)}"
        
        # 从配置中获取参数
        self.seed_urls = config.get('seed_urls', [])
        self.max_depth = config.get('max_depth', 2)
        self.max_pages_total = config.get('max_pages_total', 500)
        self.max_pages_per_domain = config.get('max_pages_per_domain', 10)
        
        # 爬取规则
        self.allowed_domains = set(config.get('allowed_domains', []))
        self.excluded_patterns = config.get('excluded_patterns', [])
        self.required_keywords = config.get('required_keywords', [])
        self.excluded_keywords = config.get('excluded_keywords', [])
        
        # 请求配置
        self.delay_range = (
            config.get('request_delay_min', 1.0),
            config.get('request_delay_max', 3.0)
        )
        self.timeout = config.get('timeout', 10)
        self.concurrent_workers = config.get('concurrent_workers', 3)
        
        # 初始化数据结构
        self.visited_urls: Set[str] = set()
        self.domain_stats: Dict[str, Dict] = defaultdict(lambda: {
            'pages_crawled': 0,
            'max_depth': 0,
            'first_seen': None,
            'last_seen': None
        })
        
        # 使用广度优先队列
        self.url_queue = deque()  # (url, depth, parent_url, parent_domain)
        
        # HTML转文本工具
        self.html_converter = html2text.HTML2Text()
        self.html_converter.ignore_links = False
        self.html_converter.ignore_images = True
        
        # 结果存储
        self.results = []
        self.stats = {
            'start_time': datetime.now(),
            'pages_crawled': 0,
            'domains_discovered': 0,
            'domains_crawled': 0,
            'total_links_found': 0,
            'relevant_pages': 0
        }
        
        logger.info(f"✅ 高广度爬虫初始化完成，种子URL: {len(self.seed_urls)}个")
    
    def initialize_queue(self):
        """初始化队列"""
        for seed_url in self.seed_urls:
            parsed = urlparse(seed_url)
            domain = parsed.netloc
            if not domain:
                continue
                
            self.url_queue.append((seed_url, 0, None, domain))
            self.domain_stats[domain]['first_seen'] = datetime.now()
            logger.info(f"添加到队列: {seed_url} (深度: 0)")
    
    def should_crawl_domain(self, domain: str) -> bool:
        """检查是否应该爬取该域名"""
        # 检查域名限制
        if self.allowed_domains and domain not in self.allowed_domains:
            return False
        
        # 检查排除模式
        for pattern in self.excluded_patterns:
            if pattern in domain:
                return False
        
        # 检查每域名页数限制
        if self.domain_stats[domain]['pages_crawled'] >= self.max_pages_per_domain:
            return False
        
        return True
    
    def extract_domain_info(self, url: str) -> Dict:
        """提取域名详细信息"""
        extracted = tldextract.extract(url)
        return {
            'domain': extracted.domain,
            'suffix': extracted.suffix,
            'registered_domain': f"{extracted.domain}.{extracted.suffix}",
            'subdomain': extracted.subdomain
        }
    
    def is_relevant_content(self, text: str, url: str) -> Tuple[bool, List[str], float]:
        """判断内容相关性并提取关键词"""
        text_lower = text.lower()
        
        # 检查排除关键词
        for keyword in self.excluded_keywords:
            if keyword.lower() in text_lower:
                return False, [], 0.0
        
        # 提取找到的关键词
        found_keywords = []
        for keyword in self.required_keywords:
            if keyword.lower() in text_lower:
                found_keywords.append(keyword)
        
        # 计算相关性分数
        relevance_score = 0.0
        if found_keywords:
            # 基于关键词数量和密度评分
            keyword_count = len(found_keywords)
            word_count = len(text_lower.split())
            density = keyword_count / max(word_count, 1) * 1000
            
            relevance_score = min(keyword_count * 10 + density, 100)
        
        # 如果有关键词要求但没有找到，则认为不相关
        if self.required_keywords and not found_keywords:
            return False, [], relevance_score
        
        is_relevant = relevance_score >= 20  # 阈值
        
        return is_relevant, found_keywords, relevance_score
    
    async def crawl_page(self, session: aiohttp.ClientSession, url: str, depth: int, 
                        parent_url: Optional[str], parent_domain: str) -> List[Dict]:
        """爬取单个页面"""
        # 检查限制
        if depth > self.max_depth:
            return []
        
        if url in self.visited_urls:
            return []
        
        parsed = urlparse(url)
        domain = parsed.netloc
        
        # 域名检查
        if not self.should_crawl_domain(domain):
            return []
        
        # 总量检查
        if self.stats['pages_crawled'] >= self.max_pages_total:
            return []
        
        # 随机延迟
        await asyncio.sleep(random.uniform(*self.delay_range))
        
        logger.info(f"🌐 爬取 [{depth}/{self.max_depth}] {url}")
        
        try:
            headers = {
                'User-Agent': random.choice(self.config.get('user_agents', [
                    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
                ]))
            }
            
            start_time = time.time()
            async with session.get(url, headers=headers, timeout=self.timeout) as response:
                response_time = time.time() - start_time
                
                if response.status != 200:
                    logger.warning(f"HTTP {response.status}: {url}")
                    return []
                
                html = await response.text()
                content_type = response.headers.get('Content-Type', '')
                
                # 解析内容
                soup = BeautifulSoup(html, 'html.parser')
                
                # 提取基本信息
                title = soup.title.string if soup.title else ""
                description = ""
                meta_desc = soup.find('meta', attrs={'name': 'description'})
                if meta_desc and meta_desc.get('content'):
                    description = meta_desc['content']
                
                # 转换为文本
                text = self.html_converter.handle(html)
                
                # 分析相关性
                is_relevant, found_keywords, relevance_score = self.is_relevant_content(
                    f"{title} {description} {text}", url
                )
                
                # 提取所有链接
                links = []
                for link in soup.find_all('a', href=True):
                    href = link.get('href', '').strip()
                    if not href or href.startswith(('#', 'javascript:', 'mailto:', 'tel:')):
                        continue
                    
                    full_url = urljoin(url, href)
                    full_url, _ = urldefrag(full_url)
                    
                    if full_url.startswith(('http://', 'https://')):
                        links.append(full_url)
                
                # 统计链接类型
                internal_links = []
                external_links = []
                for link in links:
                    link_domain = urlparse(link).netloc
                    if link_domain == domain:
                        internal_links.append(link)
                    else:
                        external_links.append(link)
                
                # 创建结果记录
                result = {
                    'url': url,
                    'parent_url': parent_url,
                    'parent_domain': parent_domain,
                    'depth': depth,
                    'domain': domain,
                    'domain_info': self.extract_domain_info(url),
                    'title': title[:500],
                    'description': description[:1000],
                    'content_snippet': text[:2000],
                    'full_content': html if self.config.get('save_full_content', False) else '',
                    'status_code': response.status,
                    'content_type': content_type,
                    'content_length': len(html),
                    'response_time': response_time,
                    'internal_links_count': len(internal_links),
                    'external_links_count': len(external_links),
                    'outgoing_links': links[:50],  # 限制数量
                    'keywords_found': found_keywords,
                    'is_relevant': is_relevant,
                    'relevance_score': relevance_score,
                    'crawled_at': datetime.now(),
                    'task_id': self.config.get('task_id')
                }
                
                # 更新统计
                self.visited_urls.add(url)
                self.domain_stats[domain]['pages_crawled'] += 1
                self.domain_stats[domain]['max_depth'] = max(
                    self.domain_stats[domain]['max_depth'], depth
                )
                self.domain_stats[domain]['last_seen'] = datetime.now()
                
                self.stats['pages_crawled'] += 1
                if is_relevant:
                    self.stats['relevant_pages'] += 1
                
                if domain not in self.stats['domains_crawled']:
                    self.stats['domains_crawled'] += 1
                
                self.stats['total_links_found'] += len(links)
                
                self.results.append(result)
                
                # 返回新发现的链接供进一步爬取
                new_links = []
                if depth < self.max_depth:
                    # 广度优先：优先添加外部链接（跨域）
                    for link in external_links:
                        link_domain = urlparse(link).netloc
                        if (link not in self.visited_urls and 
                            self.should_crawl_domain(link_domain)):
                            new_links.append((link, depth + 1, url, domain))
                    
                    # 然后添加内部链接
                    for link in internal_links[:10]:  # 限制内部链接数量，避免陷入单一站点
                        if link not in self.visited_urls:
                            new_links.append((link, depth + 1, url, domain))
                
                logger.debug(f"📊 页面统计: 链接={len(links)} 内部={len(internal_links)} 外部={len(external_links)} 相关={is_relevant}")
                
                return new_links
                
        except Exception as e:
            logger.error(f"❌ 爬取失败 {url}: {e}")
            return []
    
    async def run_async(self):
        """异步运行爬虫"""
        logger.info(f"🚀 开始高广度爬虫任务，目标深度: {self.max_depth}")
        
        # 初始化队列
        self.initialize_queue()
        
        # 创建aiohttp会话
        connector = aiohttp.TCPConnector(limit=self.concurrent_workers)
        async with aiohttp.ClientSession(connector=connector) as session:
            
            # 创建任务队列
            tasks = set()
            
            while self.url_queue or tasks:
                # 添加新任务到队列
                while len(tasks) < self.concurrent_workers and self.url_queue:
                    url, depth, parent_url, parent_domain = self.url_queue.popleft()
                    
                    task = asyncio.create_task(
                        self.crawl_page(session, url, depth, parent_url, parent_domain)
                    )
                    tasks.add(task)
                
                if tasks:
                    # 等待任意任务完成
                    done, pending = await asyncio.wait(
                        tasks, return_when=asyncio.FIRST_COMPLETED
                    )
                    
                    for done_task in done:
                        try:
                            new_links = done_task.result()
                            # 将新链接加入队列
                            for link_info in new_links:
                                self.url_queue.append(link_info)
                        except Exception as e:
                            logger.error(f"任务处理错误: {e}")
                        
                        tasks.remove(done_task)
                
                # 定期报告进度
                if self.stats['pages_crawled'] % 10 == 0:
                    self.report_progress()
                
                # 检查总量限制
                if self.stats['pages_crawled'] >= self.max_pages_total:
                    logger.info("已达到最大页面数量限制")
                    break
        
        # 取消剩余任务
        for task in tasks:
            task.cancel()
        
        # 最终报告
        self.report_final()
        
        return {
            'results': self.results,
            'stats': self.stats,
            'domain_stats': dict(self.domain_stats)
        }
    
    def run(self):
        """同步运行接口"""
        return asyncio.run(self.run_async())
    
    def report_progress(self):
        """报告进度"""
        domains = len(self.domain_stats)
        logger.info(
            f"📈 进度: 页面={self.stats['pages_crawled']}/{self.max_pages_total} "
            f"域名={domains} 相关={self.stats['relevant_pages']} "
            f"队列={len(self.url_queue)}"
        )
    
    def report_final(self):
        """生成最终报告"""
        logger.info("=" * 60)
        logger.info("🎉 高广度爬虫任务完成！")
        logger.info(f"总爬取页面: {self.stats['pages_crawled']}")
        logger.info(f"发现域名: {len(self.domain_stats)}")
        logger.info(f"相关页面: {self.stats['relevant_pages']}")
        logger.info(f"总链接数: {self.stats['total_links_found']}")
        
        # 域名排名
        sorted_domains = sorted(
            self.domain_stats.items(),
            key=lambda x: x[1]['pages_crawled'],
            reverse=True
        )[:10]
        
        logger.info("🏆 热门域名:")
        for domain, stats in sorted_domains:
            logger.info(f"  {domain}: {stats['pages_crawled']} 页面")
        
        logger.info("=" * 60)

# 使用示例
if __name__ == "__main__":
    # 示例配置
    sample_config = {
        'seed_urls': [
            'https://news.ycombinator.com',
            'https://github.com/trending',
            'https://lobste.rs'
        ],
        'max_depth': 2,
        'max_pages_total': 100,
        'max_pages_per_domain': 5,
        'allowed_domains': [],
        'excluded_patterns': ['ad.', 'track.', 'analytics'],
        'required_keywords': ['python', 'programming', 'tutorial'],
        'request_delay_min': 1.0,
        'request_delay_max': 3.0,
        'timeout': 10,
        'concurrent_workers': 3,
        'save_full_content': False
    }
    
    crawler = HighBreadthCrawler(sample_config)
    results = crawler.run()
    print(f"爬取完成！共获取 {len(results['results'])} 个页面")