# GrowTree 部署手册(腾讯云轻量 · IP+HTTP)

目标服务器:`43.139.43.172`
访问方式:`http://43.139.43.172:8000`(IP 直连,无域名/HTTPS)

应用形态:单进程 FastAPI,同时提供 `/api/*` 接口与前端静态页;数据库为本地 SQLite 文件;含进程内定时提醒任务。用 systemd 托管,开机自启 + 崩溃自动重启。

Python 环境:直接用系统 Python 3.10+ 建 venv(`/opt/growtree/.venv`),不引入 conda。代码用了 3.10+ 语法(如 `str | None`),**系统 Python 必须 ≥ 3.10**。

---

## 部署步骤

以下命令在**你的服务器**上以 root 执行(除标注"本机"的步骤)。

### 1. 安装 git、Python 并拉取代码

```bash
# Ubuntu/Debian
apt update && apt install -y git python3 python3-venv
# 或 Rocky/Alma/CentOS Stream
# dnf install -y git python3.11

python3 --version        # 确认 >= 3.10
git clone https://github.com/Nukker/GrowTree.git /opt/growtree
```

> 之后更新代码:`cd /opt/growtree && git pull`

### 2. 【本机】构建前端(dist 不在 git 里,需单独产出)

在你**本机**的项目目录执行(已装 Node):

```bash
cd frontend
npm install        # 首次或依赖变动时
npm run build      # 产出 frontend/dist
```

### 3. 【本机】上传 dist 到服务器

在你**本机**执行(Windows 用 Git Bash / PowerShell 均可,scp 随 OpenSSH 自带):

```bash
# 先确保服务器上目录存在
ssh root@43.139.43.172 "mkdir -p /opt/growtree/frontend"

# 上传整个 dist 目录
scp -r frontend/dist root@43.139.43.172:/opt/growtree/frontend/
```

> 上传后服务器上应有 `/opt/growtree/frontend/dist/index.html`。
> 如果不上传 dist,后端仍能跑 `/api/*`,但打开首页会 404。

### 4. 运行部署脚本

```bash
bash /opt/growtree/deploy/server_setup.sh
```

脚本会依次:检查 dist → 选定 Python 3.10+ → 建 venv 并 `pip install` 依赖(用清华镜像加速)→ 生成 `/etc/growtree.env`(内含强随机 JWT secret,权限 600)→ 写 systemd 服务并放行本机防火墙 → 启动。幂等,可重复执行。

### 5. 腾讯云控制台放行端口

轻量服务器的**防火墙/安全组**默认不放行 8000。到腾讯云控制台 →
轻量应用服务器 → 防火墙 → 添加规则:**TCP 8000** 放通。
(脚本只处理了服务器内的 firewalld/ufw,云平台这层必须手动开。)

### 6. 验证

```bash
# 服务器本地
curl http://127.0.0.1:8000/api/health
# 期望:{"code":0,"data":{"status":"up","app":"GrowTree"},"msg":""}
```

浏览器打开:`http://43.139.43.172:8000`

---

## 日常运维

```bash
systemctl status growtree        # 查看状态
systemctl restart growtree       # 重启(改了后端代码后必须重启)
journalctl -u growtree -f        # 实时日志
```

### 更新上线流程
```bash
# 1)本机:改代码 → git push;若动了前端 → npm run build 并 scp 上传 dist(步骤 2、3)
# 2)服务器:
cd /opt/growtree && git pull
/opt/growtree/.venv/bin/python -m pip install -r requirements.txt  # 依赖变了才需要
systemctl restart growtree
```

---

## 常见报错

### 浏览器"拒绝了连接请求"(connection refused)
说明 8000 端口没有进程在监听。按顺序排查:
```bash
systemctl status growtree --no-pager     # 是否 active (running)
journalctl -u growtree -n 40 --no-pager  # 起不来时看这里的报错
ss -tlnp | grep 8000                      # 确认监听在 0.0.0.0:8000
```
- 服务未 running:多半是依赖没装全或 dist 没上传导致启动即退,看日志定位。
- 本地 `curl 127.0.0.1:8000/api/health` 通、但外部访问不了:去腾讯云控制台安全组放行 TCP 8000(云安全组拦截通常表现为**超时**;refused 更可能是服务本身或本机防火墙)。

### `python3: command not found` 或版本低于 3.10
按第 1 步安装 Python 3.10+。脚本会自动在 `python3.12/3.11/3.10/python3` 中挑一个 ≥3.10 的。

### `pip install` 卡住或超时
脚本默认走清华 PyPI 镜像;若镜像异常会自动回退官方源。也可手动重试:
```bash
/opt/growtree/.venv/bin/python -m pip install -r /opt/growtree/requirements.txt
```

---

## 安全须知

- **`GROWTREE_JWT_SECRET` 一旦生成不要改**:它同时派生渠道凭证(SMTP 密码/webhook)的 Fernet 加密密钥,改了会导致已存配置无法解密,需重新填写。
- 本次是 **IP + HTTP**,登录 token 走明文传输,仅适合演示/内测。正式对外请加域名 + Nginx + Let's Encrypt HTTPS。
- 数据库是 SQLite 文件 `/opt/growtree/data/growtree.db`,备份直接复制该文件即可(建议停服或低峰期复制)。
- `/etc/growtree.env` 权限为 600,不要提交进 git。

---

## 卸载

```bash
systemctl disable --now growtree
rm -f /etc/systemd/system/growtree.service /etc/growtree.env
systemctl daemon-reload
rm -rf /opt/growtree            # 含数据库和 .venv,慎重
```
