#!/bin/bash
# 自适应容器环境的启动脚本

echo "🔍 检查环境..."

# 1. 列出所有可能的挂载点
MOUNT_POINTS=("/app" "/opt/1panel/apps/crawler-dashboard" "/data" "/workspace" "$(pwd)")

# 2. 查找包含app.py的目录
APP_DIR=""
for dir in "${MOUNT_POINTS[@]}"; do
    if [ -f "$dir/app.py" ]; then
        APP_DIR="$dir"
        echo "✅ 找到应用目录: $APP_DIR"
        break
    fi
done

# 3. 如果没找到，尝试查找包含requirements.txt的目录
if [ -z "$APP_DIR" ]; then
    echo "⚠️  未找到app.py，尝试其他查找方式..."
    for dir in "${MOUNT_POINTS[@]}"; do
        if [ -f "$dir/requirements.txt" ]; then
            APP_DIR="$dir"
            echo "✅ 通过requirements.txt找到目录: $APP_DIR"
            break
        fi
    done
fi

# 4. 如果还是没找到，使用当前目录
if [ -z "$APP_DIR" ]; then
    APP_DIR="$(pwd)"
    echo "⚠️  未找到明确的应用目录，使用当前目录: $APP_DIR"
fi

# 5. 切换到应用目录
cd "$APP_DIR" || {
    echo "❌ 无法切换到目录: $APP_DIR"
    echo "📁 当前目录内容:"
    ls -la
    exit 1
}

echo "📁 当前目录: $(pwd)"
echo "📄 文件列表:"
ls -la

# 6. 创建必要的文件（如果不存在）
if [ ! -f "requirements.txt" ]; then
    echo "📦 创建默认requirements.txt"
    cat > requirements.txt << 'EOF'
Flask==2.3.0
pymysql==1.1.0
requests==2.31.0
EOF
fi

if [ ! -f "app.py" ]; then
    echo "📝 创建默认app.py"
    cat > app.py << 'EOF'
from flask import Flask, jsonify
import os
import sys

app = Flask(__name__)

@app.route('/')
def index():
    return jsonify({
        "status": "running",
        "directory": os.getcwd(),
        "files": os.listdir('.'),
        "python_version": sys.version,
        "env_vars": dict(os.environ)
    })

@app.route('/debug')
def debug():
    info = {
        "cwd": os.getcwd(),
        "files": os.listdir('.'),
        "python_path": sys.path,
        "container_info": {
            "hostname": os.uname().nodename,
            "platform": sys.platform
        }
    }
    return jsonify(info)

if __name__ == '__main__':
    port = int(os.getenv('PORT', 9065))
    host = os.getenv('HOST', '0.0.0.0')
    print(f"启动应用在 {host}:{port}")
    print(f"工作目录: {os.getcwd()}")
    app.run(host=host, port=port, debug=True)
EOF
fi

# 7. 安装依赖
echo "📦 安装Python依赖..."
pip install --upgrade pip
if [ -f "requirements.txt" ]; then
    pip install -r requirements.txt
else
    pip install flask pymysql requests
fi

# 8. 启动应用
echo "🚀 启动应用..."
echo "访问: http://localhost:${PORT:-9065}"
exec python app.py