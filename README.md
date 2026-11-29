# iBox · 灯下工具箱

iBox 帮你用大白话找终端命令、看懂用法，检查电脑上的文件和软件记录。

**Windows · Python 3.9+ · 当前版本 0.3.8**

## 能做什么

| 入口 | 用来做什么 |
| --- | --- |
| 白话查命令 | 例如「磁盘还剩多少」「哪个程序最占内存」，找到用法并复制命令。查端口归「网络与端口」，卡片里可直接查询本机。 |
| 文件精灵 | 看文件信息，比较两份文件的内容是否相同。 |
| 根系探测器 | 查软件的安装记录、开机启动线索，保存和比较前后记录。 |

已有 **56 张命令卡**。普通命令由你复制到终端使用；文件精灵、根系探测器和端口卡提供本机检查入口。

## 安装并开始

装有 Python 3.9+ 的 Windows 电脑即可开始，本机工具使用系统自带的 Windows PowerShell 5.1。

[下载源码 ZIP](https://github.com/OGGIoao/ibox/archive/refs/heads/main.zip) 并解压，在包含 `pyproject.toml` 的文件夹打开 PowerShell，依次运行：

```powershell
python -m pip install --user .
python -m ibox
```

打开后输入 **「磁盘还剩多少」** 试一次，或按回车选入口。命令卡里按 `c` 复制、`q` 返回。安装成功后也可以用 `ibox` 启动。

## 详细说明

[使用说明](docs/guide.md) · [命令卡](docs/command-cards.md) · [开发指南](docs/development.md) · [当前进度](NOW.md)

Agent 执行记录仍在原型验证，尚未进入主菜单。数字文明的游戏、世界观与学习资料独立维护，见[仓库分工](docs/repository-roles.md)。

问题反馈见 [Issues](https://github.com/OGGIoao/ibox/issues)。代码采用 [MIT](LICENSE)，来源与形象说明见 [NOTICE](NOTICE.md)。
