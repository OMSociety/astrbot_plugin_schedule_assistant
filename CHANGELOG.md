# Changelog

本项目的更改记录在此文件。

All notable changes to this project are documented in this file.

格式基于 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)；
版本号遵循 [语义化版本](https://semver.org/lang/zh-CN/)。

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [2.4.0] - 2026-12-02

### 新增

- 日程提醒的提前量支持 0：`schedule_reminder_minutes` 填 0 时日程开始即提醒，文案为「即将开始」；全天日程仍不提醒

### 变更

- 宿主基线抬到 AstrBot 4.30.0：`metadata.yaml` 补 `astrbot_version: ">=4.30.0"` 作为加载门槛，低于该版本的实例拒绝加载；同时补 `short_desc` 与 `category`，市场卡片显示一句话简介并归入 productivity 分类
- LLM 工具的类型导入改走公开面：`FunctionTool` 取自 `astrbot.api`，`AstrAgentContext` 与 `ContextWrapper` 取自 `astrbot.api.agents`
- 配置面板中日程提醒、日历同步、外部服务、提醒模板四组默认折叠，基础设置保持展开；键名与默认值不变
- 四份 README 与 AGENTS.md 按 4.30 的主动 Agent 投递路径重述：插件按时刻整理数据、写好任务说明交给 active job，cron manager 唤醒目标会话的主 Agent 生成正文并经 `send_message_to_user` 发送

### 修复

- 未来任务面板里的任务补上可读说明：基础播报显示播报内容，日程与喝水推送显示「日程提醒：<标题>」「喝水提醒」，不再回落成一串任务 ID
- `create_schedule` 的说明改为如实描述能力，不再声称日程不同步到日历；九个工具的说明里删掉与运行期校验重复的会话限制提示

### Added

- The reminder lead time accepts 0: with `schedule_reminder_minutes` set to 0 the reminder fires as the event starts and reads "即将开始"; all-day events still do not remind

### Changed

- Host baseline moved to AstrBot 4.30.0: `metadata.yaml` declares `astrbot_version: ">=4.30.0"` as a load gate, so older instances refuse the plugin; it also gains `short_desc` and `category`, so the market card shows a one-line summary and the plugin is filed under productivity
- LLM tools import their types from the public surface: `FunctionTool` from `astrbot.api`, `AstrAgentContext` and `ContextWrapper` from `astrbot.api.agents`
- Four configuration groups — schedule reminders, calendar sync, external services and reminder prompts — start collapsed, while basic settings stay expanded; key names and defaults are unchanged
- The four READMEs and AGENTS.md describe the 4.30 proactive Agent delivery path: the plugin assembles the data and a task note at the right time and hands them to an active job, and the cron manager wakes the main Agent of the target session to write the message and send it through `send_message_to_user`

### Fixed

- Tasks in the future-task panel carry readable descriptions: broadcasts show what they broadcast, and schedule and water pushes are labelled `日程提醒：<标题>` and `喝水提醒` instead of falling back to a task id
- The `create_schedule` description states what the tool does and no longer claims events skip the calendar; the nine tool descriptions drop the session restriction already enforced at runtime

## [2.3.1] - 2026-11-30

### 修复

- 状态属性的结构说明只列选项名；写入时若给的是状态分组名，提示会指出它是分组而不是选项
- 插件不再创建标准库日志记录器，日志统一由宿主注入

### Fixed

- Status properties list option names only in the schema summary; writing a status group name now says it is a group, not an option
- The plugin no longer creates standard-library loggers; logging goes through the host logger
## [2.3.0] - 2026-11-30

### 更新说明

升级到 2.3.0 后需要重新配置 Notion。Notion 接入改为直连官方 API，旧版的 Maton 网关配置不再读取：在 [notion.so/developers](https://www.notion.so/developers) 新建个人访问令牌（功能勾选 Notion API），把令牌填入 `notion_token`，并在 `notion_databases` 里按 `名称:库ID` 逐行列出数据库。步骤见 README 的「第三步（可选）：配置 Notion 同步」。

### 新增

- 五个 Notion 数据库工具：列出数据库与属性结构、按过滤与排序查询、列出最近待办、新建页面、修改属性与归档页面。写入覆盖文本、数字、单选、多选、状态、日期、勾选、链接、邮箱、电话、人员、文件与关联；公式、汇总、创建与编辑时间等只读属性在写入时被拒绝并说明原因。
- 工具 `notion_recent_todos`：按库列出最近的待办，默认合并已配置的库、跳过已完成与已搁置、按截止日升序；`include_completed` 为真时改为按最近修改倒序列出，用于找回刚被改过状态的那条。
- 配置项 `notion_ignored_statuses`、`notion_due_horizon_days`、`notion_max_todos`，分别控制播报跳过的状态、截止日窗口与最多条数。
- 日历同步改为取窗口内事件：CalDAV 改用 `REPORT calendar-query`，一轮的请求数从「每个事件一次」降到「每个日历一次」；早安播报只取两天，定时同步取七天。
- 周期事件按 RRULE 展开成一次次发生，展开失败时按单次事件处理；标题与备注里的逗号、分号、反斜杠与换行读写都能原样还原。

### 变更

- 破坏性变更：Notion 接入由 Maton 网关改为 Notion 官方 API，请求头 `Notion-Version: 2026-03-11`，查询走 data source 端点。配置项随之改名：`maton_api_key` → `notion_token`，`notion_db_ids` → `notion_databases`。
- 播报不再依赖「事务」「阅读」两个固定库名与固定属性名：任意配置的数据库都能参与，状态、标题与日期属性按属性类型和常见命名自动识别。
- 播报条数改由 `notion_max_todos` 控制，早安提示词模板与 `{notion_todos}` 占位符保持不变。
- 写入与删除按事件所属日历路由：本地日程记录来源日历与发生时刻，改期不再落到别的日历。
- 日历列表不再要求 URL 里含 UUID：共享与订阅日历一并列出，只读日历在写入前就被识别并拒绝。
- 订阅源（WebCal）与周期事件只改本地，不回写日历。

### 修复

- 修复 WebCal 源返回 404 时被当成空日历、从而把本地日程当作已删除的问题；状态码非 2xx 现在记为读取失败，本轮不做删除。
- 修复长标题在折行处被截断，以及标题与备注里的逗号、分号、反斜杠、换行丢失的问题。
- 修复日历里已经过去的事件永远留在本地日程里的问题：获得删除授权后，苹果来源的条目只在「未来超出同步窗口」时保留。
- 修复提示词模板配置项只能单行输入的问题，五个模板改为多行文本框。
- 九个 LLM 工具的说明统一表述风格。

### 移除

- Maton 网关客户端，以及按「事务」「阅读」识别库用途的逻辑。

### Upgrading

Notion has to be configured again after 2.3.0. The plugin now talks to the official API directly and no longer reads the old Maton gateway settings: create a personal access token at [notion.so/developers](https://www.notion.so/developers) with the Notion API capability, put it in `notion_token`, and list the databases line by line in `notion_databases` as `name:database_id`. See "第三步（可选）：配置 Notion 同步" in the README.

### Added

- Five Notion database tools: list databases with their schema, query with filters and sorting, list recent to-dos, create pages, update properties and archive pages. Writing covers text, number, select, multi-select, status, date, checkbox, URL, email, phone, people, files and relation; properties maintained by Notion (formula, rollup, created and edited times) are refused with an explanation.
- Tool `notion_recent_todos`: lists recent to-dos per database, merging the configured ones by default, skipping completed and shelved rows and sorting by due date; with `include_completed` it returns rows by last edit time instead, which finds the one whose status was just changed.
- Settings `notion_ignored_statuses`, `notion_due_horizon_days` and `notion_max_todos`, controlling which statuses the briefing skips, the due-date window and the number of rows.
- Calendar sync now reads only the events inside a window: CalDAV uses `REPORT calendar-query`, cutting the requests per round from one per event to one per calendar; the morning briefing asks for two days and the periodic sync for seven.
- Recurring events are expanded by RRULE into individual occurrences and treated as single events when expansion fails; commas, semicolons, backslashes and line breaks in summaries and notes survive a round trip.

### Changed

- Breaking change: Notion access moved from the Maton gateway to the official Notion API, with `Notion-Version: 2026-03-11` and queries sent to data source endpoints. The settings were renamed accordingly: `maton_api_key` → `notion_token`, `notion_db_ids` → `notion_databases`.
- The briefing no longer depends on the two fixed databases "事务" and "阅读" or on fixed property names: any configured database takes part, and the status, title and date properties are detected by type and common naming.
- The row count is now set by `notion_max_todos`; the morning prompt template and the `{notion_todos}` placeholder are unchanged.
- Writes and deletes are routed by the calendar an event came from: local schedules remember their source calendar and occurrence, so a rescheduled event no longer lands in another calendar.
- Calendar listing no longer requires a UUID in the URL: shared and subscribed calendars are listed too, and read-only calendars are refused before any write.
- Subscribed feeds (WebCal) and recurring events are changed locally only and never written back.

### Fixed

- Fixed a WebCal feed answering 404 being taken for an empty calendar, which made the local copies look deleted; a non-2xx status is now a read failure and no deletion happens in that round.
- Fixed long summaries being cut at a folded line, and commas, semicolons, backslashes and line breaks being lost in summaries and notes.
- Fixed events that already happened staying in the local schedule forever: with delete permission, calendar-sourced items are kept only when they lie beyond the sync window in the future.
- Fixed the prompt template settings accepting a single line only; all five templates are now multi-line text boxes.
- The descriptions of all nine LLM tools now share one wording style.

### Removed

- The Maton gateway client and the logic that recognised databases by the names "事务" and "阅读".

## [2.2.1] - 2026-11-16

### 变更

- 日程工具仅在 `user_umos` 列出的会话中可用；名单外调用返回未启用提示，避免写入永远不会被扫描或提醒的日程。工具说明与配置提示同步标明这一范围。

### 修复

- 移除 `update_schedule` 对 `ScheduleItem` 不存在字段 `last_triggered` 的赋值。

### Changed

- Schedule tools are available only in sessions listed in `user_umos`; calls from other sessions return a not-enabled message instead of writing schedules that would never be scanned or reminded. Tool descriptions and configuration hints now state this scope.

### Fixed

- Removed the `update_schedule` assignment to `last_triggered`, a field that `ScheduleItem` does not have.

## [2.2.0] - 2026-11-16

### 变更

- 破坏性变更：日程工具的 `create_schedule` / `update_schedule` 改用 ISO 8601 结构化参数（`start` / `end` / `all_day`），不再解析自然语言时间；过去的开始时间与 2100 年之后的日期会被拒绝。
- 五份内置提示词改为短任务说明（数据加一句要求），自定义提示词整段接管；早安播报不再带字数与输出格式约束。

### 移除

- 自然语言时间解析模块及其测试。

### 修复

- 删除日程时先删除 Apple 事件，失败则保留本地日程并提示。
- Apple 同步不再删除同步窗口之外的本地日程。
- CalDAV 与 WebCal 请求不再跟随重定向。
- `list_schedules` 默认为最近 7 天，与工具说明一致。

### Changed

- Breaking change: `create_schedule` / `update_schedule` now take structured ISO 8601 `start` / `end` / `all_day` parameters; natural-language time parsing is gone, and past start times or years beyond 2100 are rejected.
- The five built-in prompts are now short task notes (data plus one instruction), and a custom prompt takes over the whole text; morning briefings no longer carry word-count or output-format constraints.

### Removed

- The natural-language time parser module and its tests.

### Fixed

- Deleting a schedule removes the Apple event first; a failed delete keeps the local entry and reports the error.
- Apple sync no longer deletes local entries outside the sync window.
- CalDAV and WebCal requests no longer follow redirects.
- `list_schedules` defaults to the next 7 days, matching the tool description.

## [2.1.0] - 2026-11-16

### 修复

- 日志记录器统一改为 `from astrbot.api import logger`，移除各模块自行创建的 `logging.getLogger("astrbot")`，符合插件市场上架规范。

### Fixed

- Logger instances now come from `from astrbot.api import logger`; per-module `logging.getLogger("astrbot")` calls are removed to meet the plugin market requirements.

## [2.0.0] - 2026-11-15

### 新增

- 定时提醒改由 AstrBot 主动 Agent 投递：插件只登记调度、组装任务说明，主 Agent 按目标会话的人格与历史生成正文，再经 `send_message_to_user` 发送。
- 时区跟随宿主全局 `timezone` 配置，插件不再硬编码 `Asia/Shanghai`；Apple 日历读写按该时区换算。
- 配置项 `user_umos`：填写完整 UMO，支持私聊与群聊；群聊按独立会话共享日程并接收全部推送。
- 启动时清理全部前缀任务并按配置重新注册，一次性推送任务不持久化。

### 变更

- 提醒统一为纯文本，移除 Markdown 渲染与按平台降级。
- 自定义提示词整段接管写作要求与输出要求；内置模板重写，早安保留写作要求与示例，其余四类只保留数据段与输出要求。
- 日程提醒改为每分钟扫描，全天日程不提醒。
- 配置项 `user_ids` 改为 `user_umos`，只接受完整 UMO；非法项启动告警一次并跳过，删除私聊绑定与已知用户回退。
- 喝水提醒按当天时刻预注册，不再自续期。
- 早安待办区分「未配置」「获取失败」「暂无」；Notion 查询失败会记录 WARNING。
- 「晚上12点」解析为次日 00:00。
- README 四种语言按新的推送方式与配置重写。

### 移除

- 配置项 `persona_id`、`user_nickname`、`message_render_settings`、`schedule_reminder_check_interval`。
- 自建对话历史、昵称、已知用户索引、习惯存储与防重时间戳。
- 私聊绑定监听与 `user_platform_<uid>` 存储。
- 依赖 `apscheduler`。

### Added

- Scheduled reminders are delivered by AstrBot's proactive Agent: the plugin registers schedules and assembles a task note, while the main Agent writes the text with the target session's persona and history and sends it through `send_message_to_user`.
- The plugin follows the host's global `timezone` instead of hardcoding `Asia/Shanghai`; Apple Calendar reads and writes are converted with that timezone.
- `user_umos` config: full UMOs, private chats and groups; a group is an independent session with one shared schedule list and receives every push.
- Startup removes all prefixed jobs and re-registers them from config; one-shot push jobs are not persisted.

### Changed

- All reminders are plain text; Markdown rendering and per-platform fallback are gone.
- A custom prompt takes over both the writing and output requirements. The built-in prompts were rewritten: the morning prompt keeps its writing requirement and example, while the other four keep only the data block and output requirement.
- Schedule reminders tick every minute; all-day schedules are skipped.
- `user_ids` is now `user_umos` and accepts full UMOs only; malformed entries are skipped with one startup warning. Private-chat binding and the known-user fallback were removed.
- Water reminders are pre-registered for the day's time slots instead of rescheduling themselves.
- The morning Notion section distinguishes not configured, failed and empty; Notion query failures log a WARNING.
- "晚上12点" now resolves to 00:00 the next day.
- All four READMEs were rewritten for the new delivery model and configuration.

### Removed

- Config keys `persona_id`, `user_nickname`, `message_render_settings`, `schedule_reminder_check_interval`.
- The plugin's own conversation history, nickname store, known-user index, habit storage and deduplication timestamps.
- The private-chat binding listener and `user_platform_<uid>` storage.
- The `apscheduler` dependency.

## [1.3.1] - 2026-11-04

### 新增

- **读取不完整时不再删除本地日程**：读取日历事件这一步会一并交回问题列表，日历发现失败、列出日历返回非 207、某个日历抓取失败、单个事件文件没拉到、WebCal 订阅读取失败都会记入其中；只有问题列表为空（这一轮确实读全了）才允许删除 Apple 端已不存在的本地日程。
- **读取不完整的提示**：同一原因只报一次 WARNING（写明本轮只做新增与更新、不删除本地日程），之后降为 DEBUG。

### 变更

- 本地日程的删除最多推迟一轮同步（默认 30 分钟）：等待下一轮读取完整再删。

### 修复

- **读取不完整时的静默删除**：此前某个日历抓取失败（或同时配置了 WebCal）会让该日历下带 Apple UID 的本地日程被判为「Apple 端已删除」并静默移除，用户只能看到日程消失。

### Added

- **Local schedules are no longer deleted when a read is incomplete**: the event read now also returns a list of problems — a failed discovery, a non-207 calendar listing, a failed per-calendar fetch, an individual event file that could not be retrieved, or a failed WebCal subscription read all land in it. Deletion of local schedules whose Apple event is gone happens only when that list is empty (the round really read everything).
- **A notice for incomplete reads**: the same reason is logged as WARNING once (stating that this round only adds and updates, without deleting local schedules), then downgraded to DEBUG.

### Changed

- Deleting a local schedule is postponed by at most one sync round (30 minutes by default) while waiting for a complete read.

### Fixed

- **Silent deletion on an incomplete read**: a failed per-calendar fetch (or a configured WebCal feed) used to make local schedules carrying an Apple UID look like events deleted on the Apple side, and they were removed silently — the user only saw the schedule disappear.

## [1.3.0] - 2026-11-04

### 新增

- **CalDAV 服务器地址可配置**（`calendar_sync_settings.apple_calendar.caldav_host`）：留空使用 `caldav.icloud.com`，可填 `caldav.icloud.com.cn`，或账号自己的分区主机（`pXX-caldav.icloud.com.cn`）。
- **默认入口被拒绝认证时自动回退中国大陆区入口**：同一份凭据会再试 `caldav.icloud.com.cn` 一次，生效的入口写进日志；自行指定了 `caldav_host` 时不回退。
- **日志给出可用日历清单**：发现成功后按「日历名 → UUID」列出一次，`calendar_id` 照此填写即可。

### 修复

- **CalDAV 写入失败的提示改为按状态码给出可行动原因**：凭据被拒（403 且响应体为空）、网络不通与响应异常此前报出的都是同一句「CalDAV 未连接，无法创建事件」，发现阶段还会误报「未配置 Apple 日历」。现按 401（凭据未填全）/ 403（App 专用密码错误或失效）/ 无法连接网络 / 响应中没有 principal URL 分别说明，同一原因只报一次 ERROR。
- **发现路径只认 207 状态码**：带错误页正文的 4xx 响应不再被正则降级当成发现成功。
- **列出日历失败时记录状态码**：`_list_calendars` 在非 207 响应下不再静默返回空列表。

### 变更

- 创建日程时的「CalDAV 未连接，无法创建事件」由 ERROR 降为 WARNING（原因已在发现阶段以 ERROR 报出）。
- `apple_calendar.calendar_id` 的填写说明改指向日志里的日历清单。

### Added

- **Configurable CalDAV server address** (`calendar_sync_settings.apple_calendar.caldav_host`): leave blank for `caldav.icloud.com`, set `caldav.icloud.com.cn`, or your account's partition host (`pXX-caldav.icloud.com.cn`).
- **Automatic fallback to the Mainland China entry point** when the default entry refuses authentication: the same credentials are retried once against `caldav.icloud.com.cn`, and the entry in effect is written to the log; a user-specified `caldav_host` is never switched.
- **Calendar list in the log**: once calendars are discovered, each is listed as `name → UUID`, which is what `calendar_id` takes.

### Fixed

- **CalDAV write failures now report an actionable reason derived from the status code**: a refused credential (403 with an empty body), an unreachable network and an unexpected response all produced the same `CalDAV 未连接，无法创建事件` line before, while discovery misreported it as `未配置 Apple 日历`. Reasons are now distinguished per 401 (credentials incomplete) / 403 (app-specific password wrong or expired) / network unreachable / no principal URL in the response, and the same reason is logged as ERROR only once.
- **Discovery accepts nothing but status 207**: a 4xx response whose body happens to contain a principal path is no longer downgraded into a successful discovery.
- **Listing calendars now logs the status code**: `_list_calendars` no longer returns an empty list silently on a non-207 response.

### Changed

- The `CalDAV 未连接，无法创建事件` line on event creation is now a WARNING (the reason itself is reported as ERROR during discovery).
- The `apple_calendar.calendar_id` hint now points at the calendar list in the log.

## [1.2.1] - 2026-09-25

### 修复

- **Apple 日历写操作按 HTTP 状态码判定成败**：此前 4xx（凭据失效、日历只读）会被当作成功并写入无效 UID，下一轮同步再据此把本地日程静默删除。
- 创建成功的提示只在真正写入 Apple 日历后出现。
- 修改带 UID 的日程会把改动写回同一个日历事件，不再被下一轮同步用 Apple 旧值还原；写回失败时改为脱离 Apple 同步，避免用户改期被静默还原。
- **提醒的防重标记改为确认送达后才写入**：此前发送失败（含发送函数返回 `False` 的常见路径）也会落标记，导致该日程本期永久不再提醒。
- 修正 iCloud 降级提取路径的 principal 与 calendar-home 地址拼接（此前多一个斜杠会把账号 ID 当成主机名）。
- 日程工具对 LLM 显式传入的 `null` 参数不再抛内部异常；`days` 的边界值回落到默认窗口。
- Apple 日历的失败日志不再整段打印响应体（截断并保留状态码）。

### 变更

- 提醒未送达时会记录告警并保留重试机会；窗口内的重试会重新生成提醒文案（同一条提醒最多数次，窗口过后不再触发）。
- Apple 写回失败时该日程会脱离 Apple 同步：本地改动得以保留，代价是 Apple 侧的旧事件可能在下轮同步中作为新事件拉回，形成一条重复日程。

### Fixed

- **Apple Calendar write operations now judge success by the HTTP status code**: previously a 4xx (expired credentials, read-only calendar) was treated as success and an invalid UID was written, which the next sync then used to silently delete the local schedule.
- The creation-success notice now appears only after the event has actually been written to Apple Calendar.
- Editing a schedule that has a UID now writes the change back to the same calendar event, and it is no longer reverted by the next sync from the stale Apple value; when the write-back fails, the item detaches from Apple sync instead, so the user's reschedule is not silently reverted.
- **The reminder dedup marker is now written only after delivery is confirmed**: previously a failed send (including the common path where the send function returns `False`) still set the marker, so that schedule was never reminded about again for the current period.
- Fixed the principal and calendar-home URL concatenation in the iCloud fallback discovery path (an extra slash previously made the account ID be treated as a hostname).
- The schedule tools no longer raise an internal exception for a `null` argument passed explicitly by the LLM; out-of-range `days` values fall back to the default window.
- Apple Calendar failure logs no longer print the whole response body (it is truncated and the status code is kept).

### Changed

- When a reminder is not delivered, a warning is logged and the retry opportunity is kept; a retry within the window regenerates the reminder text (the same reminder fires at most a few times, and no longer triggers once the window has passed).
- When the Apple write-back fails, the schedule detaches from Apple sync: local changes are preserved, at the cost that the stale Apple-side event may be pulled back as a new event on the next sync, producing a duplicate schedule.

## [1.2.0] - 2026-09-23

### 新增

- **日程支持时间区间与全天**：创建 / 修改日程可写「明天9点到11点」（区间）、「明天全天」或纯日期（全天）；两端纯日期的区间（「明天到后天」）按全天处理，多日取开始日。工具新增 `end_datetime_str`（create_schedule）与 `new_end_datetime`（update_schedule）参数。
- **全天事件写入 Apple 日历为全天事件**（`DTSTART;VALUE=DATE` + 次日结束）；日程列表与今日日程的时间标签支持区间（`15:00-16:30`）与全天（`📅 全天`）。

### 修复

- **修复日程提醒扫描与 Apple 定时同步整体不执行**：锁获取写法 `asyncio.wait_for(lock.acquire(), timeout=0)` 在该语义下必超时（空闲锁也一样），两条定时链路每轮都直接返回、从未真正运行；现改为非阻塞抢锁，锁被占用时跳过本轮。
- 修复提前量窗口漏提醒：判定由「开始前 N 分钟 ±2 分钟」的窄窗口改为「开始前 N 分钟内均触发」（窗口含上边界，扫描间隔不大于提前提醒分钟数时必达）。
- 修复长提前量下同一事件重复提醒：防重标记此前 1 小时后自动失效，提前量大于约 1 小时时事件会在开始前 5 分钟兜底窗口被再次提醒；现防重标记持续有效（事件改期时重置，改期重新提醒）。
- 修复日程列表对纯日期时间串的解析：此前仅认 `%Y-%m-%d %H:%M`，date-only 条目会被静默跳过（全天日程现按日期范围纳入列表）。
- 修复通过工具创建日程时未记录 Apple 事件 UID 的问题：此前下一轮同步会把同一事件当成新事件再入库一份，早安播报里会出现两行。
- 修复「明天下午3点」这类带时段词的口语时间表达解析失败的问题。

### 变更

- 提醒文案的时间标签支持区间（`14:30-16:30`）；日程提醒扫描前先刷新一次 Apple 同步，Apple 事件新增或改期后也会触发一次即时补扫。
- Apple→本地同步在无变化时不再写盘；同步结果新增结束时间与全天标记，改期会重新提醒一次。

## [1.1.0] - 2026-09-13

### 新增

- **WebUI 四语本地化**：新增 `zh-CN` / `en-US` / `ru-RU` / `ja-JP` 四份 i18n 文件（`.astrbot-plugin/i18n/`），插件名、简介与全部 84 条配置项文案在四种界面语言下均正确显示；中文文案与配置 schema 保持逐字镜像。Notion 数据库前缀示例（`事务:` / `阅读:`）为必须保留的字面量，各语言维持原文。
- README 新增多语言版本（English / Русский / 日本語），顶部提供语言导航。

## [1.0.7] - 2026-09-08

### 变更

- 移除 QQ 官方平台主动推送的降级分支：上游 AstrBot ([#9914](https://github.com/AstrBotDevs/AstrBot/pull/9914)) 已支持 QQ 官方 `send_by_session` 主动推送的原声 Markdown，此前为避免 `####`/`**` 源码暴露而做的「QQ 友好排版降级」不再需要。主动推送（早安播报/习惯提醒等）现直接走原生 Markdown 渲染，与被动回复行为一致。
- 显式配置 `qq_markdown_enabled=False` 时，仍保留 QQ 友好排版兜底（该配置项行为不变）。

## [1.0.6] - 2026-09-06

### 修复

- 修复 LLM 熔断期内提醒文案串用的问题：兜底文案改为随每次生成显式传入，习惯提醒的兜底不再可能被早安播报/日程提醒复用。
- 修复按日程 ID 删除时不同步删除 Apple 日历同名事件的问题（此前仅按关键词删除会同步，被删日程会在下次同步时被拉回）。
- 修正 Apple Calendar 兜底解析路径中的 4 处正则转义错误（此前匹配"反斜杠+字母"而非预期字符类，导致解析失败）。

### 变更

- 升级使用框架 `get_using_provider_async` 接口（原同步接口已标记废弃）。
- 移除五个已无调用的遗留方法与读取不存在配置键的死分支，清理过程性日志级别（行为不变）。

## [1.0.5] - 2026-09-02

### 修复

- **Apple 日历 `create_event` 补全 DESCRIPTION 与 ICS 转义**：此前创建事件时不写入备注（`description`），且 `SUMMARY` 未做 RFC 5545 转义，标题含分号/逗号/换行时会导致 ICS 解析错乱。现补 `DESCRIPTION` 行，并对 SUMMARY/DESCRIPTION 做 `\` `;` `,` 换行转义

## [1.0.4] - 2026-09-01

### 安全

- **WebCal 订阅地址增加 SSRF 校验**：`webcal_urls` 此前直接丢给 aiohttp 请求且无地址校验。现校验仅允许公网 `https://`（`webcal://` 自动转 `https://`），拒绝 `localhost`、内网（`192.168.x` / `10.x`）、云元数据（`169.254.169.254`）等地址；README 补充说明

## [1.0.3] - 2026-09-01

### 修复

- **修复早安播报默认模板中条件式占位符未求值的问题**：`DEFAULT_PROMPT_MORNING` 里的 `{weather_forecast if weather_forecast else "暂无"}` 是 format 风格写法，但 `render_prompt` 用 `.replace` 替换、无法求值，会导致播报原文中直接出现这段代码文字。改为 `{weather_forecast}`，兜底文案交给调用方（`weather_forecast or "暂无"`）

## [1.0.2] - 2026-09-01

### 新增

- **提醒 Prompt 全部配置化**：早安播报、洗澡 / 睡觉 / 喝水提醒、日程提醒的 LLM 提示词模板改为可配置项（配置 `prompt_settings` 分组下的 `prompt_morning` / `prompt_bath` / `prompt_sleep` / `prompt_water` / `prompt_schedule`），支持 `{占位符}` 变量替换，无需改代码即可定制提醒语气
- 内置 `prompt_config.py` 集中存放默认模板（配置留空时使用内置默认，老用户零影响）
- 新增时间格式辅助：`_format_time_label`（把 `2026-09-01 14:30` 转成 `14:30`）、`_format_ahead_label`（把提前分钟数转成"10 分钟后开始"）

### 变更

- 日程提醒提示词**从旧版僵化模板改为自然口语新版**（15~30 字、像朋友随口一句），并新增时间解析；LLM 失败时的 fallback 文案不变
- 配置默认值留空（`""`）→ 走内置默认模板；用户填了配置则用配置模板

## [1.0.1] - 2026-08-16

### 修复

- **修复 QQ 官方平台主动推送（早安播报/习惯提醒等定时消息）显示 Markdown 源码的问题**：AstrBot 的 QQ 官方适配器 `send_by_session`（主动推送链路）不支持 `use_markdown_` 标志，只发送纯文本 content，导致 `####`/`**` 等 md 符号原样暴露给用户。现对 QQ 官方主动推送降级为 QQ 友好排版（标题转【】、去除加粗、表格转"键：值"），不再显示 md 源码
- 被动回复（对话中提问触发的回复）不受影响，仍走原生 Markdown 渲染

### 新增

- 新增 4 个主动推送降级测试（QQ 官方降级 / 被动回复保留 native / webchat strip 不受影响 / markdown 关闭时维持原文），共 33 个用例

### 变更

- QQ 官方平台收到的定时播报：从"带 `####`/`**` 符号的 md 原文"变为"QQ 友好排版的干净文本"（如 `【📅 早安播报】`）；webchat 等其他平台行为不变
