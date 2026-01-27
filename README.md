# ads-bot-pro
插件式快速开发带持久化功能的 tg-bot，统一管理

# 需求
- up: 持久化 + 复杂功能的 bot，相似而不相同，批量生产
- down: 不需要高可用，不需要长线运营，投入资源少

# 决策
1. 单 app 统一管理 bot 实例，共用 SQLite，以 bot_id 区分，接入注入 bot-id 的 micro-service
2. micro-service 尽量复用，不批量产出，全局单例
3. 为每个 bot-instance 加入微型事件总线，进而实现 handler 插件化，支持批量产出和冲突最小化，每个 handler 单独实例化
