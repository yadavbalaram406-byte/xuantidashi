#!/bin/bash
# ============================================================
#  选题论证大师 · VPS 首次环境初始化脚本
#  在 VPS 上执行: scp setup-server.sh root@VPS:/tmp/ && ssh root@VPS "bash /tmp/setup-server.sh"
# ============================================================
set -e

echo "========================================="
echo "  选题论证大师 · 服务器环境初始化"
echo "========================================="

# ── 1. 系统依赖 ──
echo ""
echo "📦 [1/6] 安装系统依赖…"
apt update -qq
apt install -y -qq python3 python3-pip python3-venv nginx certbot python3-certbot-nginx

# ── 2. 创建目录 ──
echo ""
echo "📁 [2/6] 创建应用目录…"
mkdir -p /opt/xuantidashi

# ── 3. Python 虚拟环境 ──
echo ""
echo "🐍 [3/6] 创建 Python 虚拟环境…"
python3 -m venv /opt/xuantidashi/venv

# ── 4. 安装 Python 依赖 ──
echo ""
echo "📦 [4/6] 安装 Python 依赖…"
/opt/xuantidashi/venv/bin/pip install -q fastapi uvicorn python-docx openpyxl python-dotenv pydantic

# ── 5. systemd 服务 ──
echo ""
echo "⚙️  [5/6] 配置 systemd 服务…"
cat > /etc/systemd/system/xuantidashi.service << 'SYSTEMD'
[Unit]
Description=选题论证大师 API
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory=/opt/xuantidashi
EnvironmentFile=/opt/xuantidashi/server/.env
ExecStart=/opt/xuantidashi/venv/bin/uvicorn server.main:app --host 127.0.0.1 --port 8765
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
SYSTEMD

systemctl daemon-reload

# ── 6. nginx 配置 ──
echo ""
echo "🌐 [6/6] 配置 nginx…"
cat > /etc/nginx/sites-available/xuantidashi << 'NGINX'
server {
    listen 80;
    server_name xuanti.leobritney.top;
    client_max_body_size 50m;

    location / {
        proxy_pass http://127.0.0.1:8765;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 180s;
    }
}
NGINX

ln -sf /etc/nginx/sites-available/xuantidashi /etc/nginx/sites-enabled/xuantidashi
rm -f /etc/nginx/sites-enabled/default
nginx -t && systemctl reload nginx

echo ""
echo "========================================="
echo "  ✅ 服务器环境初始化完成"
echo ""
echo "  接下来:"
echo "  1. 从本地 rsync 代码: ./deploy.sh"
echo "  2. 创建 /opt/xuantidashi/server/.env"
echo "  3. 上传知识库文件到对应目录"
echo "  4. DNS 添加 A 记录: xuanti → $(curl -s ifconfig.me)"
echo "  5. 启用 HTTPS: certbot --nginx -d xuanti.leobritney.top"
echo "  6. 启动服务: systemctl start xuantidashi"
echo "========================================="
