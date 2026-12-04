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

已有 **200 多张命令卡**，分两条轴：系统层（硬件、进程、文件、配置、网络、安全、启动）和工具链（shell、winget、git、python/conda/uv、node/npm/bun、docker/kubectl/wsl、构建、GPU、编辑器、Agent CLI、sqlite、ssh）。每张卡标明风险：只读、修改或危险。本机没装的工具，对应卡片只给复制。

## 安装并开始

**便携版：**解压整个 Windows x64 便携包，双击 `iBox.cmd`，无需安装 Python。便携包当前在本机验收，尚未公开提供二进制下载。本机工具使用系统自带的 Windows PowerShell 5.1。

**源码安装：**已有 Python 3.9+ 的使用者，也可以按以下方式安装。

[下载源码 ZIP](https://github.com/OGGIoao/ibox/archive/refs/heads/main.zip) 并解压，在包含 `pyproject.toml` 的文件夹打开 PowerShell，依次运行：

```powershell
python -m pip install --user .
python -m ibox
```

打开后输入 **「这台电脑的参数是什么」**，看到完整命令后会自动查询并显示结果。按 `c` 复制、`d` 看命令说明、`q` 返回；也可按回车选工具。安装成功后也可以用 `ibox` 启动。

## 详细说明

[使用说明](docs/guide.md) · [命令卡](docs/command-cards.md) · [开发指南](docs/development.md) · [当前进度](NOW.md)

Agent 执行记录仍在原型验证，尚未进入主菜单。数字文明的游戏、世界观与学习资料独立维护，见[仓库分工](docs/repository-roles.md)。

问题反馈见 [Issues](https://github.com/OGGIoao/ibox/issues)。代码采用 [MIT](LICENSE)，来源与形象说明见 [NOTICE](NOTICE.md)。
