# 文档目录

第一次使用从 [iBox 首页](../README.md) 开始。

| 要了解什么 | 看哪里 |
| --- | --- |
| 操作、术语、产物位置和卸载 | [使用说明](guide.md) |
| 命令查阅与自定义卡片 | [命令卡](command-cards.md) |
| 源码结构、测试和构建 | [开发指南](development.md) |
| iBox 与数字文明怎么分工 | [仓库分工](repository-roles.md) |
| 眼下在做什么 | [NOW](../NOW.md) |

后续产品与阶段候选见[终端伴侣规划](ideas/cli-companion-plan.md)，[命令足迹](ideas/agent-command-trace.md)保存 Agent 记录的专项设计。后续扩展范围仍待确认，独立评测与接入原型见下方。

[R1 白话检索评测](research/2026-11-25-semantic-pilot.md)记录已授权的评测任务、运行环境与实际证据，区别于产品功能的实现状态。

[R2 Codex 接入原型](research/2026-11-25-codex-trace-prototype.md)记录按对话归档、终端实时查看和项目采集配置的验证；[原型体验](../integrations/codex/README.md)不依赖正式菜单升级。模拟测试已通过；老李已回复在客户端信任，本轮尚未收到真实事件，需重载会话后实测。

[命令记录有什么用](research/2026-11-25-command-trace-value-and-survival.md)保存逐条解释、任务回顾、业界能力对照与生存项目的采用建议；这些设计尚未实现。

## 工程记录

[当前源码说明](03-learning/milestone-M2.3-source-guide.md) 介绍工具导航、保存路径和文件检查窗。[根系探测器源码讲解](03-learning/root-probe/index.html)（HTML，用浏览器打开）逐段讲解软件在 Windows 里扎根的十七种位置、认亲算法和清理顺序。文件夹名 `03-learning` 在这里表示随代码交付的工程拆解。

以下文档按阶段保存历史。各阶段当时的界面、版本及待验收项见对应正文，当前操作以使用说明为准。

| 阶段 | 进度与验收 | 源码拆解 |
| --- | --- | --- |
| M2 端口查询 | [阶段记录](02-progress/milestone-M2-local-diagnostics.md) | [拆解](03-learning/milestone-M2-source-guide.md) |
| M2.1 新手首页 | [阶段记录](02-progress/milestone-M2.1-guided-home.md) | [拆解](03-learning/milestone-M2.1-source-guide.md) |
| M2.2 三工具接入 | [阶段记录](02-progress/milestone-M2.2-toolbox.md) | [拆解](03-learning/milestone-M2.2-source-guide.md) |
| M2.3 本机体验修订 | [阶段记录](02-progress/milestone-M2.3-diy-feedback.md) | [拆解](03-learning/milestone-M2.3-source-guide.md) |
