# NOW

## 我们在哪

- 当前阶段为 [M2.3｜本机 DIY 反馈](docs/02-progress/milestone-M2.3-diy-feedback.md)，状态 `Review`。本机安装版与便携版为 **0.3.11**。

## 正在做什么

- 当前任务：[全部只读查询与双击入口](docs/02-progress/milestone-M2.3-diy-feedback.md#2026-11-29-全部只读查询与双击入口)和[文件属性解释小窗](docs/02-progress/milestone-M2.3-diy-feedback.md#2026-11-29-文件属性解释小窗)已完成本机验收，等待老李体验。33 项只读操作共用完整命令与真实结果，文件窗逐项解释 15 项常见属性；55 项产品回归和便携入口检查通过，详细证据及限制见阶段正文。
- [R3 后续修正](docs/research/2026-11-29-ai-intent-pilot.md#后续修正离线验证完成真实复测待确认)已完成提示、任务标记和讲解范围的修正，17 项离线检查通过，第二轮 20 条人工样本与请求已准备好；模型效果尚未复测。第一轮 20/20 次额度已用完，原始证据保留。生成式 AI 尚未接入安装版。
- 搜索首名不再自动记为正确说法，既有记录保留；明确的内置任务不使用旧的错误关联，搜索候选也不会直接执行。更广泛白话理解仍按 R3 验证，本轮模型调用为 0。
- 仓库分工与旧工具归档已整理，验证见[本阶段记录](docs/02-progress/milestone-M2.3-diy-feedback.md#2026-11-25-仓库整理)。
- 0.3.11 的源码、说明、测试及 AI 评测材料已推送为 [`8322230`](https://github.com/OGGIoao/ibox/commit/8322230d15b1f25cc8c5bd9a8520e6a3b8cbd3b3)，Windows、macOS 与 Ubuntu 线上 CI 全部通过，见[本次同步记录](docs/02-progress/milestone-M2.3-diy-feedback.md#2026-11-29-0311-源码同步)。便携 ZIP 仍是本机验收产物，尚未公开发布二进制。
- 当前讨论见[终端伴侣规划](docs/ideas/cli-companion-plan.md)，补充统一任务卡、白话语义检索、参数交互、Windows 优先及学生实验场景；[命令足迹](docs/ideas/agent-command-trace.md)继续作为后续候选。范围与顺序待确认，当前阶段仍为 M2.3 Review。
- [公开体验顺序已确认](docs/ideas/cli-companion-plan.md#2026-11-29-公开定位与启动门槛顺序已确认)：先降低打开门槛，再观察新人，最后决定整个产品是否需要窗口入口。便携包已提供；文件属性窗复用现有 WinForms，未引入新窗口框架。
- 已授权的 [R1 检索评测](docs/research/2026-11-25-semantic-pilot.md)已完成基础、语义空闲、受控 CPU 训练并发及服务失联测量，GPU 训练未覆盖；静默基础检索与否定误推仍待修正。便携环境保留在 E 盘，评测服务已停止。
- [R2 Codex 原型](docs/research/2026-11-25-codex-trace-prototype.md)已通过模拟验证。2026-11-29 复查：数字文明项目配置仍在，真实事件仍为 0，需定位客户端加载与事件触发问题。老李此前已回复在客户端审阅信任；不重复申请安装或信任。[体验入口](integrations/codex/README.md)与正式 iBox 菜单独立。
- 最新[用途调研](docs/research/2026-11-25-command-trace-value-and-survival.md)已补[五步回放完整示例](docs/research/2026-11-25-command-trace-value-and-survival.md#完整示例这次为什么没做出木镐)：用大白话连接参考启动步骤与已有游戏结果，区分数据来源。示例待审阅，实际接入仍未实施，不改变当前阶段边界。

## 为什么做

- 让新手从同一个入口找到能解决手头问题的本机工具，并看到可核对的结果。

## 下一步是什么

- 退出旧 iBox 后重新输入 `ibox`；也可从 `build/portable-0.3.11-delivery/` 解压便携 ZIP，双击 `iBox.cmd`。首页应显示 0.3.11；先问“这台电脑的参数是什么”，再从地图选分类连续体验。`/file` 选文件后，点选属性看解释，操作见[使用说明](docs/guide.md)。
- 获得新一批调用额度后，按 R3 已准备的原失败、新说法、固定前文追问及讲解样本真实复测；据实测再收拢正式 AI 查询流程的最小实现边界。当前只完成离线验证，没有新增付费请求。
- 老李继续 [本机 DIY](docs/02-progress/milestone-M2.2-toolbox.md#推广前的本机-diy)，随后让从未用过终端的人自行打开、完成一次查询并读出结果。该人工验收尚未完成，不将技术检查当作新人试用；源码理解见 [M2.3 拆解](docs/03-learning/milestone-M2.3-source-guide.md)。
- R2：定位真实事件为何没有进入已配置目录，再用只读命令和受控失败核对；未通过前不宣称已连接。[后续小版本计划草案](docs/ideas/agent-command-trace.md#2026-11-29-下一步计划草案)待边界确认，未进入实现。
