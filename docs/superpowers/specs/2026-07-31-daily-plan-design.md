# GrowTree 每日学习计划 + 首页引导 — 设计文档

> 状态:待评审
> 关联:`docs/superpowers/specs/2026-07-31-content-library-design.md`(内容库)、`HomeView.vue`
> 日期:2026-07-31

## 1. 背景与目标

内容库已上线(古诗 + 生字,代码支持 6 类)。但当前**首页对"新用户/未选大类"的引导很弱**:没有在学大类时只显示一句「去类目里勾选 →」。本次把三个诉求合成一个连贯功能:

1. **首页古诗/生字学习入口**:首页能直接进入古诗/生字学习(后续 4 类内容铺开后自动纳入)。
2. **空态引导**:用户进来没有在学计划时,引导 TA 一步建立每日学习计划。
3. **每日学习计划**:根据**孩子年龄 + 家长选择的学习目标**,规则化生成"今日要学的 N 条内容"。

**定位**:计划的内容源 = **内容库**(仅内容库内容)。计划 = 每天从所选内容大类里,按顺序推进 N 条尚未学过的条目;点「学过了」产生 record 后,次日自动推进到下一条。

## 2. 已锁定决策(来自需求澄清)

| 决策点 | 选择 | 说明 |
|---|---|---|
| 计划生成方式 | **规则模板**(零依赖) | 不接 AI,按固定规则从内容库挑条目 |
| 学习目标来源 | **新增引导流程** | 首次无计划 → 家长选内容大类 + 每日条目数 → 存为该孩子的计划配置 |
| 首页呈现 | **今日计划卡片置顶 + 空态引导** | 计划卡在顶部;无计划显示引导卡;下方保留原「在学大类」列表 |
| 计划定量 | **按条目数** | 每日目标 = N 条;已学条目自动推进 |
| 计划覆盖范围 | **仅内容库内容** | 首期古诗+生字,后续 4 类 seed 后自动可选 |

**不做(YAGNI)**:AI 生成计划、跨天补卡/连续打卡激励、计划提醒推送(触达模块已另有)、多套计划模板、按分钟数配额(只按条目数)。

## 3. 数据模型

### 3.1 新增表 `child_plan`(每个孩子 1:1 计划配置)

| 字段 | 类型 | 说明 |
|---|---|---|
| id | int PK | |
| child_id | int FK→child.id, **unique**, index | 一对一 |
| category_ids | Text(JSON) | 选入计划的**内容库大类** id 列表,如 `[3, 4]`(古诗/生字)。JSON 字符串,SQLite 无原生 JSON |
| daily_count | int | 每日目标条目数(总数,跨所选大类轮流取) |
| created_at | datetime | |
| updated_at | datetime | |

- 1:1:`child_id` 唯一约束。无行 = 该孩子尚未建立计划(触发首页引导)。
- `category_ids` 只允许内容库大类(有 `content_detail` 的 public 大类);写入时校验。
- 年龄不入库:仅在**引导 UI 里**用 `birthday` 推荐默认条目数/默认大类,核心逻辑不依赖年龄(规则模板、零依赖)。

### 3.2 现有表复用(不改结构)
- `record`:「学过了」产生的 record(带 `unit_id`)是"已学"的唯一信号源。
- `content_detail` / `unit` / `category`:计划条目池 = 有 detail 的 public unit。
- **不使用 `ChildUnitProgress`**:record 创建并不写 progress,故已学判定统一走 `Record.unit_id`。

## 4. 计划生成规则(今日计划)

`plan_service.today_plan(db, parent_id, child_id)`:

1. 取该孩子 `child_plan` 配置;无配置 → 返回 `{configured: false}`(首页显示引导)。
2. 对每个所选大类,取其内容条目池:有 `content_detail` 的 public unit,按 `sort, id` 升序。
3. **轮流交织**(round-robin)各大类条目池成一个有序总池 pool(古诗1、生字1、古诗2、生字2…),保证多类均衡推进。
4. 计算两个"已学"集合(仅该孩子):
   - `learned_before_today` = `Record.learn_date < today` 的 distinct `unit_id`
   - `learned_today` = `Record.learn_date == today` 的 distinct `unit_id`
5. **候选池** = pool 里剔除 `learned_before_today` 的条目(昨天及以前学过的自动推进掉)。
6. **今日计划** = 候选池前 `daily_count` 条。每条标记 `done = unit_id ∈ learned_today`。
7. 返回 `done_count`(今日已完成数) / `total`(= daily_count 与候选池长度取小)。

**稳定性**:`learned_before_today` 当天内不变,故今日计划列表当天稳定;当天点「学过了」只把对应项标记为 ✓(仍在列表内),不会立刻被顶替。次日,今日学过的进入 `learned_before_today` 而自动移出,新条目补上 → 自然推进。全部条目学完则今日计划为空(前端提示"已学完,去内容库看更多")。

## 5. API 设计

新增 `app/api/plan.py`,prefix `/api/plan`,均 `Depends(get_current_parent)`:

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/api/plan/today?child_id=` | 今日计划:`{configured, config, items[], done_count, total}` |
| PUT | `/api/plan?child_id=` | upsert 计划配置,body `{category_ids:[], daily_count}` |

- `items[]` 每项:`{unit_id, name, content_type, category_id, category_name, done}`,前端点击直达 `content-detail`。
- `config`:`{category_ids, daily_count}`,无配置时为 `null`。
- 引导 UI 需要"可选内容大类"列表 → **复用现有 `GET /api/content/categories`**,不新增接口。
- PUT 校验:`category_ids` 非空、且都是内容库大类;`daily_count` 1~20。越权/非本人孩子 → 复用 `get_owned_child` 的 404。

## 6. 前端设计

### 6.1 HomeView 结构(自上而下)
1. **今日计划区**(新增,置顶):
   - 未选孩子 → 原有提示(去「我的」)。
   - 已选孩子 + **无计划**(`configured=false`)→ **引导卡**:「📅 为 TA 定制每日学习计划」+ 一句文案 + 「立即定制」按钮 → 打开计划设置弹框。
   - 已选孩子 + **有计划** → **今日计划卡**:标题「今日计划 done/total」+ 条目列表(每条:内容类型 emoji + 名称 + ✓/○,点击 → `content-detail`)。全部完成 → 祝贺文案 + 「去内容库看更多」。卡片右上角「调整计划」→ 打开设置弹框(预填当前配置)。
2. **在学大类区**(保留原有 overview 列表 + QuickRecordModal)。

### 6.2 计划设置弹框(新增组件 `PlanSetupModal.vue` 或内联)
- 加载 `contentApi.categories()` 列出可选内容大类(古诗/生字…),多选(checkbox)。
- 每日条目数:数字输入,默认按年龄推荐(见 §6.3)。
- 保存 → `planApi.save(childId, {category_ids, daily_count})` → 刷新今日计划。
- 未选任何大类 / daily_count 非法 → 前端提示。

### 6.3 年龄推荐默认(仅 UI 提示,不入库)
- 由 `childStore.current.birthday` 算年龄:
  - <4 岁 → 默认 2 条、默认勾选「古诗」。
  - 4~5 岁 → 默认 3 条、勾选「古诗+生字」。
  - ≥6 岁 → 默认 4 条、勾选全部内容大类。
- 无生日 → 默认 3 条、勾选全部。家长可随意改。

### 6.4 API 封装
`frontend/src/api/index.js` 新增 `planApi`:`today(childId)` / `save(childId, payload)`。

## 7. 测试策略(`tests/test_plan.py`)
- 无配置时 `today` 返回 `configured=false`。
- PUT 建配置 → GET 返回 configured=true、items 数量 = min(daily_count, 池长)。
- 校验:空 category_ids 拒绝、非内容库大类拒绝、daily_count 越界拒绝、非本人孩子 404。
- 轮流交织顺序正确(古诗/生字交替)。
- 「学过了」当天:对应 item `done=true` 且仍在列表(当天稳定),`done_count` +1。
- 跨天推进:`learn_date` 设为昨天的已学条目被移出候选,新条目补上。
- 全部学完 → items 为空、total=0。
- PUT 幂等 upsert:再次 PUT 覆盖而非新建行。

## 8. 实现顺序
1. `child_plan` 表 + `ChildPlan` 实体 + schema(`PlanConfigIn` / `PlanTodayOut`)。
2. `plan_service.py`:`save_config` + `today_plan`(轮流交织 + 已学推进)。
3. `api/plan.py`,注册路由到 `main.py`。
4. 后端测试 + 全套回归。
5. 前端:`planApi` + HomeView 计划区(引导卡/今日计划卡)+ 计划设置弹框。
6. 构建 + 重启后端 + E2E 冒烟。

## 9. 待确认
- 计划条目分配用"总条目数轮流交织"(本设计)而非"每类各 N 条"——简单且均衡,后续如需再细化。
