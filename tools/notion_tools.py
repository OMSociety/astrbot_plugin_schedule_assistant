"""Notion 数据库 LLM 工具：看库、查库、看待办、新建、修改。

五个工具共用同一套客户端与权限校验；所有失败都转成中文提示文本返回，
不向上抛异常，避免打断对话。
"""

from __future__ import annotations

import json

from astrbot.api import logger
from astrbot.core.agent.run_context import ContextWrapper
from astrbot.core.agent.tool import FunctionTool
from astrbot.core.astr_agent_context import AstrAgentContext
from pydantic import Field
from pydantic.dataclasses import dataclass

from ..notion_client import NotionError
from ..notion_props import NotionValueError, describe_lines, property_text
from .schedule_tools import _reject_unlisted_umo, _resolve_umo

NOTION_DISABLED = (
    "Notion 未启用：请先在插件配置的「Notion 数据库」一节填写 "
    "notion_token 与 notion_databases"
)
FALLBACK_ERROR = "操作失败，请稍后重试"
MAX_LIMIT = 100
DEFAULT_LIMIT = 20
MAX_RECENT = 50
DEFAULT_RECENT = 10


def _client_of(plugin):
    return getattr(plugin, "notion", None) if plugin is not None else None


async def _guard(tool, context) -> tuple[object | None, str]:
    """返回 (客户端, 空串) 或 (None, 拒绝理由)。"""
    umo = _resolve_umo(context, tool.default_umo).strip()
    if not umo:
        return None, "无法确定会话身份"
    rejection = _reject_unlisted_umo(tool._plugin, umo)
    if rejection:
        return None, rejection
    client = _client_of(tool._plugin)
    if client is None:
        return None, NOTION_DISABLED
    return client, ""


def _as_mapping(value, label: str):
    """接受 dict、JSON 字符串或 None。"""
    if value is None:
        return None
    if isinstance(value, dict):
        return value
    text = str(value).strip()
    if not text:
        return None
    try:
        parsed = json.loads(text)
    except ValueError as exc:
        raise NotionValueError(f"{label} 需要 JSON；解析失败：{exc}") from exc
    if not isinstance(parsed, dict):
        raise NotionValueError(f"{label} 需要 JSON 对象，收到 {type(parsed).__name__}")
    return parsed


def _title_of(page: dict, properties: dict) -> str:
    for name, schema in properties.items():
        if schema.get("type") == "title":
            return property_text(page.get("properties", {}).get(name)) or "(无标题)"
    return "(无标题)"


def _format_rows(rows, properties) -> str:
    if not rows:
        return "没有符合条件的页面。"
    lines = []
    for index, page in enumerate(rows, start=1):
        props = page.get("properties") or {}
        title = _title_of(page, properties)
        parts = []
        for name, schema in properties.items():
            if schema.get("type") == "title":
                continue
            text = property_text(props.get(name))
            if text:
                parts.append(f"{name}={text}")
        detail = "；".join(parts[:8])
        lines.append(f"{index}. {title}（id={page.get('id', '')}）{detail}")
    return "\n".join(lines)


def _attach(tool, default_umo, plugin_instance) -> None:
    tool.default_umo = default_umo
    tool._plugin = plugin_instance


@dataclass(config=dict(arbitrary_types_allowed=True))  # noqa: C408
class NotionListDatabasesTool(FunctionTool[AstrAgentContext]):
    """列出可用的 Notion 数据库及其属性结构"""

    name: str = "notion_list_databases"
    description: str = (
        "列出已配置的 Notion 数据库及其属性结构；新建或修改页面前先调用它，"
        "确认属性名与可选项；给了 query 就改为在工作区里搜索数据库，"
        "返回的 id 可直接用于其他工具。"
        "仅在插件配置的 user_umos 会话中可用。"
    )
    parameters: dict = Field(
        default_factory=lambda: {
            "type": "object",
            "properties": {
                "with_schema": {
                    "type": "boolean",
                    "description": "是否显示属性结构，默认 false",
                    "nullable": True,
                },
                "query": {
                    "type": "string",
                    "description": "搜索关键词；给了就在工作区里搜索数据库，不再看配置",
                    "nullable": True,
                },
            },
            "required": [],
        }
    )

    def __init__(self, **data):
        super().__init__(**data)
        self.default_umo = None
        self._plugin = None

    def inject(self, default_umo, plugin_instance):
        _attach(self, default_umo, plugin_instance)

    async def call(self, context: ContextWrapper[AstrAgentContext], **kwargs):
        client, rejection = await _guard(self, context)
        if client is None:
            return rejection
        try:
            query = (kwargs.get("query") or "").strip()
            if query:
                found = await client.search(query, limit=10)
                if not found:
                    return f"工作区里没有搜到与「{query}」相关的数据库；请确认库已分享给集成。"
                lines = [f"搜索「{query}」找到 {len(found)} 个结果："]
                for item in found:
                    identifier = item.get("id", "")
                    title = "、".join(
                        str(part.get("plain_text") or "")
                        for part in item.get("title") or []
                        if isinstance(part, dict)
                    )
                    lines.append(f"- {title or '(未命名)'}（id={identifier}）")
                lines.append(
                    "把上面的 id 填进 notion_databases 配置，或直接作为 database 参数使用。"
                )
                return "\n".join(lines)

            databases = await client.configured_databases()
            if not databases:
                return f"{NOTION_DISABLED}（notion_databases 为空）"
            with_schema = bool(kwargs.get("with_schema"))
            lines = [f"共 {len(databases)} 个已配置的 Notion 数据库："]
            for entry in databases:
                if entry.get("error"):
                    lines.append(
                        f"- {entry['label']}（id={entry['handle']}）读取失败：{entry['error']}"
                    )
                    continue
                lines.append(
                    f"- {entry['label']}（id={entry['database_id']}，"
                    f"data_source={','.join(entry['data_sources'])}）"
                )
                if with_schema:
                    for line in describe_lines(entry["properties"]):
                        lines.append(f"    {line}")
            return "\n".join(lines)
        except (NotionError, NotionValueError) as exc:
            return f"读取 Notion 数据库失败：{exc}"
        except Exception:
            logger.exception("Notion 列表工具失败")
            return f"读取 Notion 数据库失败，{FALLBACK_ERROR}"


@dataclass(config=dict(arbitrary_types_allowed=True))  # noqa: C408
class NotionQueryDatabaseTool(FunctionTool[AstrAgentContext]):
    """查询 Notion 数据库页面"""

    name: str = "notion_query_database"
    description: str = (
        "查询 Notion 数据库里的页面，支持过滤与排序；database 填库名或库 ID，"
        "省略则用第一个已配置的库；filter 形如 "
        '{"property": "进度", "equals": "未开始"}，多条件用 '
        '{"and": [{...}, {...}]} 或 {"or": [...]}；操作符按属性类型：文本 '
        "equals/does_not_equal/contains/does_not_contain/starts_with/ends_with，"
        "数字 greater_than/greater_than_or_equal_to/less_than/less_than_or_equal_to，"
        "日期 equals/before/after/on_or_before/on_or_after，选项 "
        "equals/does_not_equal，多选 contains/does_not_contain，勾选 equals，"
        "通用 is_empty/is_not_empty；sorts 形如 "
        '[{"property": "截止日", "direction": "ascending"}]。'
        "仅在插件配置的 user_umos 会话中可用。"
    )
    parameters: dict = Field(
        default_factory=lambda: {
            "type": "object",
            "properties": {
                "database": {
                    "type": "string",
                    "description": "库名或库 ID；省略则用第一个已配置的库",
                    "nullable": True,
                },
                "filter": {
                    "type": "object",
                    "description": "过滤条件；也可传 JSON 字符串，省略则不筛选",
                    "nullable": True,
                },
                "sorts": {
                    "type": "object",
                    "description": '排序条件，如 [{"property": "截止日"}]；也可传 JSON 字符串',
                    "nullable": True,
                },
                "limit": {
                    "type": "number",
                    "description": f"最多返回多少条，默认 {DEFAULT_LIMIT}，上限 {MAX_LIMIT}",
                    "nullable": True,
                },
            },
            "required": [],
        }
    )

    def __init__(self, **data):
        super().__init__(**data)
        self.default_umo = None
        self._plugin = None

    def inject(self, default_umo, plugin_instance):
        _attach(self, default_umo, plugin_instance)

    async def call(self, context: ContextWrapper[AstrAgentContext], **kwargs):
        client, rejection = await _guard(self, context)
        if client is None:
            return rejection
        try:
            handle = client.handle_for(kwargs.get("database") or "")
            if not handle:
                return f"{NOTION_DISABLED}（notion_databases 为空）"
            filter_spec = _as_mapping(kwargs.get("filter"), "filter")
            sorts = kwargs.get("sorts")
            if isinstance(sorts, str) and sorts.strip():
                try:
                    sorts = json.loads(sorts)
                except ValueError as exc:
                    raise NotionValueError(f"sorts 需要 JSON；解析失败：{exc}") from exc
            try:
                limit = int(str(kwargs.get("limit") or DEFAULT_LIMIT).strip())
            except ValueError:
                limit = DEFAULT_LIMIT
            limit = max(1, min(limit, MAX_LIMIT))

            info = await client.describe(handle)
            rows = await client.query(
                handle, filter=filter_spec, sorts=sorts, limit=limit
            )
            header = f"库「{info.get('title') or handle}」查询到 {len(rows)} 条"
            if not rows:
                return (
                    header
                    + "：没有符合条件的页面。可以放宽 filter，或用 notion_list_databases 查看属性名与可选项。"
                )
            return header + "：\n" + _format_rows(rows, info["properties"])
        except (NotionError, NotionValueError) as exc:
            return f"查询 Notion 失败：{exc}"
        except Exception:
            logger.exception("Notion 查询工具失败")
            return f"查询 Notion 失败，{FALLBACK_ERROR}"


@dataclass(config=dict(arbitrary_types_allowed=True))  # noqa: C408
class NotionCreatePageTool(FunctionTool[AstrAgentContext]):
    """在 Notion 数据库里新建页面"""

    name: str = "notion_create_page"
    description: str = (
        "在 Notion 数据库里新建一页，如添加一条待办；database 填库名或库 ID；"
        "properties 是属性名到值的对象，标题属性必填，形如 "
        '{"内容": "写开题报告", "截止日": "2026-03-11", "优先级": "高"}；'
        "值写法：文本给字符串，数字给数字，单选与状态给选项名，"
        "多选给「作业、论文」这样的字符串或数组，日期给 2026-03-11、"
        "2026-03-11 09:00 或 2026-03-11 ~ 2026-03-15，勾选给 true 或 false；"
        "公式、汇总、创建时间等只读属性不能写；属性名不确定时先调用 "
        "notion_list_databases(with_schema=true)。"
        "仅在插件配置的 user_umos 会话中可用。"
    )
    parameters: dict = Field(
        default_factory=lambda: {
            "type": "object",
            "properties": {
                "database": {
                    "type": "string",
                    "description": "库名或库 ID；省略则用第一个已配置的库",
                    "nullable": True,
                },
                "properties": {
                    "type": "object",
                    "description": "属性名到值的对象；也可传 JSON 字符串",
                },
            },
            "required": ["properties"],
        }
    )

    def __init__(self, **data):
        super().__init__(**data)
        self.default_umo = None
        self._plugin = None

    def inject(self, default_umo, plugin_instance):
        _attach(self, default_umo, plugin_instance)

    async def call(self, context: ContextWrapper[AstrAgentContext], **kwargs):
        client, rejection = await _guard(self, context)
        if client is None:
            return rejection
        try:
            handle = client.handle_for(kwargs.get("database") or "")
            if not handle:
                return f"{NOTION_DISABLED}（notion_databases 为空）"
            properties = _as_mapping(kwargs.get("properties"), "properties")
            if not properties:
                return '请给出要写入的属性，例如 {"内容": "写开题报告"}'
            info = await client.describe(handle)
            page = await client.create_page(handle, properties)
            title = _title_of(page, info["properties"])
            return f"已在「{info.get('title') or handle}」新建页面：{title}（id={page.get('id', '')}）"
        except (NotionError, NotionValueError) as exc:
            return f"新建页面失败：{exc}"
        except Exception:
            logger.exception("Notion 新建页面工具失败")
            return f"新建页面失败，{FALLBACK_ERROR}"


@dataclass(config=dict(arbitrary_types_allowed=True))  # noqa: C408
class NotionUpdatePageTool(FunctionTool[AstrAgentContext]):
    """修改或归档 Notion 页面"""

    name: str = "notion_update_page"
    description: str = (
        "修改 Notion 页面的属性，或归档与恢复页面；page_id 用 "
        "notion_query_database 查到；properties 写法同 notion_create_page，"
        "只给要改的属性，日期设为 null 表示清空；archive 为 true 归档（移入回收站）、"
        "false 恢复、不给则不动归档状态。"
        "仅在插件配置的 user_umos 会话中可用。"
    )
    parameters: dict = Field(
        default_factory=lambda: {
            "type": "object",
            "properties": {
                "page_id": {
                    "type": "string",
                    "description": "页面 ID",
                },
                "properties": {
                    "type": "object",
                    "description": "要修改的属性；也可传 JSON 字符串",
                    "nullable": True,
                },
                "archive": {
                    "type": "boolean",
                    "description": "true 归档（移入回收站），false 恢复，不给则不改",
                    "nullable": True,
                },
            },
            "required": ["page_id"],
        }
    )

    def __init__(self, **data):
        super().__init__(**data)
        self.default_umo = None
        self._plugin = None

    def inject(self, default_umo, plugin_instance):
        _attach(self, default_umo, plugin_instance)

    async def call(self, context: ContextWrapper[AstrAgentContext], **kwargs):
        client, rejection = await _guard(self, context)
        if client is None:
            return rejection
        try:
            page_id = str(kwargs.get("page_id") or "").strip()
            if not page_id:
                return "请提供 page_id；可以用 notion_query_database 查到"
            properties = _as_mapping(kwargs.get("properties"), "properties")
            archive = kwargs.get("archive")
            if properties is None and archive is None:
                return "没有要修改的内容：请给 properties 或 archive"
            page = await client.update_page(
                page_id,
                properties=properties,
                archive=None if archive is None else bool(archive),
            )
            changed = "、".join(properties) if properties else ""
            action = "已归档" if page.get("in_trash") else "已更新"
            detail = f"属性：{changed}" if changed else "归档状态"
            return f"{action}页面（id={page.get('id') or page_id}），{detail}"
        except (NotionError, NotionValueError) as exc:
            return f"修改页面失败：{exc}"
        except Exception:
            logger.exception("Notion 修改页面工具失败")
            return f"修改页面失败，{FALLBACK_ERROR}"


@dataclass(config=dict(arbitrary_types_allowed=True))  # noqa: C408
class NotionRecentTodosTool(FunctionTool[AstrAgentContext]):
    """列出最近的 Notion 待办"""

    name: str = "notion_recent_todos"
    description: str = (
        "列出最近的 Notion 待办，默认合并全部已配置的库、跳过已完成与已搁置、"
        "按截止日升序并附状态与页面 id；database 填库名或库 ID 可只看一个库；"
        "include_completed 为 true 时不再按状态过滤，改为按最近修改倒序列出，"
        "用于找回刚被改过状态（含误标为已完成）的那条。"
        "仅在插件配置的 user_umos 会话中可用。"
    )
    parameters: dict = Field(
        default_factory=lambda: {
            "type": "object",
            "properties": {
                "database": {
                    "type": "string",
                    "description": "库名或库 ID；省略则合并全部已配置的库",
                    "nullable": True,
                },
                "limit": {
                    "type": "number",
                    "description": (
                        f"最多返回多少条，默认 {DEFAULT_RECENT}，上限 {MAX_RECENT}"
                    ),
                    "nullable": True,
                },
                "include_completed": {
                    "type": "boolean",
                    "description": "true 时连已完成一起列出并按最近修改排序，默认 false",
                    "nullable": True,
                },
            },
            "required": [],
        }
    )

    def __init__(self, **data):
        super().__init__(**data)
        self.default_umo = None
        self._plugin = None

    def inject(self, default_umo, plugin_instance):
        _attach(self, default_umo, plugin_instance)

    async def call(self, context: ContextWrapper[AstrAgentContext], **kwargs):
        client, rejection = await _guard(self, context)
        if client is None:
            return rejection
        try:
            handle = ""
            if str(kwargs.get("database") or "").strip():
                handle = client.handle_for(kwargs.get("database"))
                if not handle:
                    return f"{NOTION_DISABLED}（notion_databases 为空）"
            try:
                limit = int(str(kwargs.get("limit") or DEFAULT_RECENT).strip())
            except ValueError:
                limit = DEFAULT_RECENT
            limit = max(1, min(limit, MAX_RECENT))
            include_completed = bool(kwargs.get("include_completed"))

            rows = await client.recent_todos(
                handle, limit=limit, include_completed=include_completed
            )
            if not rows:
                return (
                    "没有找到待办。可以用 notion_query_database 放宽条件，"
                    "或用 notion_list_databases 查看库与属性。"
                )
            order = "按最近修改倒序" if include_completed else "按截止日升序"
            lines = [f"最近 {len(rows)} 条待办（{order}）："]
            for index, row in enumerate(rows, start=1):
                parts = [
                    str(value)
                    for value in (
                        row.get("ddl") or "无截止",
                        row.get("status") or "",
                        row.get("db_name") or "",
                    )
                    if str(value)
                ]
                lines.append(
                    f"{index}. {row.get('title', '')}（{' | '.join(parts)}，"
                    f"id={row.get('page_id', '')}）"
                )
            return "\n".join(lines)
        except (NotionError, NotionValueError) as exc:
            return f"读取 Notion 待办失败：{exc}"
        except Exception:
            logger.exception("Notion 待办工具失败")
            return f"读取 Notion 待办失败，{FALLBACK_ERROR}"


def register_notion_tools(plugin_instance) -> bool:
    """注册 Notion 工具；客户端未就绪时跳过。"""
    if _client_of(plugin_instance) is None:
        logger.info("Notion 未配置，跳过 Notion 工具注册")
        return False

    targets = getattr(getattr(plugin_instance, "settings", None), "target_umos", ())
    default_umo = targets[0] if targets else None

    tools = [
        NotionListDatabasesTool(),
        NotionQueryDatabaseTool(),
        NotionRecentTodosTool(),
        NotionCreatePageTool(),
        NotionUpdatePageTool(),
    ]
    for tool in tools:
        tool.inject(default_umo, plugin_instance)

    plugin_instance.context.add_llm_tools(*tools)
    logger.info(
        "Notion 工具已注册：notion_list_databases/notion_query_database/"
        "notion_recent_todos/notion_create_page/notion_update_page"
    )
    return True
