# R2｜Codex 命令足迹接入原型

2026-11-25，老李选择先看 Codex。R2 状态为 `Verification`：独立原型模拟验证通过，数字文明项目配置已写入，老李回复已在客户端审阅信任；当前活动轮次的一条真实命令尚未收到事件，接入未验收。当前产品阶段仍是 M2.3 Review。

| Boundary Gate | 本轮范围 |
| --- | --- |
| Goal | 验证 Codex 的终端调用事件可以按对话隔离、配对并生成可回看的事实摘要。 |
| Non-Goal | Claude Code、MCP 服务、生成模型总结、云端记录、完整工具链分析、安装全局采集或启动新的 Agent。 |
| Deliverables | 标准库接收脚本、终端浏览／实时刷新、两段对话的模拟验证、接入配置与体验说明。 |
| Technical Boundary | 独立目录中的试验入口与事件文件，不修改 iBox 正式 CLI 或 Codex 全局配置；只在老李选定的数字文明项目添加配置，记录存 E 盘；协议核对本机 CLI 与桌面内置版本。 |
| Exit Criteria | 两对话含相同调用编号仍不串记录；乱序、重复、缺失结束或退出码保持准确状态；输入与输出有界；终端实际查看通过；配置可审阅；明确模拟通过与真实接入未验证的区别。 |

## 依据与边界

已读取本机命令帮助与功能列表，Hooks 为 stable 且启用。本轮核对官方 tag `rust-v0.146.0`，commit 为 `be449751a978f02e5bbba886999662956c7f38f5`。

随后核对运行中的桌面程序路径，其内置二进制 `--version` 为 `0.171.0-alpha.13`，与 PATH 中的 CLI 不同。已再查该 tag 的 [PreToolUse](https://github.com/openai/codex/blob/rust-v0.171.0-alpha.13/codex-rs/hooks/schema/generated/pre-tool-use.command.input.schema.json)、[PostToolUse](https://github.com/openai/codex/blob/rust-v0.171.0-alpha.13/codex-rs/hooks/schema/generated/post-tool-use.command.input.schema.json)、SessionStart、Stop、SessionEnd schema 及 [Windows 运行器](https://github.com/openai/codex/blob/rust-v0.171.0-alpha.13/codex-rs/hooks/src/engine/command_runner.rs)。本原型依赖的字段与引号方式兼容；额外的 agent 字段不采集，SessionStart 新增的 fork 值按普通来源保存。

- [PreToolUse schema](https://github.com/openai/codex/blob/rust-v0.146.0/codex-rs/hooks/schema/generated/pre-tool-use.command.input.schema.json)与[PostToolUse schema](https://github.com/openai/codex/blob/rust-v0.146.0/codex-rs/hooks/schema/generated/post-tool-use.command.input.schema.json)定义 session_id、turn_id、tool_use_id 与任意 JSON 的 tool_response。退出码的具体位置并未固定，因此不能把 PostToolUse 一概当成功。
- [Windows 命令运行器](https://github.com/openai/codex/blob/rust-v0.146.0/codex-rs/hooks/src/engine/command_runner.rs)默认经 COMSPEC／cmd.exe 执行命令。配置生成器使用当前 Python 与脚本的绝对路径，Windows 使用对应引号规则。
- [Hooks 官方说明](https://learn.chatgpt.com/docs/hooks)要求对非托管 hooks 审阅和信任。CLI 使用 `/hooks`，桌面使用 Settings → Hooks。代码可审阅不等于客户端已启用；原型不修改信任记录或绕过审阅。

只接收 SessionStart、PreToolUse、PostToolUse、Stop 与 SessionEnd，终端事件匹配 Bash。0.146.0 的已核对 schema 列表未包含 Interrupt，本轮为共同最小范围不订阅该事件。未读私有 transcript、完整聊天正文或模型推理。[桌面版 exec_command 实现](https://github.com/openai/codex/blob/rust-v0.171.0-alpha.13/codex-rs/core/src/tools/handlers/unified_exec/exec_command.rs)确认会映射成 Bash，输入为 command；目录依据事件字段呈现，不递归分析命令内部的目录变更。

## 修改前的实现选择

现有 `_diagnostics_home` 只负责正式工具导航，`ui.py` 提供短标题与按编号展开的参考。本轮原型单独处理 JSON 输入 → 筛选终端事件 → 按对话和调用编号配对 → 终端摘要。资料只存到显式指定的目录，采用可替换的实验文件格式，不修改正式持久化模型。

接收器只写文件，不执行记录里的命令；开始事件表示请求已记录，不证明程序已经启动。结构化退出码为零才能显示命令成功，非零显示失败，缺失则写「已返回，退出状态未知」。摘要均为事件事实与计数，不推断任务目的或声称已修复电脑问题。

选择独立试验入口，可以先核对版本与输入行为，代价是尚未集成 `/trace` 或插件安装。真实事件确认后再决定正式接口、数据格式和产品接入；MCP 与 Skill 包装后续评估。

## 已确认的本机接入范围

老李在范围选择中回复「当前数字文明项目（推荐）」。据此在所选数字文明项目新增 `.codex/hooks.json`，该项目原本不存在 hooks.json 或同级 config.toml。配置含五项中立处理器，超时 3 秒，固定调用本仓库脚本，记录到作者选择的 E 盘目录。真实项目配置不随 iBox 发布。未改用户全局配置或信任库，未启动新的 Codex Agent。

配置包含本机路径，已仅在数字文明仓库的 `.git/info/exclude` 加入 `/.codex/hooks.json`。该项目其他已有改动未修改。本机 `build/codex-trace-preview/View-RealCodexTrace.cmd` 是真实记录的双击查看入口；公开的 [Preview-CodexTrace.cmd](../../integrations/codex/Preview-CodexTrace.cmd)只看模拟记录。数据删除与移除配置见[原型说明](../../integrations/codex/README.md)。

## 验证证据

- Windows、Python 3.13.9：`python -m unittest discover -s integrations/codex -p test_trace.py`，12 项通过。覆盖两段对话相同调用编号隔离、乱序、并发去重、恢复会话、缺失结果／退出码、敏感字段基础遮盖、损坏记录、截断、超限输入和中立 Stop。
- 通过真实 Windows cmd.exe 执行生成的处理器命令，记录目录含中文、空格与 `&`，接收正常；配置生成器拒绝覆盖已有文件。此项输入仍是测试事件。
- 在 Windows 伪终端实际操作对话列表、编号详情、`w` 实时查看、回车返回和退出。另一个进程加入模拟开始事件后，摘要新增一条「结果未返回」；加入匹配结果后更新为成功。仅验证事件文件到界面的实时刷新，不代表 Codex 已触发真实 Hooks。
- 项目配置已检查包含五类事件，真实记录目录与模拟目录分开；配置写入与本机排除规则已验证。
- 老李回复「已审阅并信任」后，在本项目实际执行 `Write-Output 'IBOX_CODEX_READONLY_CHECK_20261125'; Get-Location`，工具返回退出码 0 及正确目录。随后查看真实记录目录，事件文件数量为 0。因此当前活动轮次尚未证明加载或触发配置；不能将这条命令写成已采集，也未手工伪造记录。
- 未验证：重载会话后的真实事件、桌面与 CLI 各自的长任务／取消／失败返回结构。对没有结构化退出码的结果，当前明确显示「退出状态未知」。

## 源码理解

本轮实现了独立的事实记录原型，未实现正式菜单、逐参数解释、回顾 Skill 或模型总结。

**Architecture Map**：`integrations/codex/trace.py` 包含接收、文件读写与终端展示；`demo-events.json` 只提供假数据；`test_trace.py` 验证关键边界。没有常驻服务、第三方依赖或模型请求。

**Execution Flow**：Codex 事件 JSON → `main` 输入大小检查 → `normalize` 选字段、过滤与基础遮盖 → `capture` 哈希去重并原子写入。另一条路径是 `view`／`watch` → `read_sessions` → 以 session_id 隔离、(turn_id, tool_use_id) 配对 → `show_session` 展示事实计数与详情。记录不会作为命令执行。

**Key Files**：接收与查看入口为 [trace.py](../../integrations/codex/trace.py)；样本为 [demo-events.json](../../integrations/codex/demo-events.json)；验证为 [test_trace.py](../../integrations/codex/test_trace.py)；操作入口为[原型说明](../../integrations/codex/README.md)。

**Why**：先用可观察、能核对的事件验证按对话查看，避免在真实输入未明确前固定产品数据契约。每个事件独立落盘可以避免多个 Hook 并发写同一 JSON 文件，代价是文件数随调用增多；该方案仅用于小范围试验。

**Alternatives**：直接读取私有 transcript 格式依赖不稳定；另启动 `codex exec --json` 会改变用户当前工作方式；MCP 可以提供读取接口，但本身不能自动捕获所有终端行为。此轮优先官方 Hooks，不提前增加这些层。

**Recommended Reading Order（30 分钟）**：先看样本（3 分钟），再看 `normalize`（6 分钟）、`capture`（5 分钟）、`read_sessions`（7 分钟）、`show_session`／`watch`（5 分钟），最后看跨会话、乱序与未知状态测试（4 分钟）。

## Review 与下一步

原型层的 Exit Criteria 已有模拟与终端证据；真实接入扩展尚未通过，R2 保持 Verification。下一步先刷新或重新打开该项目会话，再核对一条真实只读命令；重载能否恢复采集仍是待验证假设。不启动 Claude、MCP 或新 Agent，也不把正式 iBox 阶段标为完成。按会话暂停／删除、自动保留策略与解释能力属于正式产品候选，本原型仅提供目录级手工停用与删除。

2026-11-29 只读复查：项目配置仍存在，真实记录目录下仍是 0 个事件文件、0 段已接收会话。本次仅检查文件与事件数量，未复跑测试、未执行新的受控采集验证；原型通过不等于真实接入通过。下一步先定位客户端加载与事件触发问题，后续小版本的[计划草案](../ideas/agent-command-trace.md#2026-11-29-下一步计划草案)不改变 R2 的 Non-Goal。
