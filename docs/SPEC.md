# GrowTree 技术设计文档（SPEC）

> 本文档描述 MVP 的技术实现方案，对应 `docs/PRD.md` 的功能需求。
> 范围：学习记录与进度追踪（账号、多孩子、类目管理、记录录入、统一总览）。

---

## 1. 技术选型

| 层 | 技术 |
|---|---|
| 后端框架 | FastAPI |
| ORM | SQLAlchemy 2.x |
| 数据库 | SQLite（单文件 `growtree.db`） |
| 数据校验 | Pydantic v2 |
| 鉴权 | JWT（python-jose） |
| 密码哈希 | passlib[bcrypt] |
| ASGI 运行 | Uvicorn |
| 前端 | Vue3 + Vite + Vue Router + Pinia + Axios |
| 反向代理/HTTPS | Nginx（腾讯云，可选） |

---

## 2. 整体架构

```
┌─────────────────────────────────────────────────┐
│            一个 FastAPI 进程 (单 HTTP Server)       │
│   /            → 托管 Vue3 构建产物 (H5 静态文件)     │
│   /api/*       → RESTful JSON 接口                 │
│   /api/docs    → Swagger 自动文档                  │
│                                                   │
│   路由层(校验/鉴权) → 服务层(业务/事务) → 数据层(ORM)  │
└──────────────────────────┼────────────────────────┘
                           ↓
                   SQLite 单文件 growtree.db
```

**分层职责**
- **路由层** `app/api/`：请求解析、Pydantic 校验、JWT 鉴权、调用服务层、返回统一 JSON。不含业务逻辑。
- **服务层** `app/services/`：核心业务（记录 CRUD、完成度计算、总览聚合）。每个子域一个 service，互不依赖内部实现。
- **数据层** `app/models/` + `app/db.py`：SQLAlchemy ORM 表定义，统一管理 Session。
- **前端** `frontend/`：独立 Vue3 工程，`npm run build` 产出静态文件，FastAPI 挂载托管；开发时前端 dev server 代理 `/api` 到后端。

**目录结构**
```
GrowTree/
├── app/
│   ├── main.py              # FastAPI 入口，挂载路由 + 静态文件
│   ├── db.py                # 引擎/Session/Base
│   ├── config.py            # 配置(JWT密钥、DB路径)
│   ├── deps.py              # 依赖注入(当前用户/DB会话)
│   ├── models/              # ORM 模型
│   ├── schemas/             # Pydantic 模型
│   ├── services/            # 业务逻辑
│   └── api/                 # 路由
├── frontend/                # Vue3 工程
├── data/growtree.db         # SQLite 数据文件
├── docs/                    # PRD / SPEC
└── requirements.txt
```

---

## 3. 数据模型

核心思路：**类目树（subject/category/unit）跨孩子共享**；**记录与进度挂在具体孩子下**；可扩展数据带 `scope`+`owner_id` 预留公共化。

```
parent ──< child ──< record
                       │
subject(固定) ──< category ──< unit(自嵌套多级,可选)
                       ↑           ↑
                  record 关联 category +(可选)unit
child ──< child_unit_progress >── unit
```

### 3.1 `parent` 家长/用户
| 字段 | 类型 | 说明 |
|---|---|---|
| id | INT PK | |
| account | STR UNIQUE | 手机号或邮箱，登录账号 |
| password_hash | STR | bcrypt |
| nickname | STR | |
| created_at | DATETIME | |

### 3.2 `child` 孩子
| 字段 | 类型 | 说明 |
|---|---|---|
| id | INT PK | |
| parent_id | FK→parent | 归属家长 |
| name | STR | 昵称 |
| birthday | DATE NULL | 可选，用于年龄 |
| avatar | STR NULL | 可选 |
| created_at | DATETIME | |

### 3.3 `subject` 学科（平台固定预置）
| 字段 | 类型 | 说明 |
|---|---|---|
| id | INT PK | |
| name | STR | 语文/数学/英语/科学 |
| sort | INT | 排序 |

### 3.4 `category` 大类
| 字段 | 类型 | 说明 |
|---|---|---|
| id | INT PK | |
| subject_id | FK→subject | |
| name | STR | |
| scope | ENUM(public/private) | 预置=public |
| owner_id | FK→parent NULL | 用户扩展时记归属 |
| sort | INT | |
| created_at | DATETIME | |

### 3.5 `unit` 单元（大类下目录，可选，自嵌套多级）
| 字段 | 类型 | 说明 |
|---|---|---|
| id | INT PK | |
| category_id | FK→category | |
| parent_unit_id | FK→unit NULL | 支持 Level→Unit 多级 |
| name | STR | |
| sort | INT | |
| scope | ENUM(public/private) | |
| owner_id | FK→parent NULL | |

### 3.6 `record` 学习记录（核心表，挂在孩子下）
| 字段 | 类型 | 说明 |
|---|---|---|
| id | INT PK | |
| child_id | FK→child | 哪个孩子 |
| category_id | FK→category | 必填，学的哪个大类 |
| unit_id | FK→unit NULL | 可选，具体单元 |
| learn_date | DATE | 学习日期 |
| duration_min | INT | 时长(分钟) |
| mastery | ENUM(good/normal/review) | 好/一般/需复习 |
| note | TEXT NULL | 备注 |
| created_at | DATETIME | |

### 3.7 `child_unit_progress` 单元完成度
| 字段 | 类型 | 说明 |
|---|---|---|
| id | INT PK | |
| child_id | FK→child | |
| unit_id | FK→unit | |
| status | ENUM(not_started/learning/done) | |
| updated_at | DATETIME | |

> **完成度%** = 该孩子在某大类下 `status=done` 的单元数 / 该大类总单元数。
> 未建 unit 的大类不显示百分比，仅显示累计时长 + 最近学习时间。

**关键约定**
- 类目树三表不带 `child_id`，跨孩子共享；预置 `scope=public`，用户扩展 `scope=private`+`owner_id`。
- record / child_unit_progress 带 `child_id`，天然按孩子隔离。
- 可见类目查询：`scope=public OR owner_id=当前用户`。

---

## 4. API 接口设计

统一响应格式：`{ "code": 0, "data": {...}, "msg": "" }`，非 0 为错误。
除认证接口外，均需 `Authorization: Bearer <token>`。

### 4.1 认证
| 方法 | 路径 | 说明 |
|---|---|---|
| POST | `/api/auth/register` | 注册（account + password + nickname） |
| POST | `/api/auth/login` | 登录，返回 JWT |
| GET | `/api/auth/me` | 当前用户信息 |

### 4.2 孩子管理
| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/api/children` | 当前家长的孩子列表 |
| POST | `/api/children` | 新增孩子 |
| PUT | `/api/children/{id}` | 编辑孩子 |
| DELETE | `/api/children/{id}` | 删除孩子 |

### 4.3 类目
| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/api/subjects` | 学科列表（固定4个） |
| GET | `/api/categories?subject_id=` | 大类列表（public + 自己的 private） |
| POST | `/api/categories` | 新增自定义大类（scope=private） |
| GET | `/api/units?category_id=` | 单元树（多级） |
| POST | `/api/units` | 新增单元（可指定 parent_unit_id） |
| PUT/DELETE | `/api/units/{id}` | 编辑/删除单元 |

### 4.4 孩子在学大类（勾选纳入管理）
| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/api/children/{id}/categories` | 该孩子在学的大类 |
| POST | `/api/children/{id}/categories` | 勾选纳入 |
| DELETE | `/api/children/{id}/categories/{cid}` | 移出 |

### 4.5 学习记录
| 方法 | 路径 | 说明 |
|---|---|---|
| POST | `/api/records` | 新增记录（child_id/category_id/unit_id?/learn_date/duration_min/mastery/note） |
| GET | `/api/records?child_id=&subject_id=&page=` | 时间线流水（倒序、可筛选、分页） |
| PUT | `/api/records/{id}` | 修改记录 |
| DELETE | `/api/records/{id}` | 删除记录 |

### 4.6 进度与总览
| 方法 | 路径 | 说明 |
|---|---|---|
| PUT | `/api/children/{id}/progress` | 更新某单元完成状态 |
| GET | `/api/children/{id}/overview` | **首页总览聚合**：按学科分组，每个在学大类返回 {最近学习时间, 累计时长, 完成度%} |

---

## 5. 前端页面设计（H5）

| 页面 | 路由 | 说明 |
|---|---|---|
| 登录/注册 | `/login` `/register` | account + 密码 |
| 首页·统一总览 | `/` | 顶部当前孩子切换；按学科分组卡片，每卡显示最近学习/累计时长/完成度%；点卡片弹出**快速打卡简表** |
| 快速打卡 | 弹层 | 选单元(可选)/时长/掌握程度/备注 → 保存 |
| 时间线流水 | `/timeline` | 记录倒序，按孩子/学科筛选，支持补录与编辑 |
| 类目管理 | `/categories` | 浏览类目树，新增大类/单元，勾选在学大类 |
| 孩子管理 | `/children` | 增删改孩子，切换当前孩子 |
| 我的 | `/me` | 用户信息 |

- 状态管理：Pinia 存当前用户、当前孩子、token。
- 移动端优先：底部 Tab（首页/时间线/类目/我的），大按钮、卡片式布局。

---

## 6. 关键业务逻辑

- **完成度计算**（overview 聚合）：对每个在学大类，统计其 unit 总数与该孩子 `done` 数，算百分比；无 unit 则百分比为 null。累计时长 = 该孩子该大类所有 record 的 `duration_min` 求和；最近学习时间 = 最大 `learn_date`。
- **鉴权**：JWT 载荷含 `parent_id`；所有操作校验资源归属（child/record 必须属于当前家长，category/unit 若 private 必须 owner 匹配）。
- **预置数据初始化**：应用首次启动时 seed 4 个学科 + PRD 预置大类清单（`scope=public`）。

---

## 7. 部署（腾讯云）

- 一台轻量应用服务器。
- Nginx（可选）：HTTPS + 反向代理到 Uvicorn。
- Uvicorn 跑 FastAPI（`uvicorn app.main:app`，可配 systemd 守护）。
- 前端 `npm run build` 产物由 FastAPI 静态挂载，无需独立前端服务。
- SQLite 文件置于本地磁盘 `data/growtree.db`；备份 = 定时拷贝该文件。
- 单进程、单数据文件，运维极简。

---

## 8. 测试策略

- **后端单测**（pytest）：服务层业务逻辑（完成度计算、总览聚合、鉴权归属校验）用内存 SQLite 测试。
- **API 集成测试**：FastAPI TestClient 覆盖认证、记录 CRUD、总览接口。
- **前端**：MVP 阶段以手动 H5 走查为主（登录→建孩子→选大类→打卡→看总览→时间线闭环）。
