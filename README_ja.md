<p align="center"><a href="README.md">中文</a> · <a href="README_en.md">English</a> · <a href="README_ru.md">Русский</a> · <strong>日本語</strong></p>

<div align="center">

<h1><img src="https://raw.githubusercontent.com/OMSociety/astrbot_plugin_schedule_assistant/main/logo.png" width="192" alt="Schedule Assistant Logo"><br>Schedule Assistant スケジュールアシスタント</h1>

**あなたの頼れるスケジュール管理役** —— 朝のブリーフィング · 習慣リマインダー · LLM スケジュール管理 · Apple カレンダー双方向同期 · Notion ToDo 同期

[![Version](https://img.shields.io/github/v/tag/OMSociety/astrbot_plugin_schedule_assistant?label=version&color=blue)](https://github.com/OMSociety/astrbot_plugin_schedule_assistant/releases)
[![AstrBot](https://img.shields.io/badge/AstrBot-%E2%89%A5v4-green.svg)](https://github.com/AstrBotDevs/AstrBot)
[![License](https://img.shields.io/badge/license-MIT-orange.svg)](LICENSE)
[![Stars](https://img.shields.io/github/stars/OMSociety/astrbot_plugin_schedule_assistant)](https://github.com/OMSociety/astrbot_plugin_schedule_assistant/stargazers)
[![Issues](https://img.shields.io/github/issues/OMSociety/astrbot_plugin_schedule_assistant)](https://github.com/OMSociety/astrbot_plugin_schedule_assistant/issues)

[機能](#機能) • [動作の仕組み](#動作の仕組み) • [クイックスタート](#クイックスタート) • [設定項目](#設定項目) • [LLM ツール](#llm-ツール) • [変更履歴](CHANGELOG.md)

</div>

> 本プロジェクトは AI が執筆 · ロゴは Pixiv Pid: [130776279](https://www.pixiv.net/artworks/130776279)

---

## 機能

| 機能 | 説明 |
|------|------|
| **フレームワーク任せの配信** | リマインダー本文は AstrBot のメイン Agent が対象セッションの人格と履歴で生成し、`send_message_to_user` で送信します。プレーンテキストのみ |
| **毎日の朝ブリーフィング** | 天気 + 今後 24 時間の予定（ローカルと Apple）+ Notion ToDo を 1 通にまとめます |
| **習慣リマインダー** | 入浴・就寝・水分補給の時刻を設定できます |
| **予定リマインダー** | 予定開始の N 分前に、予定のメモを踏まえて通知します |
| **LLM スケジュール管理** | 追加・削除・一覧・変更を自然言語で依頼できます（モデルが ISO 形式に変換） |
| **Apple カレンダー双方向同期** | iCloud CalDAV の読み書き、重複排除と差分更新に対応 |
| **Notion ToDo 同期** | 朝のブリーフィングに期限カウント（残り N 日 / 今日締切 / 期限超過）を表示 |

---

## 動作の仕組み

リマインダーは AstrBot の主動 Agent 機構で配信されます。プラグインは時刻に合わせてデータとタスク説明を組み立て、フレームワークの `active job` に渡すだけです。フレームワークが対象セッションのメイン Agent を起動し、そのセッションの人格と履歴で本文を生成して `send_message_to_user` で送信します。

したがって口調はボットに設定した人格に従います。プラグイン側に別の人設設定はありません。

配信はすべてプレーンテキストです。配信に失敗した回はそのまま失われ、自動再試行や重複した追い送りは行いません。

### 朝のブリーフィング

設定した時刻に毎朝配信します。

- 現在の天気と予報
- 配信時刻から 24 時間以内のローカル予定と Apple 予定（統合・重複排除）
- Notion ToDo と期限カウント
- 終日予定はブリーフィング当日のみ集計

内蔵プロンプトは短いタスク指示です。カスタムプロンプトは内蔵テンプレート全体を置き換えます。

### 習慣リマインダー

| 習慣 | 既定時刻 | 説明 |
|------|----------|------|
| 入浴 | 22:00 | 変更可能 |
| 就寝 | 23:00 | 変更可能 |
| 水分補給 | 90 分ごと | 09:30–21:30 の範囲 |
| 予定リマインダー | N 分前 | 既定では無効 |

### Apple iCloud カレンダー双方向同期

**読み取り（Apple → ローカル）**
- 定期的に iCloud の予定をローカルへ取り込みます
- 追加・変更・削除を Apple カレンダー基準で同期します

**書き込み（ローカル → Apple）**
- ボット経由で作成した予定を指定カレンダーへ書き込みます
- イベント UID を保存し、以後の照合と重複排除に使います
- 取り込み元のカレンダーを記録し、変更と削除はそのカレンダーに戻します

**取得方法**
- 期間内の予定だけを読みます（朝のブリーフィングは 2 日、定期同期は 7 日）。1 回の同期でカレンダーごとに 1 リクエストです
- 繰り返し予定は 1 件ずつに展開し、件名とメモのカンマ・セミコロン・バックスラッシュ・改行はそのまま保持します
- 過ぎた予定は同期時に削除され、ローカルに残るのは期間内と未来の予定だけです
- WebCal の購読元は読み取り専用です。予定はローカルにだけ反映され、編集や削除は購読元へ書き戻しません

**必要な項目**
- `username` — Apple ID のメールアドレス
- `app_password` — [appleid.apple.com](https://appleid.apple.com) で発行する **App 用パスワード**（ログインパスワードではありません）
- `calendar_id` — 対象カレンダーの UUID。空なら先頭。ログの `名前 → UUID` 一覧か `.../calendars/<UUID>/` から取得できます
- `caldav_host` — CalDAV ホスト。既定は `caldav.icloud.com`。中国本土のアカウントは `caldav.icloud.com.cn`、それでも通らない場合は `pXX-caldav.icloud.com.cn` のような分割ホストを指定します

### Notion ToDo 同期

Notion の ToDo は朝のブリーフィングに期限カウント付きで表示されます。リクエストは Notion 公式 API に直接送られ、LLM にはデータベース用のツールが 5 つ公開されます。スキーマの確認、条件付きの検索、最近の ToDo の一覧、ページの作成、プロパティの変更ができます。

- **配信の範囲：** データベースごとに未完了の項目を取得し、既定では 已完成 と 已搁置 を除き、期限が今後 N 日以内または期限なしの項目だけを期限順に N 件まで出します
- **スキーマの自動判別：** ステータス・タイトル・日付の各プロパティは型と一般的な名称から特定するため、決まったプロパティ名は不要です
- **書き込み可能な型をすべて網羅：** テキスト、数値、単一選択、複数選択、ステータス、日付、チェックボックス、URL、メール、電話、ユーザー、ファイル、リレーション。数式・集計・作成日時など Notion 側が管理する読み取り専用の値は、理由を示して拒否します

---

## クイックスタート

### 1. インストール

AstrBot WebUI → プラグインマーケット → `schedule_assistant` を検索

> **ヒント：** 依存関係は `requirements.txt`（`aiohttp`、`python-dateutil`）にあります。AstrBot はプラグイン読み込み時に不足分を確認して導入します。

### 2. セッション一覧を設定

通知を受け取り、スケジュールツールを利用できるセッション（私信またはグループ）で `/sid` を送り、返ってきた UMO を控えます。次に WebUI のプラグイン設定 → **基本設定** → `user_umos` に 1 行ずつ入力します。

```
qq:FriendMessage:123456789
qq:GroupMessage:987654321
```

`platform:message_type:session`（UMO 形式）。形式が不正な項目は起動時に 1 回警告してスキップします。

`user_umos` は、LLM のスケジュールツールを利用できるセッションも決めます。一覧にあるセッションでは予定の作成・閲覧・変更・削除ができ、一覧にないセッションからの呼び出しは「利用できません」の案内を返し、何も書き込みません。

グループは独立したユーザーとして扱われ、メンバーは 1 つの予定リストを共有します。おはよう・入浴・就寝・水分の配信もグループへ送られるため、メンバーが承知していることを確認してください。グループが `user_umos` にある場合、リマインダーとツールもグループ全体に作用します。

### 3. 任意：Notion

1. [notion.so/developers](https://www.notion.so/developers) の **個人アクセストークン** で新規作成し、機能の **Notion API** を選んでトークン（`ntn_` で始まる）をコピー。開発者ツールが空の場合は先に **設定 → 開発者** で開発者機能を有効にしてください
2. **外部サービス** の `notion_token` に入力し、`notion_databases` にデータベースを 1 行ずつ記入：

```
事務:1a2b3c4d5e6f70819aabbccddeeff001
読書:2b3c4d5e6f70819aabbccddeeff00102
```

名称は省略でき、ID だけでも構いません。ID はデータベース URL に含まれる 32 桁の 16 進文字列で、ハイフン付きでもビュー付きの URL でも認識します。

> **注意：** トークンは `api.notion.com` にのみ使われ、リクエストヘッダーには `Notion-Version: 2026-03-11` が付きます。プラグインが読み書きするのは `notion_databases` に並べたデータベースだけです。

---

## 設定項目

### 基本設定

| 項目 | 型 | 既定値 | 説明 |
|------|----|--------|------|
| `user_umos` | list | `[]` | 配信先かつスケジュールツールを利用できるセッションの UMO 一覧。1 行に 1 件の `platform:message_type:session` |

### 予定リマインダー

| 項目 | 型 | 既定値 | 説明 |
|------|----|--------|------|
| `enable_schedule_reminder` | bool | `false` | 予定リマインダーの有効化 |
| `schedule_reminder_minutes` | int | `10` | 何分前に通知するか。終日予定は対象外 |

### 習慣リマインダー

| 項目 | 型 | 既定値 | 説明 |
|------|----|--------|------|
| `enable_morning_report` | bool | `true` | 朝ブリーフィングの有効化 |
| `morning_report_time` | string | `09:00` | 配信時刻（HH:MM） |
| `enable_bath_reminder` | bool | `true` | 入浴リマインダー |
| `bath_time` | string | `22:00` | 入浴時刻 |
| `enable_sleep_reminder` | bool | `true` | 就寝リマインダー |
| `sleep_time` | string | `23:00` | 就寝時刻 |
| `enable_water_reminder` | bool | `true` | 水分補給リマインダー |
| `water_interval` | int | `90` | 間隔（分） |
| `water_start_time` | string | `09:30` | 開始時刻 |
| `water_end_time` | string | `21:30` | 終了時刻 |

### カレンダー同期

| 項目 | 型 | 既定値 | 説明 |
|------|----|--------|------|
| `enable_apple_calendar_sync` | bool | `false` | 双方向同期の有効化 |
| `apple_calendar_sync_interval` | int | `30` | 同期間隔（分） |
| `apple_calendar.username` | string | - | Apple ID のメールアドレス |
| `apple_calendar.app_password` | string | - | App 用パスワード |
| `apple_calendar.caldav_host` | string | - | CalDAV ホスト |
| `apple_calendar.calendar_id` | string | - | 対象カレンダーの UUID |
| `webcal_urls` | list | `[]` | WebCal 購読 URL |

> **WebCal の安全性：** `webcal_urls` は公開 `https://` のみ受け付けます（`webcal://` は変換）。SSRF 対策として `localhost`、プライベート網、クラウドメタデータ（`169.254.169.254`）は拒否します。

### 外部サービス

| 項目 | 型 | 既定値 | 説明 |
|------|----|--------|------|
| `notion_token` | string | `""` | Notion 個人アクセストークン（Notion に必要） |
| `notion_databases` | list | `[]` | 読み書きするデータベース。1 行に `名称:データベースID`、例：`["事務:xxx", "読書:yyy"]` |
| `notion_ignored_statuses` | list | `["已完成", "已搁置"]` | 配信で飛ばすステータス名。空欄ならステータスグループだけで絞り込み |
| `notion_due_horizon_days` | int | `7` | 配信する期限の範囲（日）。期限切れを含む。`0` で期限を問いません |
| `notion_max_todos` | int | `5` | 朝のブリーフィングに出す ToDo の最大件数 |
| `weather_api_key` | string | `""` | Seniverse API Key |
| `weather_city` | string | `Beijing` | 天気の都市 |

### リマインダーのプロンプト

| 項目 | 型 | 既定値 | 説明 |
|------|----|--------|------|
| `prompt_morning` | text | `""` | 朝のプロンプト。プレースホルダー：`{date} {weekday} {weather_current} {weather_forecast} {agenda} {notion_todos}` |
| `prompt_bath` | text | `""` | 入浴。`{current_time}` |
| `prompt_sleep` | text | `""` | 就寝。`{current_time}` |
| `prompt_water` | text | `""` | 水分補給。`{current_time}` |
| `prompt_schedule` | text | `""` | 予定。`{item_title} {time_label} {ahead_label} {item_context}` |

> 空欄なら内蔵プロンプト（データ部・執筆要件・出力要件）を使います。入力した場合はすべて置き換わり、プラグインは追加の制約を付けません。配信はプレーンテキストなので、「本文のみ、システムに触れない」などの指示は自分で書いてください。

### 設定例

```json
{
  "basic_settings": {
    "user_umos": ["qq:FriendMessage:123456789", "qq:GroupMessage:987654321"]
  },
  "schedule_reminder_settings": {
    "enable_schedule_reminder": false,
    "schedule_reminder_minutes": 10
  },
  "habit_reminder_settings": {
    "enable_morning_report": true,
    "morning_report_time": "09:00",
    "enable_bath_reminder": true,
    "bath_time": "22:00",
    "enable_sleep_reminder": true,
    "sleep_time": "23:00",
    "enable_water_reminder": true,
    "water_interval": 90,
    "water_start_time": "09:30",
    "water_end_time": "21:30"
  },
  "calendar_sync_settings": {
    "enable_apple_calendar_sync": false,
    "apple_calendar_sync_interval": 30,
    "apple_calendar": {
      "username": "",
      "app_password": "",
      "caldav_host": "",
      "calendar_id": ""
    },
    "webcal_urls": []
  },
  "external_services_settings": {
    "notion_token": "",
    "notion_databases": [],
    "notion_ignored_statuses": ["已完成", "已搁置"],
    "notion_due_horizon_days": 7,
    "notion_max_todos": 5,
    "weather_api_key": "",
    "weather_city": "Beijing"
  },
  "prompt_settings": {
    "prompt_morning": "",
    "prompt_bath": "",
    "prompt_sleep": "",
    "prompt_water": "",
    "prompt_schedule": ""
  }
}
```

---

## LLM ツール

プラグインは 9 つの LLM ツールを登録します。予定用が 4 つ、Notion データベース用が 5 つです（Notion 未設定なら Notion 側は登録しません）。呼び出しはモデルが判断するので、自然言語で依頼するだけです。

> **時刻の書き方：** ISO 8601。時刻ありは `2026-09-10 14:30`、終日は `2026-09-10` に `all_day=true` を指定します。開始時刻は現在より前にできず、年は 2100 年を超えられません。
>
> **利用範囲：** ツールは `user_umos` に登録したセッションでのみ利用できます。それ以外のセッションからの呼び出しは「利用できません」の案内を返し、予定にも Notion にも書き込みません。

```
ユーザー: 明日9時に会議を追加して
-> create_schedule(title="会議", start="2026-09-11 09:00")
   予定「会議」を作成しました。時刻：09-11 09:00 ✅

ユーザー: 明日9時から11時まで会議
-> create_schedule(title="会議", start="2026-09-11 09:00", end="2026-09-11 11:00")
   予定「会議」を作成しました。時刻：09-11 09:00-11:00 ✅

ユーザー: 明後日は終日オフサイト
-> create_schedule(title="オフサイト", start="2026-09-12", all_day=true)
   予定「オフサイト」を作成しました。時刻：09-12 終日 ✅

ユーザー: 15時の会議を16時に変更して
-> update_schedule(title_keyword="会議", new_start="2026-09-11 16:00")
   予定を変更しました：時刻は09-11 16:00 ✅

ユーザー: 今週の予定は
-> list_schedules(days=7)
   📋 今後7日間の予定（3 件）：

   ━━━ 08-17 月 ━━━
     ⏰ 09:00 │ 会議

ユーザー: 明日の読書会を削除して
-> delete_schedule(title_keyword="読書会")
   予定「読書会」を削除しました ✅

ユーザー: 最近の ToDo を見せて
-> notion_recent_todos(limit=5)
   最近 5 条待办（按截止日升序）：
   1. 交开题报告（2026-09-12 | 未开始 | 事务，id=...）

ユーザー: 金曜に提出する課題を ToDo に入れて
-> notion_create_page(database="事務", properties={"内容": "交开题报告", "截止日": "2026-09-12"})
   「事務」にページを作成しました：交开题报告（id=...）✅
```

### create_schedule

| 引数 | 型 | 説明 |
|------|----|------|
| `title` | string | **必須**、予定のタイトル |
| `start` | string | **必須**、ISO 8601 の開始時刻（`2026-09-10 14:30`）。終日は日付 `2026-09-10` でも可 |
| `end` | string? | 任意、ISO 8601 の終了時刻。省略時は単一時刻（Apple は 1 時間） |
| `all_day` | bool? | 終日の予定かどうか |
| `description` | string? | メモ |

### delete_schedule

| 引数 | 型 | 説明 |
|------|----|------|
| `schedule_id` | string? | 予定 ID（完全一致） |
| `title_keyword` | string? | タイトル語（部分一致） |

### list_schedules

| 引数 | 型 | 説明 |
|------|----|------|
| `days` | int? | 何日先までか。既定 7 |

### update_schedule

| 引数 | 型 | 説明 |
|------|----|------|
| `schedule_id` | string? | 予定 ID（完全一致） |
| `title_keyword` | string? | タイトル語（部分一致） |
| `new_title` | string? | 新しいタイトル |
| `new_start` | string? | 新しい開始時刻（ISO 8601） |
| `new_end` | string? | 新しい終了時刻（ISO 8601）。`new_start` と併用 |
| `new_all_day` | bool? | 終日に変更するか |
| `new_description` | string? | 新しいメモ |

### notion_list_databases
設定済みの Notion データベースを一覧します。`query` を渡すとワークスペース内を検索します。

| 引数 | 型 | 説明 |
|------|----|------|
| `with_schema` | bool? | プロパティの構造（名前・型・選択肢）を付けるか |
| `query` | string? | 検索語。指定するとワークスペース内のデータベースを検索します |

### notion_query_database
条件と並び順を指定してページを検索します。

| 引数 | 型 | 説明 |
|------|----|------|
| `database` | string? | データベース名または ID。省略時は設定の先頭 |
| `filter` | object? | 例：`{"property": "进度", "equals": "未开始"}`。複数条件は `{"and": [...]}` または `{"or": [...]}`。演算子は型ごとに、テキスト `equals` `does_not_equal` `contains` `does_not_contain` `starts_with` `ends_with`、数値 `greater_than` `greater_than_or_equal_to` `less_than` `less_than_or_equal_to`、日付 `equals` `before` `after` `on_or_before` `on_or_after`、選択肢 `equals` `does_not_equal`、複数選択 `contains` `does_not_contain`、チェックボックス `equals`、共通 `is_empty` `is_not_empty` |
| `sorts` | object? | 例：`[{"property": "截止日", "direction": "ascending"}]` |
| `limit` | int? | 最大件数。既定 20、上限 100 |

### notion_recent_todos
最近の ToDo を一覧します。既定では設定済みの全データベースをまとめ、完了と保留を除き、期限の昇順で状態とページ ID を添えて返します。

| 引数 | 型 | 説明 |
|------|----|------|
| `database` | string? | データベース名または ID。省略時は設定済みの全データベースをまとめる |
| `limit` | int? | 返す件数。既定は 10、上限は 50 |
| `include_completed` | bool? | `true` なら状態で絞らず、最終更新の降順で返す（完了も含む）。直前に状態を変えた 1 件を探すときに使う |

### notion_create_page
ページを作成します。`properties` はプロパティ名と値の対応で、タイトルのプロパティが必須です。

| 引数 | 型 | 説明 |
|------|----|------|
| `database` | string? | データベース名または ID。省略時は設定の先頭 |
| `properties` | object | テキストは文字列、数値は数値、単一選択とステータスは選択肢名、複数選択は「作業、論文」のような文字列か配列、日付は `2026-03-11`、`2026-03-11 09:00`、`2026-03-11 ~ 2026-03-15`、チェックボックスは `true` か `false` |

### notion_update_page
プロパティの変更、ページのアーカイブと復元を行います。

| 引数 | 型 | 説明 |
|------|----|------|
| `page_id` | string | **必須**、`notion_query_database` が返すページの `id` |
| `properties` | object? | 変更するプロパティだけ。日付に `null` を渡すと消去します |
| `archive` | bool? | `true` でゴミ箱へ、`false` で復元、省略時はそのまま |

## 変更履歴

> **[変更履歴を見る →](CHANGELOG.md)**

## サポート

役に立ったら Star をお願いします。Issue と Pull Request も歓迎です。

- [AstrBot](https://github.com/AstrBotDevs/AstrBot)
- ロゴは Pixiv Pid: [130776279](https://www.pixiv.net/artworks/130776279)

## ライセンス

MIT License。

[@OMSociety](https://github.com/OMSociety)
