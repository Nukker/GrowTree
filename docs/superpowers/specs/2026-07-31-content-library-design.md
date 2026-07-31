# GrowTree 学习内容库 — 设计文档

> 状态：已确认，待实现
> 关联：`docs/PRD.md` §3、`docs/SPEC.md` §3(数据模型)
> 日期：2026-07-31

## 1. 背景与定位

GrowTree 目前是**家长侧的记录/追踪工具**：孩子在外部产品学习，家长把进度记进来。本模块新增一个**精选学习内容库**，让 App 自身提供可浏览的启蒙内容，覆盖 6 个主题：

| 主题 | 归属学科 | 大类(category) | 现状 |
|---|---|---|---|
| 生字 | 语文 | 生字 | 已存在(open-ended,无 unit) |
| 古诗 | 语文 | 古诗 | 已存在(open-ended,无 unit) |
| 自然拼读 | 英语 | 自然拼读 | 已存在(open-ended,无 unit) |
| 单词 | 英语 | 英语单词 | **新增公共大类** |
| 数字游戏 | 数学 | 数字游戏 | **新增公共大类** |
| 百科知识 | 科学 | 百科知识 | **新增公共大类** |

**关键设计决策(已确认)**：
- **定位 = 内容库**：精选、可浏览的静态内容，不是互动答题 App，也不是纯脚手架。
- **内容来源 = AI 一次性 seed**：结构化 JSON，启动时幂等写入为公共内容，精选而非全集(每类几十条)。
- **与记录深度打通(C)**：在内容详情页点「学过了」→ 生成一条正式 `record`。
- **时长 = 弹框填，预填 10 分钟(A)**：不猜测，家长可改。
- **重复 = 每次生成新记录(X)**：复习也是学习，与 `record` 流水语义一致。

**不做(YAGNI)**：互动答题/判分、音频朗读文件、图片资源、孩子端登录、内容搜索、用户上传内容。这些留待后续迭代。

## 2. 架构复用

内容库**不引入新的树结构**，完全复用现有 `category → unit → record` 链条：

```
subject(学科) → category(大类,如"古诗") → unit(条目,如"静夜思") → record(学习记录)
                                              │
                                              └── content_detail(1:1 富文本详情) ← 新增
```

- 每条内容 = 一个 **public unit**(unit.name = 条目名，如"静夜思"/"日"/"apple")。
- 富文本详情(诗的正文/作者/注释，字的拼音/笔顺/组词) = 新增 **`content_detail` 表**，与 unit 一对一。
- "学过了" = 复用现有 `POST /api/records`，关联 `category_id` + `unit_id`。
- 进度/完成度 = 复用现有 `ChildUnitProgress` 与 overview 的 completion 计算，**零改造**。

这样内容库的条目天然出现在现有的类目浏览、记录关联、统计报告里。

## 3. 数据模型

### 3.1 新增表 `content_detail`(内容详情，与 unit 1:1)

| 字段 | 类型 | 说明 |
|---|---|---|
| id | int PK | |
| unit_id | int FK→unit.id, unique, index | 一对一关联到 unit |
| content_type | Enum(ContentType) | poem/character/phonics/word/number_game/encyclopedia |
| body | JSON(Text) | 结构化正文，随 content_type 而异(见 §3.2) |
| created_at | datetime | |

- `unit_id` 唯一约束保证 1:1。
- `body` 存 JSON 字符串(SQLite 无原生 JSON，用 Text + `json.dumps`)。不同 content_type 的 body 形状不同，Pydantic 出参按 type 组织。

### 3.2 各类型 `body` 结构(AI seed 时生成)

```jsonc
// poem 古诗
{ "title": "静夜思", "dynasty": "唐", "author": "李白",
  "content": "床前明月光，疑是地上霜。举头望明月，低头思故乡。",
  "note": "描写游子思乡之情。", "pinyin": "..." }

// character 生字
{ "char": "日", "pinyin": "rì", "strokes": 4, "radical": "日",
  "words": ["日子", "生日", "日出"], "sentence": "今天是晴天，太阳日日照。" }

// phonics 自然拼读
{ "letter": "a", "sound": "/æ/", "examples": ["apple", "ant", "cat"],
  "tip": "短元音 a 的发音。" }

// word 单词
{ "word": "apple", "meaning": "苹果", "phonetic": "/ˈæp.əl/",
  "example": "I eat an apple.", "category": "水果" }

// number_game 数字游戏
{ "title": "数一数", "goal": "认识 1-5", "steps": ["...", "..."],
  "material": "5 颗糖果" }

// encyclopedia 百科知识
{ "title": "为什么天是蓝色的？", "answer": "...", "tags": ["自然", "光"] }
```

### 3.3 新增枚举 `ContentType`
`poem` / `character` / `phonics` / `word` / `number_game` / `encyclopedia`

### 3.4 现有表复用(不改结构)
- `category`：新增 3 个 public 大类(英语单词/数字游戏/百科知识)通过 seed 插入。
- `unit`：内容条目作为 public unit(owner_id=None, scope=public)。
- `record` / `child_unit_progress`：完全复用。

## 4. Seed 方案

延续现有 `seed_data.py` + `bootstrap.py` 幂等模式。

- 新增 `app/seed_content.py`：定义 `CONTENT_SEED`，结构为 `{大类名: {"content_type": ..., "items": [ {unit_name, body}, ... ]}}`。
- `bootstrap.py` 新增 `seed_content(db)`：
  1. 确保目标公共大类存在(英语单词/数字游戏/百科知识若无则建，生字/古诗/自然拼读已存在)。
  2. 对每个条目：按 (category, name, scope=public) 幂等查找 unit，不存在则建。
  3. 按 unit_id 幂等查找 content_detail，不存在则建。
- 幂等：以 unit 名唯一，重复启动跳过。用户/孩子产生的 record、private unit 不受影响。

**首期内容量(精选)**：古诗 ~20、生字 ~30(常用)。由 AI 生成，安全通用。
**后续铺开**(不改代码,仅加 `CONTENT_SEED` 数据)：自然拼读 26 字母、英语单词 ~30、数字游戏 ~10、百科 ~20。首期 `seed_content` 逻辑已能处理全部 6 类,新增内容重启即幂等写入。

## 5. API 设计

新增 `app/api/content.py`，prefix `/api/content`：

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/api/content/categories` | 列出内容库涵盖的大类(6 类)及每类条目数 |
| GET | `/api/content/units?category_id=` | 列出某大类下的内容条目(unit id + name + content_type) |
| GET | `/api/content/detail?unit_id=` | 取单条内容详情(unit + 解析后的 body) |

"学过了"**不新增接口**，前端直接调现有 `POST /api/records`(child_id + category_id + unit_id + learn_date=今天 + duration_min=弹框值 + mastery)。

- 详情接口对所有登录家长可读(public 内容)。
- 服务层 `content_service.py`：list/detail + body JSON 反序列化，按 content_type 组织出参。

## 6. 前端设计

- **入口**：「类目」Tab 页顶部新增「📚 内容库」入口(不新增底部 Tab)。
- **ContentLibraryView.vue**：6 类卡片(带条目数)。
- **ContentListView.vue**：某类下条目列表(古诗列诗名，生字列字…)。
- **ContentDetailView.vue**：按 content_type 渲染富文本详情；底部「学过了」按钮 → 弹时长框(预填 10 分钟)→ 调 `POST /api/records` → 提示成功。
- 需先选定「当前孩子」(复用 childStore.currentId)；未选则提示去「我的」选孩子。
- 纯 CSS，无新依赖。
- API：`frontend/src/api/index.js` 新增 `contentApi`(categories/units/detail)。

## 7. 测试策略

沿用内存 SQLite fixture。新增 `tests/test_content.py`：
- seed 幂等：重复 seed 后 content_detail 数量稳定。
- 新公共大类被创建(英语单词/数字游戏/百科知识)。
- 生字/古诗等既有大类被填充条目 + 详情。
- detail 接口正确反序列化各 content_type 的 body。
- 「学过了」流程：调 `POST /api/records` 生成记录，关联到内容 unit，overview 里体现。
- 内容 unit 是 public，非本人不可编辑(复用现有 catalog 权限，回归验证)。

## 8. 实现顺序

代码一次做全(支持 6 类),seed 内容首期只填古诗 + 生字。

1. 枚举 `ContentType`(6 种) + `content_detail` 表 + schema。
2. `seed_content.py`:`CONTENT_SEED` 首期填古诗 + 生字(AI 生成) + `bootstrap.seed_content`(逻辑通用支持 6 类)。
3. `content_service.py` + `api/content.py`,注册路由。
4. 后端测试,全套回归。
5. 前端 3 个页面 + `contentApi` + 「类目」页顶部入口 + 路由。
6. 构建 + 重启后端 + E2E 冒烟。
7. (后续)铺开其余 4 类:仅向 `CONTENT_SEED` 追加数据,重启幂等写入,零代码改动。

## 9. 已确认决策

1. **入口位置**：「类目」Tab 页顶部新增「📚 内容库」入口，不新增底部 Tab。
2. **单词大类命名**：「英语单词」(与学科归属一致)。
3. **内容选材偏好**：通用精选,不强绑教材版本(安全、通用、年龄适宜)。
4. **首期范围**：**先做古诗 + 生字 2 类**验证完整闭环(浏览 → 详情 → 「学过了」生成记录 → 统计体现),形态验证后再铺开自然拼读/单词/数字游戏/百科。
   - 数据模型/枚举/API/前端页面**一次做全**(6 种 content_type 都定义好),仅 **seed 内容**首期只填古诗+生字,其余留空大类待后续补内容。这样铺开时零改代码,只加数据。
