"""日程助手插件：生命周期与依赖组装。"""

from __future__ import annotations

import contextlib
from typing import Any

from astrbot.api.star import Context, Star

from .apple_calendar import AppleCalendar
from .briefing import MorningBriefing
from .calendar_sync import CalendarSync
from .notion_client import NotionClient
from .schedule_store import ScheduleStore
from .scheduling import Scheduling
from .settings import load_settings, parse_notion_databases
from .tools.notion_tools import register_notion_tools
from .tools.schedule_tools import register_schedule_tools
from .weather import WeatherService


class ScheduleAssistant(Star):
    def __init__(self, context: Context, config: dict[str, Any] | None = None):
        super().__init__(context, config)
        self.config = config or {}
        self.settings = load_settings(self.config)
        self.store = ScheduleStore(self)
        self.weather: WeatherService | None = None
        self.notion: NotionClient | None = None
        self.apple: AppleCalendar | None = None
        self.briefing: MorningBriefing | None = None
        self.scheduling: Scheduling | None = None

    async def initialize(self) -> None:
        self.settings = load_settings(self.config, self.context.get_config())
        self.weather = WeatherService(
            self.settings.weather_api_key, self.settings.weather_city
        )
        self.notion = self._build_notion()
        self.apple = self._build_apple()
        self.briefing = MorningBriefing(
            self.store, self.weather, self.notion, self.apple, self.settings
        )
        calendar_sync = (
            CalendarSync(self.apple, self.store, self.settings)
            if self.apple is not None
            else None
        )
        self.scheduling = Scheduling(
            self, self.store, self.settings, self.briefing, calendar_sync
        )
        register_schedule_tools(self)
        register_notion_tools(self)
        await self.scheduling.start()
        await self._log_calendars()

    async def terminate(self) -> None:
        if self.scheduling is not None:
            await self.scheduling.stop()
            self.scheduling = None
        if self.notion is not None:
            with contextlib.suppress(Exception):
                await self.notion.close()
            self.notion = None
        if self.apple is not None:
            with contextlib.suppress(Exception):
                await self.apple.close()
            self.apple = None

    # ---------------------------------------------------------------- 依赖构造

    def _build_notion(self) -> NotionClient | None:
        if not self.settings.notion_token:
            return None
        databases = parse_notion_databases(self.settings.notion_databases)
        if not databases:
            self.logger.warning(
                "Notion API Key 已填写，但 notion_databases 为空，已跳过 Notion"
            )
            return None
        return NotionClient(
            self.settings.notion_token,
            databases,
            timezone=self.settings.timezone,
            ignored_statuses=list(self.settings.notion_ignored_statuses),
            due_horizon_days=self.settings.notion_due_horizon_days,
        )

    def _build_apple(self) -> AppleCalendar | None:
        if not self.settings.enable_apple_calendar_sync:
            return None
        has_account = bool(
            self.settings.apple_username and self.settings.apple_app_password
        )
        if not has_account and not self.settings.webcal_urls:
            self.logger.warning(
                "Apple 日历同步已开启，但既没有账号凭据也没有 webcal 地址，已跳过"
            )
            return None
        return AppleCalendar(
            username=self.settings.apple_username or None,
            app_password=self.settings.apple_app_password or None,
            webcal_urls=list(self.settings.webcal_urls) or None,
            calendar_id=self.settings.apple_calendar_id or None,
            caldav_host=self.settings.apple_caldav_host or None,
            timezone=self.settings.timezone,
            logger=self.logger,
        )

    async def _log_calendars(self) -> None:
        """把可用日历与 ID 打进日志，方便用户填 calendar_id。"""
        apple = getattr(self, "apple", None)
        if apple is None:
            return
        calendars = await apple.list_calendars()
        if not calendars:
            return
        lines = [
            f"  {item['name']} → {item['id']}"
            + ("" if item["writable"] else "（只读）")
            for item in calendars
        ]
        self.logger.info(
            "Apple 可用日历（calendar_id 可填下列 ID）:\n" + "\n".join(lines)
        )
