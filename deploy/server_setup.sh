#!/usr/bin/env bash
# GrowTree 服务器部署脚本(CentOS,IP + HTTP 直连)
#
# 作用:在一台干净的 CentOS 服务器上,把 GrowTree 从零跑起来并用 systemd 托管。
# 幂等:可重复执行;已存在的步骤会跳过或覆盖为最新。
#
# 前置:
#   1. 已 git clone 代码到 /opt/growtree(见 README-DEPLOY.md)
#   2. 已把本机构建好的 frontend/dist 上传到 /opt/growtree/frontend/dist
#
# 用法(服务器上,root):
#   bash /opt/growtree/deploy/server_setup.sh
set -euo pipefail

APP_DIR="/opt/growtree"
CONDA_DIR="/opt/miniconda3"
ENV_NAME="growtree"
PY_VERSION="3.11"
SERVICE="/etc/systemd/system/growtree.service"
ENV_FILE="/etc/growtree.env"
PORT="8000"          # uvicorn 监听端口
BIND_HOST="0.0.0.0"  # IP 直连:直接对外监听。若加 Nginx 反代应改回 127.0.0.1

echo "==> 1/7 检查代码与前端产物"
[ -d "$APP_DIR" ] || { echo "错误:$APP_DIR 不存在,请先 git clone(见 README-DEPLOY.md)"; exit 1; }
[ -f "$APP_DIR/frontend/dist/index.html" ] || {
  echo "错误:$APP_DIR/frontend/dist/index.html 不存在。"
  echo "      请在本机构建后用 scp 上传 dist(见 README-DEPLOY.md 第 3 步)。"
  exit 1
}

echo "==> 2/7 安装 Miniconda(提供独立 Python $PY_VERSION,不污染系统)"
# 固定用 py311_24.1.2-0:这是兼容 CentOS 7 GLIBC 2.17 的版本。
# 最新版 Miniconda 要求 GLIBC >=2.28,在 CentOS 7 上会报
# "Installer requires GLIBC >=2.28, but system has 2.17" 而无法安装。
CONDA_INSTALLER="Miniconda3-py311_24.1.2-0-Linux-x86_64.sh"
if [ ! -d "$CONDA_DIR" ]; then
  TMP_SH="/tmp/miniconda.sh"
  # 用清华镜像,国内服务器更快;失败时回退官方源
  curl -fsSL -o "$TMP_SH" \
    "https://mirrors.tuna.tsinghua.edu.cn/anaconda/miniconda/$CONDA_INSTALLER" \
    || curl -fsSL -o "$TMP_SH" \
    "https://repo.anaconda.com/miniconda/$CONDA_INSTALLER"
  bash "$TMP_SH" -b -p "$CONDA_DIR"
  rm -f "$TMP_SH"
else
  echo "    已存在 $CONDA_DIR,跳过"
fi

echo "==> 3/7 创建/更新 Python 环境"
if [ ! -d "$CONDA_DIR/envs/$ENV_NAME" ]; then
  "$CONDA_DIR/bin/conda" create -y -n "$ENV_NAME" "python=$PY_VERSION"
fi
PY="$CONDA_DIR/envs/$ENV_NAME/bin/python"

# CentOS 7 的 GLIBC(2.17)与老编译器装不了新版 greenlet/uvloop 等的源码,
# 而这些包的新 wheel 只发 manylinux_2_28。改从 conda-forge 装预编译二进制,
# 绕开编译。requirements.txt 未钉版本,故后续 pip 会认定已满足、不再重装。
"$CONDA_DIR/bin/conda" install -y -n "$ENV_NAME" -c conda-forge \
  greenlet uvloop httptools watchfiles cryptography bcrypt cffi pydantic
"$PY" -m pip install --upgrade pip
"$PY" -m pip install -r "$APP_DIR/requirements.txt"

echo "==> 4/7 生成生产环境变量文件 $ENV_FILE"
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

echo "==> 5/7 写入 systemd 服务"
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

echo "==> 6/7 放行防火墙端口 $PORT(若 firewalld 在运行)"
if systemctl is-active --quiet firewalld; then
  firewall-cmd --permanent --add-port=${PORT}/tcp
  firewall-cmd --reload
  echo "    firewalld 已放行 $PORT/tcp"
else
  echo "    firewalld 未运行,跳过(仍需在腾讯云控制台安全组放行 $PORT)"
fi

echo "==> 7/7 启动服务"
systemctl daemon-reload
systemctl enable growtree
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
