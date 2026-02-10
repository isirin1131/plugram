# Plugram

A plugin-based Telegram bot framework built on aiogram3. Manage multiple bots from one codebase with modular plugins, event-driven communication, i18n support, and YAML-driven configuration.

## Features

- **Multi-bot management** — Run multiple Telegram bot instances from a single application, each with its own plugin combination
- **Plugin architecture** — Mix and match reusable plugins (ad creation, referral tracking, FAQ, etc.) per bot via YAML config
- **Event bus** — Loose coupling between plugins through per-bot event systems
- **Service layer** — Shared, singleton business logic with bot-level data isolation
- **i18n** — Built-in internationalization via aiogram's `SimpleI18nMiddleware`
- **SQLite persistence** — Lightweight storage with Alembic migrations and Snowflake ID generation
- **Scene-based flows** — Multi-step conversation wizards using aiogram's Scene framework

# 开发须知

## 本地运行

```bash
# 1. 克隆 & 安装依赖
git clone <repo-url> && cd plugram
uv sync

# 2. 配置 bot
cp bots.yaml.example bots.yaml
# 编辑 bots.yaml，填入你的 bot token

# 3. 编译 i18n 翻译文件
uv run pybabel compile -d locales -D messages

# 4. 数据库迁移
uv run alembic upgrade head

# 5. 启动
uv run python main.py
```

> **注意**: `.po` 文件（翻译源文件）已提交到 git，`.pot` 和 `.mo` 是构建产物，需本地生成。
> 详见 [docs/i18n_usage.md](docs/i18n_usage.md)。

## 架构

```
┌─────────────────────────────────────────────────────┐
│                     BotManager                      │
│                                                     │
│  ┌─────────────┐  ┌─────────────┐  ┌────────────┐  │
│  │  Bot-A (dp) │  │  Bot-B (dp) │  │  Bot-N ... │  │
│  │  ┌────────┐ │  │  ┌────────┐ │  │            │  │
│  │  │EventBus│ │  │  │EventBus│ │  │            │  │
│  │  └────────┘ │  │  └────────┘ │  │            │  │
│  │  ┌────────┐ │  │  ┌────────┐ │  │            │  │
│  │  │Plugin-1│ │  │  │Plugin-1│ │  │  各自独立   │  │
│  │  │Plugin-2│ │  │  │Plugin-3│ │  │  实例化     │  │
│  │  └────────┘ │  │  └────────┘ │  │            │  │
│  └──────┬──────┘  └──────┬──────┘  └─────┬──────┘  │
│         │                │               │          │
│         ▼                ▼               ▼          │
│  ┌─────────────────────────────────────────────┐    │
│  │           Micro-Services (全局单例)           │    │
│  │                                             │    │
│  │  UserService · WalletService · AdService    │    │
│  │  所有方法接收 bot_id 参数，按 bot 隔离数据     │    │
│  └──────────────────────┬──────────────────────┘    │
│                         │                           │
│  ┌──────────────────────▼──────────────────────┐    │
│  │          Core (middleware · DB · config)     │    │
│  │  SQLite (shared, bot_id 分区) · Snowflake   │    │
│  └─────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────┘
```

## 三层职责

| 层 | 生命周期 | 产出方式 | 职责 |
|---|---|---|---|
| **Plugin** | per-bot 实例 | 批量产出，按 bot 组合 | handler 路由，用户交互，调用 service |
| **Micro-service** | 全局单例 | 复用，不批量 | 业务逻辑，数据操作，跨插件共享 |
| **Core** | 进程级 | 框架代码 | DB session、middleware 注入、EventBus、BotManager |

## Micro-service 设计

### 原则
- **全局单例**: 一个 service 类只实例化一次，所有 bot 共享同一实例
- **bot_id 隔离**: 所有方法签名必须接收 `bot_id`，数据层面按 bot 隔离
- **无状态**: service 不持有 per-bot 状态，状态全部在 DB 中
- **session 透传**: 从 middleware 注入的 `AsyncSession` 透传到 service，事务边界在 middleware 层

### 使用方式
service 是模块级单例，直接 import 使用（同 `snowflake.generate_id` 模式）。
只有 per-request 变化的东西（`session`, `bot_id`, `event_bus`）才通过 middleware 注入:

```
Middleware 注入 session, bot_id, event_bus  (per-request)
         │
         ▼
Plugin handler(message, session, bot_id)
         │  直接 import
         │  from app.services.user import user_service
         ▼
user_service.get_or_create(session, bot_id, tg_id)
```

### 目录结构

```
app/
├── core/               # 框架层
│   ├── event_bus.py
│   ├── loader.py       # BotManager, plugin loading
│   └── middleware.py    # session, bot_id, event_bus 注入
├── services/           # micro-service 层 (模块级单例, 直接 import)
│   ├── __init__.py
│   ├── user.py         # UserService
│   └── wallet.py       # WalletService ...
├── plugins/            # 插件层 (per-bot 实例)
│   ├── base.py         # Plugin 基类
│   ├── start.py
│   └── ...
├── models/             # SQLAlchemy models
├── utils/
├── config.py
└── database.py
```

### Service 示例

```python
# app/services/user.py
class UserService:
    """全局单例，所有方法接收 session + bot_id。"""

    async def get_or_create(self, session: AsyncSession, bot_id: str, tg_id: int, **kw) -> User:
        ...

    async def get_by_tg_id(self, session: AsyncSession, bot_id: str, tg_id: int) -> User | None:
        ...

user_service = UserService()  # 模块级单例
```

### Plugin 消费 Service

```python
from app.services.user import user_service

class StartPlugin(Plugin):
    async def cmd_start(self, message: Message, session: AsyncSession, bot_id: str) -> None:
        user = await user_service.get_or_create(session, bot_id, message.from_user.id)
        await message.answer(f"Hello {user.username}!")
```

## 边界原则

- Plugin 是 Telegram 适配层，尽量薄，只做参数解析和消息回复。业务逻辑全部下沉到 Service。
- Plugin → Service: 直接 import（硬依赖，确定性调用）
- Service → Service: 直接 import（同上）
- Plugin → Plugin: 通过 EventBus（松耦合，可选依赖）

## EventBus 的定位

引入 Service 层后，大部分跨模块通信通过直接 import Service 解决。EventBus 只解决一个问题:
**不同 bot 的插件组合不同时，可选插件之间的松耦合。**

```
Bot-A: [start, referral]    ← referral 需要在用户创建时检查邀请码
Bot-B: [start]              ← 没有 referral
```

StartPlugin 不应该知道 ReferralPlugin 是否存在:

```python
# start.py — 不 import referral，只 emit
user = await user_service.get_or_create(session, bot_id, tg_id)
await event_bus.emit("user_created", session=session, bot_id=bot_id, user=user)

# referral.py — 只有配了该插件的 bot 才会响应
def setup(self, event_bus):
    event_bus.on("user_created", self.check_referral)
```

**判断标准**: 如果调用方确定对方一定存在，直接 import Service；如果对方是否存在取决于 bots.yaml 的插件组合，走 EventBus。

## aiogram utils 优先级

| 工具 | 优先级 | 理由 |
|---|---|---|
| **i18n** | P0 ✅ | `SimpleI18nMiddleware`，用 tg 用户语言 |
| **Deep Linking** | P0 ✅ | `CommandObject.args` 提取 payload，`create_start_link()` 生成链接，不加封装 |
| **Formatting** | P1 ✅ | 直接用 `aiogram.utils.formatting`（`Bold`, `as_list`, `as_key_value` 等），不加封装 |
| **Keyboard builder** | P0 | 广告 bot 必然有交互按钮 |
| **Callback answer** | P0 | 用了 inline keyboard 就必须处理 callback |
| **Scenes** | P0 ✅ | `SceneRegistry` + `SimpleEventIsolation`，多步对话流（创建广告、入门引导、支付） |
| **Media group builder** | P1 | 批量发图/视频，广告投放常见场景 |
| **Chat action sender** | P2 | "正在输入..." 指示器，锦上添花 |
| **WebApp** | 不用 | Mini App 太重，与"投入资源少"矛盾 |
| **Serialization** | 不用 | 内部序列化，直接用的场景极少 |
