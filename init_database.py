#!/usr/bin/env python3
"""
通过1Panel的MySQL初始化脚本
"""

import pymysql
from pymysql.constants import CLIENT

# 1Panel MySQL连接信息（根据您的实际信息修改）
DB_CONFIG = {
    'host': 'localhost',
    'port': 3306,
    'user': 'crawler_user',      # 1Panel中创建的用户
    'password': '8TwTm7sZW66FkAca',  # 替换为实际密码
    'database': 'crawler_db',
    'charset': 'utf8mb4',
    'client_flag': CLIENT.MULTI_STATEMENTS
}

def init_database():
    """初始化数据库表结构"""
    
    sql_statements = '''
    -- 爬虫配置表（存储种子站点和爬取规则）
    CREATE TABLE IF NOT EXISTS crawler_configs (
        id INT AUTO_INCREMENT PRIMARY KEY,
        config_name VARCHAR(100) UNIQUE NOT NULL,
        config_type ENUM('seed', 'rule', 'global') DEFAULT 'seed',
        
        -- 种子配置
        seed_urls JSON,  -- 种子URL列表
        max_depth INT DEFAULT 2,
        max_pages_total INT DEFAULT 100,
        max_pages_per_domain INT DEFAULT 5,
        
        -- 爬取规则
        allowed_domains JSON,
        excluded_patterns JSON,
        required_keywords JSON,
        excluded_keywords JSON,
        
        -- 请求配置
        request_delay_min FLOAT DEFAULT 1.0,
        request_delay_max FLOAT DEFAULT 3.0,
        timeout INT DEFAULT 10,
        concurrent_workers INT DEFAULT 3,
        
        -- 调度配置
        schedule_enabled BOOLEAN DEFAULT FALSE,
        schedule_cron VARCHAR(50),  -- Cron表达式
        schedule_timezone VARCHAR(50) DEFAULT 'Asia/Shanghai',
        
        -- 状态
        is_active BOOLEAN DEFAULT TRUE,
        last_run_time TIMESTAMP NULL,
        next_run_time TIMESTAMP NULL,
        
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

    -- 爬虫任务表
    CREATE TABLE IF NOT EXISTS crawler_tasks (
        id INT AUTO_INCREMENT PRIMARY KEY,
        config_id INT,
        task_uuid VARCHAR(36) UNIQUE NOT NULL,
        status ENUM('pending', 'running', 'paused', 'completed', 'failed', 'stopped') DEFAULT 'pending',
        start_time TIMESTAMP NULL,
        end_time TIMESTAMP NULL,
        pages_crawled INT DEFAULT 0,
        pages_failed INT DEFAULT 0,
        domains_crawled INT DEFAULT 0,
        progress FLOAT DEFAULT 0.0,
        log_file_path VARCHAR(500),
        error_message TEXT,
        
        FOREIGN KEY (config_id) REFERENCES crawler_configs(id) ON DELETE SET NULL,
        INDEX idx_status (status),
        INDEX idx_start_time (start_time)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

    -- 爬取结果表（支持高广度爬取）
    CREATE TABLE IF NOT EXISTS crawled_pages (
        id INT AUTO_INCREMENT PRIMARY KEY,
        task_id INT,
        url VARCHAR(1000) NOT NULL,
        parent_url VARCHAR(1000),
        depth INT NOT NULL DEFAULT 0,
        domain VARCHAR(255),
        title VARCHAR(500),
        description TEXT,
        content_snippet TEXT,
        full_content LONGTEXT,
        status_code INT,
        content_type VARCHAR(100),
        content_length INT,
        
        -- 链接分析（用于广度优先爬取）
        outgoing_links JSON,
        internal_links_count INT DEFAULT 0,
        external_links_count INT DEFAULT 0,
        
        -- 关键词分析
        keywords_found JSON,
        keyword_density JSON,
        is_relevant BOOLEAN DEFAULT FALSE,
        relevance_score FLOAT DEFAULT 0.0,
        
        -- 元数据
        response_time FLOAT,
        redirected_from VARCHAR(1000),
        language VARCHAR(10),
        charset VARCHAR(50),
        
        crawled_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        
        FOREIGN KEY (task_id) REFERENCES crawler_tasks(id) ON DELETE CASCADE,
        INDEX idx_url (url(200)),
        INDEX idx_domain (domain),
        INDEX idx_depth (depth),
        INDEX idx_crawled_at (crawled_at),
        INDEX idx_relevant (is_relevant),
        INDEX idx_task_domain (task_id, domain),
        FULLTEXT ft_content (title, description, content_snippet)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

    -- 域名统计表（用于监控广度）
    CREATE TABLE IF NOT EXISTS domain_stats (
        id INT AUTO_INCREMENT PRIMARY KEY,
        task_id INT,
        domain VARCHAR(255) NOT NULL,
        pages_crawled INT DEFAULT 0,
        pages_relevant INT DEFAULT 0,
        avg_depth FLOAT DEFAULT 0.0,
        avg_response_time FLOAT DEFAULT 0.0,
        first_crawled TIMESTAMP NULL,
        last_crawled TIMESTAMP NULL,
        
        FOREIGN KEY (task_id) REFERENCES crawler_tasks(id) ON DELETE CASCADE,
        UNIQUE KEY uk_task_domain (task_id, domain)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

    -- 关键词统计表
    CREATE TABLE IF NOT EXISTS keyword_stats (
        id INT AUTO_INCREMENT PRIMARY KEY,
        keyword VARCHAR(100) NOT NULL,
        total_occurrences INT DEFAULT 0,
        total_pages INT DEFAULT 0,
        last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
        
        INDEX idx_keyword (keyword)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

    -- 插入默认配置
    INSERT IGNORE INTO crawler_configs (config_name, config_type, seed_urls, max_depth, max_pages_total, max_pages_per_domain) 
    VALUES 
    ('default_high_breadth', 'seed', 
     '["https://news.ycombinator.com", "https://github.com/trending", "https://lobste.rs"]',
     2, 500, 10),
     
    ('tech_blogs', 'seed',
     '["https://realpython.com", "https://dev.to", "https://medium.com/topic/programming"]',
     2, 300, 8);
    '''
    
    try:
        conn = pymysql.connect(**DB_CONFIG)
        with conn.cursor() as cursor:
            # 执行所有SQL语句
            for statement in sql_statements.split(';'):
                if statement.strip():
                    cursor.execute(statement + ';')
            conn.commit()
        print("✅ 数据库表创建成功！")
        
        # 验证表创建
        with conn.cursor() as cursor:
            cursor.execute("SHOW TABLES")
            tables = cursor.fetchall()
            print("📊 已创建的表:")
            for table in tables:
                print(f"  - {table[0]}")
        
    except Exception as e:
        print(f"❌ 数据库初始化失败: {e}")
    finally:
        if 'conn' in locals():
            conn.close()

if __name__ == '__main__':
    init_database()