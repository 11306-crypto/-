#!/bin/bash
# crawler-dashboard 启动脚本
# 位置：/opt/1panel/apps/crawler-dashboard/start.sh

# 进入项目目录
cd /opt/1panel/apps/crawler-dashboard

# 检查并创建日志目录
mkdir -p logs
mkdir -p data/exports
mkdir -p temp

echo "🔧 开始启动爬虫可视化系统..."
echo "📁 当前目录: $(pwd)"

# 检查虚拟环境
if [ ! -d "venv" ]; then
    echo "🔄 正在创建Python虚拟环境..."
    python3 -m venv venv
fi

# 激活虚拟环境
echo "🔌 激活虚拟环境..."
source venv/bin/activate

# 检查依赖
if [ ! -f "requirements.txt" ]; then
    echo "❌ 错误: requirements.txt 文件不存在!"
    exit 1
fi

# 安装/更新依赖
echo "📦 检查Python依赖..."
pip install --upgrade pip
pip install -r requirements.txt

# 检查数据库初始化
if [ ! -f "data/INITIALIZED" ]; then
    echo "🗄️ 初始化数据库..."
    python init_database.py
    if [ $? -eq 0 ]; then
        touch data/INITIALIZED
        echo "✅ 数据库初始化完成"
    else
        echo "❌ 数据库初始化失败"
        exit 1
    fi
fi

# 设置环境变量
export FLASK_APP=app.py
export FLASK_ENV=production
export PYTHONPATH=/opt/1panel/apps/crawler-dashboard:$PYTHONPATH

echo "🚀 启动参数:"
echo "   - 主机: 0.0.0.0"
echo "   - 端口: 9035"
echo "   - Workers: 4"
echo "   - 超时: 120秒"

# 启动Gunicorn服务器
echo "🎯 启动Gunicorn服务器..."
exec gunicorn \
    --workers=4 \
    --bind=0.0.0.0:9065 \
    --timeout=120 \
    --access-logfile logs/gunicorn_access.log \
    --error-logfile logs/gunicorn_error.log \
    --capture-output \
    --log-level info \
    "app:create_app()"