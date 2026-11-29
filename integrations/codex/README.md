# 先看 Codex｜命令足迹原型

这是独立试验入口，用来先体验「对话列表 → 事实摘要 → 原命令和结果」，尚未接入正式 iBox 菜单。实际测试环境是 Windows、Python 3.13.9；核对了 Codex CLI 0.146.0 与桌面内置 0.171.0-alpha.13 的事件协议，尚未完成客户端真实事件验证。

## 先体验

双击 [Preview-CodexTrace.cmd](Preview-CodexTrace.cmd)，或在本仓库 PowerShell 运行：

```powershell
python integrations/codex/trace.py demo --records build/codex-trace-preview/demo
```

示例目录已有数据时，直接查看：

```powershell
python integrations/codex/trace.py view --records build/codex-trace-preview/demo
```

示例模拟两段 Codex 对话，即使调用编号相同也分开归档。页面始终注明模拟数据，其中的命令不会执行。编号打开对话，再输编号展开命令、事件提供的目录和结果片段。按 `w` 进入实时查看，Windows 按回车返回；再回车返回对话列表。

事实摘要显示已收到几次请求、命令成功／失败、结果未返回、退出状态未知。开始事件不证明进程已经运行；没有结构化退出码时，不根据输出里的一句「成功」推断成功。每条详情显示该事件的目录，命令内部再切换目录的行为尚未展开。

当前没有参数逐项讲解、生成式总结或完整工具链分析。直接文件编辑与托管搜索不在本原型的终端采集范围内。

## 准备真实接入

生成配置只会写样本文件，不改变 Codex 设置或信任记录。例子把真实记录放到 E 盘，与演示目录分开，输出文件已存在时会拒绝覆盖。

```powershell
python integrations/codex/trace.py config --records E:/iBox-Codex-Traces --output build/codex-trace-preview/hooks.json
```

先审阅 [trace.py](trace.py) 与生成的配置，再确定采集范围。项目范围使用对应项目的 `.codex/hooks.json`；用户范围使用用户的 hooks 配置。已有配置需保留并合并，不能直接覆盖。

作者本机按项目范围，将配置写到所选数字文明项目的 `.codex/hooks.json`，该位置原本没有配置。配置含本机绝对路径，已在该项目的本地 Git 排除文件中忽略，不随 iBox 发布。记录目录示例为 `E:\iBox-Codex-Traces`；使用者应选择自己的目录，与模拟记录分开。

老李已回复在客户端审阅信任；随后本轮执行只读命令成功，但记录目录仍为 0 个事件。当前只能确认配置写入，不能确认客户端已经加载或触发。下一步重载对应项目会话后再测，重载是否解决仍待验证。

Codex 要求对非托管 Hooks 审阅和信任。CLI 打开 `/hooks`，桌面打开 Settings → Hooks 或使用输入区的 Review hooks。新文件可能需要重新打开或刷新对应会话后才能被发现，具体以客户端显示为准；不会通过修改信任库或绕过标志代替用户审阅。[官方说明](https://learn.chatgpt.com/docs/hooks)

配置只订阅 SessionStart、PreToolUse、PostToolUse、Stop、SessionEnd，终端匹配名为 Bash。脚本返回中立结果，不批准、拒绝、改写或重试原命令。记录失败返回错误并明确提示；不会用退出码 2 去阻断操作。

真实接入后，同样用 `view --records E:/iBox-Codex-Traces` 查看。仅列出该目录实际收到的事件，不自动扫描历史聊天。配置生成器按 Windows cmd.exe 的方式引用当前 Python 和脚本绝对路径，更换电脑或源码位置需重新生成并审阅。

本机还准备了 `build/codex-trace-preview/View-RealCodexTrace.cmd`，双击直接查看真实记录目录。信任后若没有数据，先刷新或重新打开对应项目会话，再执行一条只读命令检查；没有实际收到事件时，界面会显示「尚无记录」。

要停用本次接入，可在 Codex 中禁用这组 Hooks；确认该配置仍只有 iBox 的五项处理器后，也可移除上述项目配置，再让客户端重新加载。不要删除后来合并的其他处理器。停用采集不会自动删除已有记录，关闭查看器后可在资源管理器删除记录目录。

## 记录与隐私

使用指定目录内的 `events/` 保存独立事件文件；对话编号经过哈希用于目录名，并用回合与调用编号配对。写入完成后才显示给浏览器，重复的同一事件不重复计数。这是试验文件格式，不是承诺长期兼容的数据契约。

命令限制 8192 字符，结果片段限制 4096 字符，超过会标注截断；整个输入超过 1 MiB 会拒绝保存并报错。已对常见环境密钥赋值、密码参数、Bearer 和部分密钥格式做基础遮盖，无法保证发现全部敏感内容。记录只保存在本机，分享前检查。要删除演示或试验记录，可关闭查看器后在资源管理器删除对应的记录目录，保留脚本即可。

没有新增服务、模型请求或第三方依赖。脚本不读取 transcript、模型推理、用户密钥，也不执行存储的命令。手工输入事件不能证明事件来自 Codex；真实接入需由客户端实际触发后验证。

## 验证与源码入口

```powershell
python -m unittest discover -s integrations/codex -p test_trace.py -v
```

[R2 研究记录](../../docs/research/2026-11-25-codex-trace-prototype.md)保存边界、协议版本、实际结果与未覆盖项。推荐阅读顺序为 `normalize` → `capture` → `read_sessions` → `show_session` → `watch`，对应输入筛选、保存、事件配对、摘要和实时刷新。
