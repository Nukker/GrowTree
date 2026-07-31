# GrowTree 🌱

统一记录孩子启蒙学习、追踪进度的 H5 应用。功能见 `docs/PRD.md`，技术设计见 `docs/SPEC.md`，实现计划见 `docs/PLAN.md`。

## 技术栈

- 后端：FastAPI + SQLAlchemy + SQLite + JWT
- 前端：Vue3 + Vite + Vue Router + Pinia + Axios
- 单进程托管：FastAPI 同时提供 `/api/*` 接口与前端静态页面

## 本地开发

### 后端

```bash
py -m venv .venv
./.venv/Scripts/python.exe -m pip install -r requirements.txt
./.venv/Scripts/python.exe -m uvicorn app.main:app --reload
# → http://127.0.0.1:8000/api/health
# → http://127.0.0.1:8000/api/docs  (Swagger)
```

### 前端（开发模式，热更新，代理 /api 到后端）

```bash
cd frontend
npm install
npm run dev
# → http://127.0.0.1:5173
```

### 前端构建（生产：由 FastAPI 托管）

```bash
cd frontend
npm run build      # 产出 frontend/dist
# 重启后端后访问 http://127.0.0.1:8000/ 即为完整应用
```

## 测试

```bash
./.venv/Scripts/python.exe -m pytest
```

## 目录结构

```
app/            后端（api / services / models / schemas）
frontend/       前端 Vue3 工程
data/           SQLite 数据文件（growtree.db）
docs/           PRD / SPEC / PLAN
```
