# AGENTS.md

本文件写给在此仓库工作的 Agent。只写工具管不住、但可判定的约定；不描述状态，不列变更历史。

## 项目定位

AstrBot 插件（Star），提供早安播报、习惯提醒、日程提醒与 LLM 日程管理，可同步 Apple 日历与 Notion 待办，并通过 LLM 工具读写 Notion 数据库。
宿主为 AstrBot 4.30.0。与 MaiBot 同构插件 `maibot_plugin_schedule_assistant` 同业务、同外部客户端。

## 目录职责

- `main.py`：Star 生命周期与装配，只做 wiring，不承载调度或文案逻辑。
- `scheduling.py`：唯一的调度入口。注册 basic job、扫描日程、预注册喝水与推送 job。
- `prompts.py`：五类内置提示词与 `render()`。
- `notices.py`：把数据拼成推送文本（时间标签、日程与待办格式）。
- `briefing.py`：早安播报的数据组装（天气、24 小时日程、Notion）。
- `calendar_sync.py`：Apple 日历同步与删除保护。
- `ical.py`：iCalendar 解析与序列化，纯函数；折行、转义、周期展开与 UTC 序列化都在这里。
- `caldav_client.py`：CalDAV 协议层；发现、列日历、`REPORT calendar-query` 取窗、带条件的写入与删除、限流退避。
- `schedule_store.py`：唯一的本地持久化层。
- `apple_calendar.py`、`notion_client.py`、`weather.py`：外部服务客户端。
- `notion_props.py`：Notion 属性编解码，纯函数、无网络与宿主依赖；与 MaiBot 同构插件共用同一份代码。
- `tools/schedule_tools.py`：4 个日程工具。
- `tools/notion_tools.py`：5 个 Notion 数据库工具（看库、查库、最近待办、新建、修改）。
- `_conf_schema.json`、`.astrbot-plugin/i18n/{zh-CN,en-US,ja-JP,ru-RU}.json`：配置面板的字段定义与四语文案。
- `settings.py`：把宿主配置解析成 `Settings`，含 `parse_notion_databases()` 与 `parse_target()`。
- `tests/`：pytest 测试；`tests/conftest.py` 把仓库注册成 `schedule_assistant` 包。

## 架构边界

- 发送只走框架主动 Agent：`add_active_job(payload={"session": umo, "note": note}, run_once=True, run_at=...)`。插件不得直接调用 `context.send_message` 或平台适配器发送。
- 调度只在 `scheduling.py` 内完成；`main.py` 不得注册 cron job。
- 持久化只经 `schedule_store.py`。KV 键只允许 `schedules_<umo>`，不得新增其他 KV 键。
- 推送文本只在 `notices.py` 组装，提示词模板只在 `prompts.py`。`scheduling.py` 不拼长文案。
- LLM 工具只从 `context.context.event.unified_msg_origin` 取当前会话，不缓存身份。
- 时区只取 `Settings.timezone`；不得在业务代码里硬编码 `Asia/Shanghai`。
- 日志只走 `from astrbot.api import logger`：插件源码不得 `import logging`，也不得 `logging.getLogger(__name__)` 兜底，否则上架审核直接驳回。
- 共享的五个文件不 import 宿主模块，因此也不 import `logging`：日志记录器只由构造函数注入，未注入时静默跳过，不设任何兜底 logger（`notion_client.py` 的 `_warn`、`apple_calendar.py` 的 `_log` 即此形态）。
- 所有推送为纯文本，不引入 Markdown 渲染或平台降级分支：平台侧会自行降级 Markdown，模板里写表格或标题会被压平，否则实际效果与预期不符。

## 生命周期与调度

- `initialize()` 装配服务并启动调度；`terminate()` 停止调度、关闭 Notion 与 Apple 客户端。
- 插件创建的 job 名必须以 `日程助手` 开头（`settings.JOB_PREFIX`）。
- basic job 一律 `persistent=False`；一次性推送用 `run_once=True` + `run_at` + `persistent=False`。
- 启动时先删除所有前缀 job，再按 `settings.target_umos` 重新注册，避免重启后残留任务重复触发。
- 注册 basic job 与 active job 都必须传 `description`：宿主面板按它显示任务名，缺失时回落成 job_id。播报写播报内容，推送写「推送：<种类>」「日程提醒：<标题>」。
- 目标会话只来自 `settings.target_umos`，经 `parse_target()` 校验为完整 UMO；非法项告警一次并跳过。
- `schedule_reminder_minutes` 取 0 表示到点提醒；扫描是定时的、时差不可信，到点模式下文案统一为「即将开始」，不按剩余分钟数报数。

## 外部契约

- UMO 形如 `platform:message_type:session`；只接受 `FriendMessage` 与 `GroupMessage` 两种消息类型。
- 群聊按独立会话处理，群内共享一份日程，并接收全部推送。
- Notion 只经官方 API（`https://api.notion.com/v1`），请求头固定 `Notion-Version: 2026-03-11`；查询走 `POST /data_sources/{id}/query`，`/databases/{id}/query` 在该版本返回 400。
- 数据库 ID 与 data source ID 都可作为配置值；`GET /databases/{id}` 取 `data_sources[0]`，404 时把原值当 data source ID。
- 归档用 `PATCH /pages/{id}` 的 `in_trash`，`archived` 已废弃；创建页面用 `parent.type = "data_source_id"`。
- 属性名不写死：状态、标题、日期按属性类型与常见命名定位（`notion_props.find_property` / `status_property` / `date_property`）。
- 写入前必须过 `notion_props.property_payload`，由它拒绝只读类型与未知类型；错误以中文文本返回 LLM，不向上抛异常。
- Notion 客户端按需构造，只在 `notion_token` 与 `notion_databases` 都有值时注册工具；未配置时插件照常启动。
- 主动 Agent 投递：cron manager 取 job payload 的 session 与 note，经 `wake_main_agent` 构造 `AgentWakeupEvent` 投进事件队列，主 Agent 按该会话人格与历史生成正文，再经 `send_message_to_user` 发送；role 恒为 member。
- 定时投递只走 cron manager 的 active job，不自建 prompt、不改用 `ctx.agent.run_turn`。

## 跨仓同步

- 以下五个文件与 MaiBot 仓 `maibot_plugin_schedule_assistant` 逐字节一致：`notion_props.py`、`notion_client.py`、`ical.py`、`caldav_client.py`、`apple_calendar.py`。改任一侧必须在另一侧同步同一份内容并核对哈希（`Get-FileHash` 或 `sha256sum`），不写平台差异分支、不加条件导入。
- 两侧不一致时以本仓为源：核对差异、在本仓定稿后再同步到 MaiBot 仓，不要在两边分别改出一个折中版本。
- 共享文件只用标准库与 `aiohttp`、`python-dateutil` 这类通用依赖，不 import 宿主 `astrbot` 或 MaiBot SDK；日志记录器由调用方注入，不 import `logging`。
- `schedule_store.py` 是例外：本仓走宿主 KV，MaiBot 仓写文件。只同步数据结构与同步算法，不同步后端。
- 两仓插件版本同号发布。日常功能改动不碰版本号，发版由明确指令触发。

## 配置与 i18n

- 新增或改名配置项时，同一次改动里必须一起改：`settings.py` 的字段与解析、`_conf_schema.json`、四份 `.astrbot-plugin/i18n/*.json`、四份 README 的配置表与「快速配置模板」段、`tests/test_settings.py` 的断言。缺任何一处都会让面板文案与代码对不上。
- i18n 以 `zh-CN.json` 为基准（含 `metadata` 与 `config` 两棵子树），其余三语按键路径一一对应，键名与占位符（如 `{notion_block}`）逐字保留。
- i18n 文案体例：组与项标题用名词短语，布尔项以「启用」开头；`hint` 按「用途 → 怎么填 → 注意或默认」用分号连接、句末不加标点、示例用「如」、单位写正文。
- 配置项类型决定面板控件：`string` 渲染单行输入，`text` 渲染多行文本框（提示词模板必须用 `text`）。
- 版本号在三处，改版本时一起改：`metadata.yaml` 的 `version`、`__init__.py` 的 `__version__`、`CHANGELOG.md` 的版本条目。README 的版本徽章是 shields 动态徽章，不需要手改。
- 新增定时提醒不只是一条配置：`settings.py` 字段、`scheduling.py` 的 `_register_basic_jobs()` 注册与默认值常量、`prompts.py` 的内置模板、`notices.py` 的文本组装各改一处，`scheduling.py` 里不拼长文案。

## 验证

提交前依次通过：

```powershell
python -m ruff format .
python -m ruff check .
python -m pytest tests -q
```

- 测试要导入宿主的 `astrbot` 包：在没有安装宿主的解释器里跑，`test_briefing.py`、`test_notices.py`、`test_schedule_store.py`、`test_scheduling.py`、`test_tools.py` 五个文件会直接收集失败。用宿主自带的虚拟环境，并把宿主源码目录放进 `PYTHONPATH`。
- 涉及调度、配置或生命周期的改动，另在宿主实例热重载后确认：日志无异常、`list_jobs` 只有前缀匹配的 job、目标会话能收到推送。热重载未开启的实例，复制文件后需在面板手动重载。
- 新增行为至少配一条用例；能并进现有测试文件的，不新建文件。

## 提交与发版

- 提交前缀：`feat`、`fix`、`docs`、`chore`、`test`、`style`；破坏性变更加 `!`（如 `feat!:`）。
- 发版顺序：commit → 注释 tag `v<x.y.z>` → `git push origin main <tag>` → `gh release create`，Release 正文与该版本 CHANGELOG 条目的中英两段逐字镜像。

## 禁止

- 不引入 `requests`、`apscheduler`：宿主已提供异步 HTTP 与 cron manager，混入同步库或第二套调度会与主动 Agent 路径冲突。
- 不新增 persona、昵称、Markdown 相关配置：推送为纯文本，平台侧会自动降级 Markdown，模板里写表格反而不稳。
- 不自动修改 `metadata.yaml` 的版本号、不打 tag、不发 Release：发版需明确指令。
- 不把用户配置、密钥或运行时数据写入仓库：`data/` 与宿主配置含个人日程与明文令牌。
- 不引入 Maton 或其他 Notion 网关，不为旧配置项名保留兼容分支：Notion 走官方 API。
