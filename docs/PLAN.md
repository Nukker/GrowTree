# GrowTree 实现计划（PLAN）

> 基于 `docs/SPEC.md` 拆分的分阶段开发任务清单。
> 每个阶段可独立验证，做完再进入下一阶段。

---

## 阶段 0：项目脚手架

**目标**：搭好前后端工程骨架，能启动空服务。

- [ ] 后端目录结构（`app/main.py`、`db.py`、`config.py`、`deps.py`、`models/`、`schemas/`、`services/`、`api/`）
- [ ] `requirements.txt`：fastapi、uvicorn、sqlalchemy、pydantic、python-jose、passlib[bcrypt]、pytest、httpx
- [ ] `app/main.py` 启动、健康检查 `GET /api/health`
- [ ] `app/db.py`：SQLite 引擎、Session、Base；`data/growtree.db`
- [ ] 前端 Vite + Vue3 工程初始化（Vue Router、Pinia、Axios）
- [ ] 开发代理：前端 dev server 代理 `/api` → 后端

**验收**：`uvicorn app.main:app` 启动，`/api/health` 返回 200；`npm run dev` 起前端空壳。

---

## 阶段 1：数据层

**目标**：7 张表 ORM + 预置数据。

- [ ] ORM 模型：parent、child、subject、category、unit、record、child_unit_progress（含外键、ENUM、约束）
- [ ] 建表逻辑（首次启动 `Base.metadata.create_all`）
- [ ] 预置数据 seed：4 学科 + PRD 预置大类清单（`scope=public`），幂等
- [ ] 单测：建表成功、seed 幂等、外键关系正确

**验收**：启动后 DB 中有 4 学科 + 预置大类；pytest 通过。

---

## 阶段 2：认证 + 孩子管理

**目标**：注册登录闭环 + 多孩子 CRUD。

- [ ] Pydantic schemas（注册/登录/用户/孩子）
- [ ] 密码哈希（passlib）、JWT 签发校验（python-jose）
- [ ] `deps.py`：`get_db`、`get_current_parent`（解析 JWT）
- [ ] 服务层：auth_service、child_service
- [ ] API：`/api/auth/*`、`/api/children/*`
- [ ] 统一响应格式 `{code,data,msg}` + 全局异常处理
- [ ] 单测 + TestClient 集成测试（注册→登录→建孩子→列表；越权访问被拒）

**验收**：完整认证与孩子管理接口可用，归属校验生效，测试通过。

---

## 阶段 3：类目 + 在学大类

**目标**：类目树浏览/扩展 + 孩子勾选在学大类。

- [ ] 服务层：category_service、unit_service（可见性 `public OR owner=self`；private 归属校验）
- [ ] API：`/api/subjects`、`/api/categories`、`/api/units`（多级树）
- [ ] 孩子在学大类：`/api/children/{id}/categories`（需一张关联表 child_category，补入数据层）
- [ ] 单测：私有类目隔离、单元多级树构建、在学大类增删

**验收**：能浏览预置类目、新增私有大类/单元、给孩子勾选在学大类，测试通过。

> 注：`child_category`（孩子—在学大类关联）在 SPEC 数据模型中隐含于 F2/4.4，本阶段补齐该表。

---

## 阶段 4：记录 + 进度 + 总览

**目标**：核心闭环——记录、完成度、首页聚合。

- [ ] 服务层：record_service（CRUD、筛选、分页）
- [ ] 服务层：progress_service（更新单元状态）
- [ ] 服务层：overview_service（按学科分组聚合：最近学习时间/累计时长/完成度%）
- [ ] API：`/api/records/*`、`/api/children/{id}/progress`、`/api/children/{id}/overview`
- [ ] 单测：完成度计算（有/无 unit 两种）、累计时长求和、最近时间、总览分组正确

**验收**：能记录学习、更新进度、首页总览数据正确，测试通过。这是后端 MVP 完成点。

---

## 阶段 5：前端 H5

**目标**：跑通端到端用户闭环。

- [ ] 布局：底部 Tab（首页/时间线/类目/我的）、移动端样式
- [ ] 登录/注册页；Pinia 存 token + 当前用户 + 当前孩子；Axios 拦截器带 token
- [ ] 首页总览：学科分组卡片（最近学习/累计时长/完成度%）
- [ ] 快速打卡弹层：选单元/时长/掌握程度/备注 → 保存
- [ ] 时间线流水：倒序、筛选、补录/编辑
- [ ] 类目管理：浏览树、新增大类/单元、勾选在学大类
- [ ] 孩子管理：增删改、切换当前孩子

**验收**：手动走查闭环——注册→建孩子→选大类→打卡→看总览→时间线，全部可用。

---

## 阶段 6：部署 + 联调

**目标**：上腾讯云可访问。

- [ ] 前端 `npm run build`，产物由 FastAPI 静态挂载
- [ ] Uvicorn systemd 守护配置
- [ ] Nginx 反代 + HTTPS（可选）
- [ ] SQLite 备份脚本（定时拷贝 `.db`）
- [ ] 线上冒烟测试（H5 手机访问闭环）

**验收**：手机浏览器访问线上地址，完成完整记录闭环。

---

## 里程碑

- **M1（阶段 0–1）**：工程骨架 + 数据层就绪。
- **M2（阶段 2–4）**：后端 API 全部完成，测试通过 —— 后端 MVP。
- **M3（阶段 5）**：H5 前端闭环 —— 可用产品。
- **M4（阶段 6）**：线上部署 —— 交付。
