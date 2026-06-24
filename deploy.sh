#!/bin/bash
# ============================================================
#  选题论证大师 · 一键部署脚本
#  用法: ./deploy.sh
#  首次部署前需要在 VPS 上执行 setup-server.sh
# ============================================================
set -e

VPS="${VPS_HOST:-root@104.238.140.22}"
REMOTE_DIR="/opt/xuantidashi"

echo "========================================="
echo "  选题论证大师 · 部署"
echo "  目标: $VPS:$REMOTE_DIR"
echo "========================================="

# ── 1. 同步代码 ──
echo ""
echo "📦 [1/3] 同步代码…"
rsync -avz --delete \
  --exclude '.env' \
  --exclude '.git' \
  --exclude '__pycache__' \
  --exclude '*.pyc' \
  --exclude '.DS_Store' \
  --exclude 'server/data' \
  --exclude 'venv/' \
  --exclude '选题论证大师_开发过程记录.docx' \
  --exclude '职教产品选题论证大师_开发过程记录.docx' \
  --exclude '会话记录' \
  --exclude '选题单' \
  ./ "$VPS:$REMOTE_DIR/"

# ── 2. 安装依赖 ──
echo ""
echo "📦 [2/3] 检查 Python 依赖…"
ssh "$VPS" "cd $REMOTE_DIR && /opt/xuantidashi/venv/bin/pip install -q -r server/requirements.txt"

# ── 3. 重启服务 ──
echo ""
echo "🔄 [3/3] 重启服务…"
ssh "$VPS" "systemctl daemon-reload && systemctl restart xuantidashi && sleep 2 && systemctl status xuantidashi --no-pager -l" || true

# ── 验证 ──
echo ""
echo "========================================="
echo "  ✅ 部署完成"
echo "  https://xuanti.leobritney.top"
echo "  演示版: https://xuanti.leobritney.top/demo/"
echo "========================================="
