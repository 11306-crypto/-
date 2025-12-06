#!/usr/bin/env python3
"""
WSGI入口文件 - 1Panel需要这个文件来启动应用
"""

import sys
import os

# 添加项目目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# 导入应用工厂
from app import create_app

# 创建应用实例
application = create_app()

if __name__ == "__main__":
    # 开发模式直接运行
    application.run(host="0.0.0.0", port=8001, debug=True)