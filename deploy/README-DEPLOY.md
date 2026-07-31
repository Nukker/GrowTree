# GrowTree 部署手册(腾讯云轻量 · CentOS · IP+HTTP)

目标服务器:`43.139.43.172`(CentOS)
访问方式:`http://43.139.43.172:8000`(IP 直连,无域名/HTTPS)

应用形态:单进程 FastAPI,同时提供 `/api/*` 接口与前端静态页;数据库为本地 SQLite 文件;含进程内定时提醒任务。用 systemd 托管,开机自启 + 崩溃自动重启。

---

## 为什么用 Miniconda 装 Python

代码用了 Python 3.10+ 语法(如 `str | None`)。CentOS 7 自带 Python 3.6、CentOS 8/Stream 也未必是 3.10+。为避免和系统 Python 冲突,部署脚本用 Miniconda 建一个独立的 3.11 环境,干净、可控、可整体删除。

> **CentOS 7 GLIBC 注意**:CentOS 7 的 GLIBC 是 2.17,而**最新版 Miniconda 要求 GLIBC ≥ 2.28**,直接装会报
> `Installer requires GLIBC >=2.28, but system has 2.17`。脚本因此固定使用
> `Miniconda3-py311_24.1.2-0`(兼容 GLIBC 2.17 的版本)。
> (CentOS 7 已于 2024-06 EOL,长期使用建议换 CentOS Stream / Rocky / Ubuntu。)

## 常见报错

### `Installer requires GLIBC >=2.28, but system has 2.17`
装 Miniconda 时报此错——已在脚本中通过固定版本 `py311_24.1.2-0` 解决。若你手动装过残缺的
`/opt/miniconda3`,先 `rm -rf /opt/miniconda3` 再重跑脚本(数据库在 `/opt/growtree/data/`,不受影响)。

### `Failed building wheel for greenlet` / `g++ failed with exit code 1`
CentOS 7 的老编译器(g++ 4.8)编译不了新版 `greenlet`/`uvloop` 等的源码,而它们的新 wheel 只发
`manylinux_2_28`。脚本第 3 步已改为**先从 conda-forge 装这些包的预编译二进制**,再 `pip install`,绕开编译。
若你在旧版脚本上撞到此错,可手动补救后继续:

```bash
/opt/miniconda3/bin/conda install -y -n growtree -c conda-forge \
  greenlet uvloop httptools watchfiles cryptography bcrypt cffi pydantic
/opt/miniconda3/envs/growtree/bin/pip install -r /opt/growtree/requirements.txt
bash /opt/growtree/deploy/server_setup.sh   # 幂等,补完剩余步骤
```

---

## 部署步骤

以下命令在**你的服务器**上以 root 执行(除标注"本机"的步骤)。

### 1. 安装 git 并拉取代码

```bash
yum install -y git       # 或 dnf install -y git
mkdir -p /opt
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

脚本会依次:装 Miniconda → 建 3.11 环境并装依赖 → 生成 `/etc/growtree.env`(内含强随机 JWT secret,权限 600)→ 写 systemd 服务 → 放行防火墙 → 启动。

### 5. 腾讯云控制台放行端口

轻量服务器的**防火墙/安全组**默认不放行 8000。到腾讯云控制台 →
轻量应用服务器 → 防火墙 → 添加规则:**TCP 8000** 放通。
(脚本只处理了服务器内的 firewalld,云平台这层必须手动开。)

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
/opt/miniconda3/envs/growtree/bin/python -m pip install -r requirements.txt  # 依赖变了才需要
systemctl restart growtree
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
rm -rf /opt/growtree            # 含数据库,慎重
rm -rf /opt/miniconda3          # 如不再需要该 Python 环境
```
