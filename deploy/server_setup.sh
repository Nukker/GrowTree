#!/usr/bin/env bash
# GrowTree 服务器部署脚本(venv + systemd,IP + HTTP 直连)
#
# 作用:在一台已装好 Python 3.10+ 的服务器上,把 GrowTree 从零跑起来并用 systemd 托管。
# 幂等:可重复执行;已存在的步骤会跳过或覆盖为最新。
#
# 前置:
#   1. 系统已有 Python 3.10+(python3 --version 确认)
#   2. 已 git clone 代码到 /opt/growtree(见 README-DEPLOY.md)
#   3. 已把本机构建好的 frontend/dist 上传到 /opt/growtree/frontend/dist
#
# 用法(服务器上,root):
#   bash /opt/growtree/deploy/server_setup.sh
set -euo pipefail

APP_DIR="/opt/growtree"
VENV_DIR="$APP_DIR/.venv"
SERVICE="/etc/systemd/system/growtree.service"
ENV_FILE="/etc/growtree.env"
PORT="8000"          # uvicorn 监听端口
BIND_HOST="0.0.0.0"  # IP 直连:直接对外监听。若加 Nginx 反代应改回 127.0.0.1

echo "==> 1/6 检查代码与前端产物"
[ -d "$APP_DIR" ] || { echo "错误:$APP_DIR 不存在,请先 git clone(见 README-DEPLOY.md)"; exit 1; }
[ -f "$APP_DIR/frontend/dist/index.html" ] || {
  echo "错误:$APP_DIR/frontend/dist/index.html 不存在。"
  echo "      请在本机构建后用 scp 上传 dist(见 README-DEPLOY.md 第 3 步)。"
  exit 1
}

echo "==> 2/6 选择 Python 解释器(需 3.10+)"
# 优先找带版本号的解释器,退回 python3。要求 >=3.10(代码用了 str | None 语法)。
SYS_PY=""
for cand in python3.12 python3.11 python3.10 python3; do
  if command -v "$cand" >/dev/null 2>&1; then
    if "$cand" -c 'import sys; sys.exit(0 if sys.version_info >= (3,10) else 1)' 2>/dev/null; then
      SYS_PY="$(command -v "$cand")"
      break
    fi
  fi
done
if [ -z "$SYS_PY" ]; then
  echo "错误:未找到 Python 3.10+。请先安装,例如:"
  echo "      Ubuntu/Debian: apt install -y python3 python3-venv"
  echo "      Rocky/Alma/CentOS Stream: dnf install -y python3.11"
  exit 1
fi
echo "    使用 $SYS_PY ($("$SYS_PY" --version 2>&1))"

echo "==> 3/6 创建 venv 并安装依赖"
if [ ! -d "$VENV_DIR" ]; then
  "$SYS_PY" -m venv "$VENV_DIR"
fi
PY="$VENV_DIR/bin/python"
"$PY" -m pip install --upgrade pip
# 用清华 PyPI 镜像加速(国内服务器);均为有通用 wheel 的纯 Python / 常见二进制包,不需编译。
"$PY" -m pip install -r "$APP_DIR/requirements.txt" \
  -i https://pypi.tuna.tsinghua.edu.cn/simple \
  || "$PY" -m pip install -r "$APP_DIR/requirements.txt"
# 快速校验关键依赖可导入
"$PY" -c "import fastapi, uvicorn, sqlalchemy, greenlet, jose, cryptography; print('    依赖 OK')"

echo "==> 4/6 生成生产环境变量文件 $ENV_FILE"
# GROWTREE_JWT_SECRET 一旦生成不要再改:它同时用于派生渠道凭证的加密密钥,
# 改动会导致已保存的 SMTP/webhook 配置无法解密。
if [ ! -f "$ENV_FILE" ]; then
  SECRET="$("$PY" -c 'import secrets; print(secrets.token_urlsafe(48))')"
  cat > "$ENV_FILE" <<EOF
GROWTREE_JWT_SECRET=$SECRET
GROWTREE_ENABLE_SCHEDULER=1
EOF
  chmod 600 "$ENV_FILE"
  echo "    已生成强随机 JWT secret(权限 600,不进 git)"
else
  echo "    $ENV_FILE 已存在,保留原有 secret(切勿覆盖)"
fi

echo "==> 5/6 写入 systemd 服务并放行防火墙"
cat > "$SERVICE" <<EOF
[Unit]
Description=GrowTree FastAPI service
After=network.target

[Service]
Type=simple
WorkingDirectory=$APP_DIR
EnvironmentFile=$ENV_FILE
ExecStart=$PY -m uvicorn app.main:app --host $BIND_HOST --port $PORT
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
EOF

# 自动识别防火墙类型(firewalld / ufw),都不在则跳过
if command -v firewall-cmd >/dev/null 2>&1 && systemctl is-active --quiet firewalld; then
  firewall-cmd --permanent --add-port=${PORT}/tcp >/dev/null
  firewall-cmd --reload >/dev/null
  echo "    firewalld 已放行 $PORT/tcp"
elif command -v ufw >/dev/null 2>&1 && ufw status 2>/dev/null | grep -q "Status: active"; then
  ufw allow ${PORT}/tcp >/dev/null
  echo "    ufw 已放行 $PORT/tcp"
else
  echo "    未检测到活动的本机防火墙,跳过"
fi
echo "    注意:腾讯云控制台安全组仍需手动放行 $PORT/tcp"

echo "==> 6/6 启动服务"
systemctl daemon-reload
systemctl enable growtree >/dev/null 2>&1 || systemctl enable growtree
systemctl restart growtree
sleep 2
systemctl --no-pager status growtree | head -12 || true

echo
echo "======================================================================"
echo "部署完成。健康检查:"
echo "  curl http://127.0.0.1:$PORT/api/health"
echo "浏览器访问(记得在腾讯云控制台安全组放行 $PORT/tcp):"
echo "  http://43.139.43.172:$PORT"
echo "查看日志:  journalctl -u growtree -f"
echo "======================================================================"
