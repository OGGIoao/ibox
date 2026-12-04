# AGENTS.md

给接手开发的人或 AI Agent。产品说明看 [README.md](README.md)。

## 产品定位

产品定位以 [README.md](README.md) 为准。先做 Windows，按用户任务组织命令查阅与本机工具，帮助减少命令和参数的记忆负担。阶段边界以 [NOW.md](NOW.md) 链接的当前 Milestone 为准。

工具目录和交互入口分别在 `ui.py` 与 `cli.py`，Windows 查询及随包工具的脚本调用集中在 `env.py`。卡片维护沿用下面的规则。

本仓库承接数字文明的公开工具产出。恢复工作先读根目录 [README](README.md)、[NOW](NOW.md) 和 [当前阶段](CURRENT_MILESTONE.md)。使用者的操作说明在 [docs/guide.md](docs/guide.md)，工程入口在 [docs/development.md](docs/development.md)，仓库关系在 [docs/repository-roles.md](docs/repository-roles.md)。

## 界面规则：给学开发、想看懂电脑底层的人

- 用户在学开发，愿意读命令。界面不回避命令，而是把它讲透：每张卡给出完整命令、逐段「拆解」（每个参数在干什么）、反悔方法和踩坑。
- 每个功能仍从用户能认出的现象或任务出发，例如「端口被占用」「conda 和 python 打架」。卡片按「系统层（硬件 / 进程 / 文件 / 配置 / 网络 / 安全 / 启动）」与「工具链（shell / winget / git / python / node / 容器 / 构建 / GPU / 编辑器 / Agent / sqlite / ssh）」两条轴组织；每个工具尽量覆盖七格：定位、配置、状态、日常、撤销、清理、坑。
- 术语第一次出现时，在「拆解」或「用法」里就地解释，并用本机真实输出举例。
- 结果先回答问题，再展开字段含义和命令依据；查到、没查到和读不到分别意味着什么要说清楚。动画只提示变化，关掉也能看懂。
- **执行分三档，由 `guard.py` 判定**：只读卡选中后可直接运行；修改卡先原样显示将要执行的命令和反悔方法，用户输入 y 才执行；危险卡和用户自定义卡只给复制。风险取「卡片声明」与「命令文本推断」中更高的一档，卡片写低了也会被抬高。每次运行记入 `<配置目录>/runs.jsonl`。

## 结构

```
src/ibox/
├── cli.py        命令行入口与子命令（port / how / learn / card / tools）
├── cards.py      意图卡格式 v2、解析、加载（内置 + 用户目录）、校验
├── search.py     离线检索：分词、IDF、覆盖率、动词类，分「确定 / 候选 / 没有」三档
├── guard.py      执行护栏：风险下限推断、交互命令拦截、运行/确认/复制判定、审计
├── tools.py      本机开发工具目录与扫描（装了什么、缺什么、怎么装）
├── state.py      最近查看 / 复习 / 学到的说法（一个 JSON）
├── ui.py         卡面渲染、交互浏览、开场屏
├── env.py        平台判断、本机查询、配置目录、UTF-8、剪贴板、按键
└── data/
    ├── cards/   内置卡，一个文件一个分类
    └── tools/   随安装包交付的 PowerShell、JS 和模板
```

## 规则

- **零第三方依赖**，只用标准库：将来要打包成单文件，依赖越少越稳。
- **检索只用本地文字匹配**，不依赖 ollama 或任何模型服务。只有「确定」一档会自动打开卡；「候选」让用户选，用户明确选中后才记为学到的说法；「没有」记入 `misses.jsonl`，作为补卡依据。
- 改检索逻辑或卡片别名后，`tests/test_search.py` 的 `REGRESSION` 必须全部通过；发现新的「搜不准」就加一条进去。
- 卡片格式见 `cards.py` 顶部说明。内置卡必须有 `### win` 段、`风险`；工具包（`NN-tool-*.md`）的卡必须写 `工具`；危险卡必须写 `撤销`。`### 通用` 放两平台共用的字段，`### mac` 可选。
- 新卡写好后跑 `tests/test_guard.py`：命令文本推断出的风险不能高于卡片声明。`IBOX_RUN_EXAMPLES=1` 会真实运行所有只读示例，换机器或改卡后跑一次。
- 新工具先登记到 `tools.py` 的 `CATALOG`（检测命令、版本命令、winget 安装方式），卡片的 `工具` 字段引用它的 id。本机没装的工具，其卡显示「未安装」并只给复制；整包工具都没装时分类默认隐藏。
- 系统差异只写在 `env.py`，其他模块不判断 `sys.platform`。
- 所有输出前调用 `ensure_utf8_stdio()`：Windows 默认代码页（cp936 / cp1252）下中文会崩。`tests/test_cli.py` 用 `PYTHONIOENCODING=cp1252` 守着它。
- 用户数据在 `~/.config/ibox/`（`IBOX_HOME` 可覆盖，测试用它隔离）。内置卡只读、随包发布，不再往用户目录复制一份。
- 私人系统学习文章在数字文明的本机 `learn/` 中维护。随工具公开的文档以用法、必要原理和当前源码为内容。

## 开发

```bash
python -m pip install -e .
python -m unittest discover -s tests
ibox card check
```

## 协作

用具体的系统现象讲解。重大改动先给诊断和选项，由老李确认后实施。
