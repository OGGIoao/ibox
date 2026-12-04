# 开发与源码入口

先阅读 [AGENTS.md](../AGENTS.md) 和 [NOW.md](../NOW.md)，确认当前阶段、产品边界和验证状态。

## 结构

| 位置 | 职责 |
| --- | --- |
| [cli.py](../src/ibox/cli.py) | 命令分发、工具列表与地图的返回位置、端口输入、根系菜单 |
| [ui.py](../src/ibox/ui.py) | 首页形象、地图、列表和结果文案 |
| [env.py](../src/ibox/env.py) | Windows 查询、固定脚本调用、用户路径与环境差异 |
| [data/tools](../src/ibox/data/tools) | 两件工具的 PowerShell、JS 和模板，随安装包分发 |
| [cards.py](../src/ibox/cards.py)、[search.py](../src/ibox/search.py) | 命令卡解析和检索 |
| [guard.py](../src/ibox/guard.py) | 执行护栏：风险推断、运行/确认/复制判定、审计 |
| [tools.py](../src/ibox/tools.py) | 本机开发工具目录与扫描 |
| [tests](../tests) | 命令分发、真实回环监听、筛选返回、保存路径和卡片回归 |

查卡路径为 `cmd_how`／`_guided_commands` → `_find_commands` → `search.match`（确定／候选／没有） → `ui.browse`；在卡上按 `r` 走 `ui.run_card` → `guard.verdict` → `guard.execute` → `env.run_shell`。Windows 交互首页由 `_diagnostics_home` 接受白话问题与工具导航。明确的内置任务经 `_auto_local_query` 进入 `_run_local_task`；分类卡经 `_query_card` 复用同一流程，搜索候选需用户按 `r` 选择。首页那组带参数的只读查询（端口、磁盘、内存等）仍由 `env.QUERY_DETAILS` 维护，界面和执行器从同一 `readonly_command` 取得完整命令；其余卡的执行范围由 `guard.py` 按卡片风险与命令文本判定。返回后恢复来源视图。

## 验证

Python 运行依赖使用标准库，安装构建使用 setuptools。

```powershell
python -m pip install -e .
python -m unittest discover -s tests -v
python -m ibox card check
```

`tests/test_search.py` 的 `REGRESSION` 是检索回归集；`tests/test_guard.py` 检查每张内置卡的风险声明不低于命令推断。设 `IBOX_RUN_EXAMPLES=1` 会真实运行所有只读示例（约 4 分钟，部分卡需要管理员、网络或 Docker 在运行）。

Windows 的真实端口回归会创建一次本机回环监听。Linux 和 macOS 的 CI 执行可运行的命令卡与路由测试。Windows 工具依赖 Windows PowerShell 5.1，文件检查窗使用系统 WinForms。

## 构建

```powershell
python -m pip wheel --no-deps --wheel-dir dist .
python -m pip install --user --force-reinstall dist/ibox-0.3.11-py3-none-any.whl
```

换版本后应同步 `pyproject.toml` 和 `src/ibox/__init__.py`。构建物在 `dist/`，由 Git 忽略。

PowerShell 文件采用 UTF-8 BOM。运行文件相对位置写在 `env.py` 的固定入口表中，包内资源由 `pyproject.toml` 的 `package-data` 收录。`bundled_tool_command` 只接受已登记工具和参数，按 PowerShell 字符串字面量转义后生成完整启动命令；显示与运行使用同一命令，不执行卡片任意文本。

### Windows x64 便携包

先从审阅过的干净源码构建 wheel，不包含本机未跟踪的 `explain` 草稿或用户数据。再用标准库构建脚本打包：

```powershell
python tools/build_portable.py --wheel dist/ibox-0.3.11-py3-none-any.whl --output-dir build/portable-new --runtime-zip build/runtime-cache/python-3.14.10-embed-amd64.zip
```

输出目录必须不存在；不会覆盖旧构建。脚本下载或复用固定的 CPython 3.14.10 x64 embeddable ZIP，核对官方 SHA-256，再生成 `iBox.cmd`、独立运行时、许可文件、逐文件摘要和完整 ZIP。`python314._pth` 只列运行时和 `../app`，不启用系统 site-packages。下载依赖的授权应按协作协议核对；运行脚本不会安装系统 Python、修改 PATH 或发布产物。

依据：[官方发行及摘要](https://www.python.org/downloads/release/python-31410/)、[嵌入式运行时说明](https://docs.python.org/3.14/using/windows.html#the-embeddable-package)，核对于 2026-11-29。便携运行时版本与源码最低 Python 3.9 要求分别维护；本轮只制作 Windows x64 包。

验收需从 ZIP 解压到另一处，清除测试进程中的 Python 路径设置后，直接启动 `iBox.cmd`，验证真实本机结果、导航返回、中文与空格路径以及无色窄终端。包内运行时也应运行产品回归。文件属性窗可用 `powershell -NoProfile -STA -File tests/check_file_inspector.ps1 -OutputDir <新的测试目录>` 做实际离屏渲染、内容对比及原文件保持检查；该脚本不纳入非 Windows CI。

## 现有工具的维护

根系探测器和早期像素文件精灵起源于数字文明，当前源码以本仓库 `src/ibox/data/tools/` 为唯一维护位置，`Inspect-File.ps1` 提供原生文件检查窗。历史来源见 [NOTICE](../NOTICE.md)。

修复公共脚本时，核对旧工具的调用方式。例如根系脚本的 `RecordsDir` 在 iBox 里指向用户选择的位置，单独运行时仍有原来的默认值；`Summon-FileSpirit.ps1 -InfoOnly` 供原生窗按需取得指纹，原有 HTML 卡片入口仍在脚本中。原生窗启动时只读取属性，不能暗中恢复为整文件哈希扫描。

根系探测器分三层：`Collect-Footprints.ps1` 只读采集，产出 schema 2 记录；`probe.js` 负责认亲、风险、命令和清理路线，不碰 DOM，可在 Node 中测试；`report.js` 只负责画面。`tests/test_root_probe.py` 运行 `tests/root_probe_cases.js` 中的真实误判用例（需要 node）、模板占位符与 BOM 检查，以及 Windows 上的命令行目标解析。源码逐段讲解见[根系探测器源码讲解](03-learning/root-probe/index.html)；改动采集位置或判断规则时同步更新其中引用的片段。

旧工具已归档，跨仓职责见[仓库分工](repository-roles.md)。
