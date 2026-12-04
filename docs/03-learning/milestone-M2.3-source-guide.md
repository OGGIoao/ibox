# M2.3 源码拆解｜本机 DIY 反馈

本阶段围绕端口输入指引、输出位置和文件核对改进本机体验。0.3.9 落实雾蓝视觉，0.3.10 接通固定查询；0.3.11 将“完整命令 → 自动只读查询 → 真实结果”统一到全部 33 项只读操作，并提供 Windows 双击便携包和逐项解释文件属性的小窗。生成式 AI 理解仍按 R3 独立试验，不能把内置任务识别当成模型接入。

## Architecture Map

[`cli.py`](../../src/ibox/cli.py) 处理输入、固定任务识别、参数和交互。[`ui.py`](../../src/ibox/ui.py) 显示命令与真实结果。[`env.py`](../../src/ibox/env.py) 的 `QUERY_DETAILS / REFERENCE_REASONS` 定义内置卡的查询或查阅范围，固定模板负责生成与执行命令。[`Inspect-File.ps1`](../../src/ibox/data/tools/file-spirit/src/Inspect-File.ps1) 负责原生属性窗与导出。[`build_portable.py`](../../tools/build_portable.py) 只负责构建包，不参与查询或状态保存。

## Execution Flow

- 交互终端启动一次 `show_home`，显示 ASCII 小向导并进入单个输入提示。`/tools` 或 `/` 列出 `/how`、`/roots` 和 `/file`。`/map` 展开四层，`/exit` 退出。
- `_diagnostics_home` 在会话内保留工具列表的筛选词。回车在输入区和工具列表之间切换，`_matching_tools` 按名称、用途或关键词筛选。每件工具返回后重新显示当前筛选结果。
- `show_layer_map` 按灯下世界观将故事场景、系统机制和可体验的工具放在一起。地图与列表使用同一份工具编号。文件精灵从地表可见的文件连到深层的内容对比。地层列出根系探测器与白话查命令，端口查询归命令卡的网络分类。从地图打开工具后，返回时恢复地图。
- `_guided_commands` 显示已有卡片分类，接受问题或分类编号／名称。`_find_commands` 将明确的端口问题或本机 URL 送到端口卡，其余沿用 `search.search`；`cmd_how` 与交互首页共用此路径。
- 0.3.10 的交互问题先经过 `_auto_local_query → _local_query_task`，只识别预置的本机任务。确定任务及参数后，`readonly_command` 生成完整脚本，`show_query_command` 先输出并刷新，再调用 `run_readonly_query`，最后由 `show_query_result` 展示真实标准输出与对应解释。未知、多任务或带更改要求的输入不会从搜索第一名自动执行。
- 0.3.11 的 `_collect_query_parameters` 按能力定义只收集必要参数：端口、文件／文件夹／仓库、命令名、文件名模式和本机模型名。路径可以粘贴，或输入 `s` 调用系统选择器，回车取消。`_run_local_task` 使用参数取得完整命令并运行；`e` 可以重新选参数。
- `run_readonly_query` 取得同一固定命令，用系统 PowerShell 的 `-Command` 参数运行，限制 20 秒。路径与模式按单引号字面量转义，名称和端口另行校验，不执行卡片示例或用户原始 Shell 字符串。Git／Ollama／Tailscale 先检查对应软件；Ollama 仅访问本机服务，不加载模型。结果是文本输出，没有新增查询持久化结构；失败、超时与空输出分别处理。
- 查询后 `c` 复制本次整段命令，`d` 解释当前任务的各段，`r` 重查，`q` 返回；“只看命令不要执行”模式下重查键不会暗中执行。`_find_commands` 与旧 `opening` 不再把排序第一的卡自动记为正确说法，用户已有数据不作清理或迁移。
- `_context` 为全部只读任务绑定卡片动作与 `query_card`。从分类进入卡片时，`ui.browse → _query_card → _run_local_task` 直接显示完整命令并执行；返回的 `n/p/b/f/t/` 键继续由原浏览器处理，保持位置与历史。搜索候选的 `automatic_cards=False`，需用户按 `r` 选择查询，避免搜索第一名直接执行。切到 macOS 卡面时不执行 Windows 查询。端口快捷入口也复用同一流程。
- `ui.render` 从卡片示例通过 `first_snippet` 提取与复制一致的完整示例命令，单独显示，再列参数格式与必要说明。`ui.browse` 的 `redraw` 只在导航、新搜索或切换平台时设为真；复制和查询后保留原卡及结果，不清屏，不把一次卡片操作重复计为查看。
- 查端口调用 `show_port_help` 展示三个实际位置。输入中的本机 URL 由 `_parse_guided_port` 提取端口，再走现有 TCP 监听查询。
- 根系探测器从 `root_records_dir` 读取当前位置。更改后用 `set_root_records_dir` 保存路径设置，并把路径交给原有的报告或快照入口。清理通过资源管理器选文件。
- `_launch_tool` 用 `bundled_tool_command` 预览真实脚本与参数，再交给 `run_bundled_tool` 执行同一命令，结果仍在原生窗或根系报告内查看。根系报告的已有保存方式保留。
- 文件精灵先读取 `FileInfo`，显示 15 项只读属性，`CurrentCellChanged` 将所选属性的解释放在下方。`IBoxFileAllocation` 通过只读句柄和 `GetFileInformationByHandleEx` 读取分配空间，失败或重新分析点显示未读取。此处没有用文件大小代替分配空间。
- 文件内容只在用户计算、复制指纹或对比时交给 `Summon-FileSpirit.ps1 -InfoOnly`，每次重新计算；契约保持原样。另存使用 `SaveFileDialog → Export-Inspection`，以 `CreateNew` 拒绝覆盖已有文件。打开、计算和对比不自动生成报告。复制路径和资源管理器定位只在点击时触发。
- 便携构建校验固定 CPython ZIP 与 wheel 摘要，输出 `runtime / app / iBox.cmd / build-manifest.json`。私有 `python314._pth` 隔离系统包；启动脚本默认把 `IBOX_HOME` 放到包旁 `data`，已有环境变量时沿用。没有新增应用框架或全局 Python 设置。

## 根系报告怎样生成

从 [Probe.ps1](../../src/ibox/data/tools/root-probe/src/Probe.ps1) 进入，[Collect-Footprints.ps1](../../src/ibox/data/tools/root-probe/src/Collect-Footprints.ps1) 读取 Windows 登记与文件线索。[Render-Report.ps1](../../src/ibox/data/tools/root-probe/src/Render-Report.ps1) 将结果写入用户选择的报告目录。

报告中的 [probe.js](../../src/ibox/data/tools/root-probe/src/probe.js) 按签名、安装目录和整词名称认亲，给出风险、命令和清理路线，`diffSnapshots` 比较快照；[report.js](../../src/ibox/data/tools/root-probe/src/report.js) 绘制分层根系图和逐条档案。报告只描述扫描范围内的观察，归属判断与实际存在的记录需要分别核对。逐段原理、真实误判与修法见[根系探测器源码讲解](root-probe/index.html)。

操作入口与结果解释见[根系探测器使用说明](../guide.md#根系探测器)。当前脚本与本文在 iBox 一起维护。

## Key Files

- `cli.py` 的 `_parse_guided_port`、`_guided_root_probe` 和 `_guided_file_spirit`。
- `cli.py` 的 `_local_query_task / _auto_local_query / _collect_query_parameters / _run_local_task / _query_card` 与 `env.py` 的 `QUERY_DETAILS / REFERENCE_REASONS / readonly_command / run_readonly_query` 是统一流程的关键。
- `env.py` 的 `set_root_records_dir` 和 `run_bundled_tool`。
- `Inspect-File.ps1` 的 `$rows / $help`、`IBoxFileAllocation`、`Ensure-Inspection`、`Compare-Inspection` 与 `Export-Inspection`。
- `tools/build_portable.py` 的运行时版本、摘要、路径清单与入口生成。

## Why

先告诉用户可以去哪里找端口号，再接受现成的本机地址。0.3.9 用统一雾蓝强调色、灰色辅助文字与文本标签建立层级，颜色由 `ui.py` 的少量常量提供；常见注意事项不再整行用高饱和红色，NO_COLOR 时仍可通过文字理解。根系记录单独保存一个可更改的位置，旧报告继续留在原路径。原生文件窗直接查看结果，减少每查一次就自动生成的文件。

端口查询与白话查命令属于同一个用户任务，因此在同一张卡里提供命令说明和已有查询动作。保留 `/port` 与 `ibox port` 是为了兼容旧用法；一级菜单不再列一件重复的端口工具。未新增通用执行器或持久化结构。

0.3.10 将原型里“先给完整命令再看到结果”的行为落实到固定任务，而不是在卡面改一段说明。电脑配置用定向的 CIM 查询取得四类字段，避免只展示分散的命令名。UI 使用相同的模板来源显示与复制，运行器不接收用户原始 Shell 字符串；先输出并刷新，保证本机查询开始前命令已可见。系统读到的内存容量可能略低于机器标称容量，单次内存记录也不能直接诊断卡顿。

0.3.11 用同一份能力定义覆盖 56 张内置卡，避免首页、分类和快捷入口各有一套执行规则。33 项只读操作可以查询，其余 23 张说明限制；混合卡只执行受支持的查看部分。文件窗借用用户熟悉的右键“属性”组织信息，每项含义就在当前行旁查看；延迟计算哈希，避免只想看大小却扫描整份大文件。便携包把首次使用简化为解压和双击，代价是额外携带运行时并需独立验收。

## Alternatives

可以继续在浏览器显示文件信息，模板与独立玩具更容易共用，用户仍要切换窗口。原生窗复用指纹计算，标题、复制、对比、另存功能直接在同一窗口完成。自动按期限删文件需要定义何时仍在使用，现阶段在目录中由使用者决定。

终端视觉可以通过更改全局主题实现，但不能保证其他用户的设置相同。本次在 iBox 自己的渲染函数内统一前景色和排版；浏览结束仍使用终端原有背景。连续展示保留滚动记录，代价是多次切换卡片会增加滚动内容，用户可滚回查看命令与结果。

通用自动执行器需要更大的权限、参数和失败处理范围；本次维护固定模板，范围限于内置只读场景。代价是不能执行任意白话或复杂复合任务；后续模型只能在经过验证的任务范围内扩展理解，不能据此宣称 AI 效果已通过。另建桌面应用会增加界面与打包责任，当前只复用已有 WinForms 文件窗，并等待新人试用后再评估整个产品的窗口入口。

## Recommended Reading Order

1. 花 10 分钟输入“这台电脑的参数是什么”，再从地图选分类，沿 `_auto_local_query / _query_card → _run_local_task → readonly_command → run_readonly_query → show_query_result` 阅读两条入口的汇合点。
2. 花 5 分钟读 `QUERY_DETAILS / REFERENCE_REASONS`，再对照参数校验与根系的启动预览。
3. 花 8 分钟读文件窗的 `$rows / $help`、按需指纹、对比与另存，以及[实际窗体检查](../../tests/check_file_inspector.ps1)。
4. 花 7 分钟看[完整流程与执行边界测试](../../tests/test_readonly_flow.py)和[便携构建](../../tools/build_portable.py)，再按需读卡片与连续展示回归。实际结果见 [M2.3 验证记录](../02-progress/milestone-M2.3-diy-feedback.md#2026-11-29-全部只读查询与双击入口)。
