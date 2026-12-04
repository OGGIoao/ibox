# iBox · 灯下工具箱

iBox 是给学开发的人用的终端速查：用白话问，拿到能直接用的命令，再看懂命令的每一段在动电脑的哪一层。

**Windows · 当前版本 0.3.11**

## 能做什么

| 入口 | 用来做什么 |
| --- | --- |
| 终端速查 | 问「端口被谁占了」「conda 和 python 打架」「git 撤销上次提交」，给出完整命令、逐段拆解、反悔方法和常见坑。只读命令可直接在本机运行；修改命令先显示原文、输入 y 才执行；危险命令只给复制。 |
| 本机开发工具 | `ibox tools` 扫描 git、python、node、docker、wsl、gh、uv 等 28 个工具：装了哪些、版本多少、缺的怎么装。 |
| 文件精灵 | 用小窗查看并解释文件属性、定位文件、核对两份内容是否相同，按需另存。 |
| 根系探测器 | 查软件的安装记录、开机启动线索，保存和比较前后记录。 |

已有 **209 张命令卡**，分两条轴：系统层（硬件、进程、文件、配置、网络、安全、启动）和工具链（shell、winget、git、python/conda/uv、node/npm/bun、docker/kubectl/wsl、构建、GPU、编辑器、Agent CLI、sqlite、ssh）。每张卡标明风险：只读、修改或危险。本机没装的工具，对应卡片只给复制。

## 安装并开始

**便携版：**解压整个 Windows x64 便携包，双击 `iBox.cmd`，无需安装 Python。便携包当前在本机验收，尚未公开提供二进制下载。本机工具使用系统自带的 Windows PowerShell 5.1。

**源码安装：**已有 Python 3.9+ 的使用者，也可以按以下方式安装。

[下载源码 ZIP](https://github.com/OGGIoao/ibox/archive/refs/heads/main.zip) 并解压，在包含 `pyproject.toml` 的文件夹打开 PowerShell，依次运行：

```powershell
python -m pip install --user .
python -m ibox
```

安装成功后也可以直接用 `ibox` 启动。打开后用白话提问，例如 **「端口被谁占了」**、**「git 撤销上次提交」**、**「conda 和 python 打架」**。说法明确时直接打开对应的卡，只读命令会顺带在本机运行一次；几张都像时列出候选让你挑。

在卡上按 `r` 运行、`c` 复制、`n/p` 换卡、`/` 重新搜索、`q` 返回；按回车可打开工具列表。

也可以不进首页，直接在终端里用：

```powershell
ibox how 磁盘还剩多少
ibox how git 撤销上次提交 -c
ibox learn 网络
ibox tools
```

`-c` 只复制命令不运行，`learn` 按分类浏览，`tools` 扫描本机开发工具。

## 安全

| 风险 | 按 `r` 时 |
| --- | --- |
| 只读：只看不改 | 直接运行，显示真实输出 |
| 修改：改设置、装软件、写文件 | 先原样显示命令和反悔方法，输入 `y` 才执行 |
| 危险：删除、格式化、改权限 | 只给复制，由你自己在终端执行 |

风险取卡片声明和命令文字推断中更高的一档。命令里还有 `<占位符>`、需要交互输入、工具没装，或是你自己写的卡，也只给复制。每次运行记在配置目录的 `runs.jsonl` 里。搜索只在本机匹配文字，不联网，也不调用模型。

## 详细说明

[使用说明](docs/guide.md) · [命令卡](docs/command-cards.md) · [开发指南](docs/development.md) · [当前进度](NOW.md)

Agent 执行记录仍在原型验证，尚未进入主菜单。数字文明的游戏、世界观与学习资料独立维护，见[仓库分工](docs/repository-roles.md)。

问题反馈见 [Issues](https://github.com/OGGIoao/ibox/issues)。代码采用 [MIT](LICENSE)，来源与形象说明见 [NOTICE](NOTICE.md)。
