# Python（py / pip / uv / conda / jupyter）

## 装了哪些 Python、用的是哪个
- id: py-where
- 别名: python装在哪,python版本,哪个python,装了几个python,py -0p
- 作用: 列出本机所有 Python，看终端里敲 python 实际运行的是哪一个
- 风险: 只读
- 工具: python
- 格: 定位

### win
- 命令: py, where.exe, python
- 用法: `py -0p` 列出 py 启动器认识的所有 Python；`where.exe python` 看 PATH 里的顺序
- 示例: `where.exe python; python --version`
- 拆解: `where.exe python` 按 PATH 顺序列出，第一个就是会被运行的; `py -0p` Python 启动器登记的所有版本及路径; `python --version` 当前这个的版本
- 踩坑: `WindowsApps\python.exe` 是微软商店占位符；装了 Anaconda 又装官方 Python 时，谁在 PATH 前面就用谁

### mac
- 命令: which
- 用法: which -a python3
- 示例: `which -a python3; python3 --version`

## pip 装了哪些包
- id: pip-list
- 别名: pip装了哪些包,python包列表,pip list,包版本
- 作用: 列出当前 Python 环境里装的包和版本
- 风险: 只读
- 工具: python
- 格: 状态

### 通用
- 命令: pip
- 用法: `python -m pip list` / `python -m pip show <包>`
- 示例: `python -m pip list`
- 拆解: `python -m pip` 用「这个 python」自带的 pip，保证装进同一个环境; `list` 列出全部; `show <包>` 看安装位置、依赖
- 踩坑: 直接敲 `pip` 可能是另一个 Python 的 pip——包装了却 import 不到，十有八九是这个原因

## 用 pip 安装或卸载包
- id: pip-install
- 别名: pip安装,装python包,pip install,pip卸载
- 作用: 给当前 Python 环境装包或卸包
- 风险: 修改
- 工具: python
- 格: 日常

### 通用
- 命令: pip
- 用法: `python -m pip install <包>` / `python -m pip uninstall <包>`
- 示例: `python -m pip install <包>`
- 拆解: `install` 装最新版; `<包>==1.2.3` 指定版本; `-r requirements.txt` 按清单装; `-i https://pypi.tuna.tsinghua.edu.cn/simple` 临时换国内源
- 撤销: 装之前先存一份现状：`python -m pip freeze > before.txt`；反悔时 `python -m pip uninstall <包>`
- 踩坑: 别往系统或 Anaconda 的 base 环境里乱装，先建虚拟环境；报权限错误别用管理员硬装

## 新建并启用虚拟环境（venv）
- id: venv
- 别名: 虚拟环境,venv,创建虚拟环境,激活虚拟环境
- 作用: 给项目建一个独立的 Python 环境，包装在项目里，不污染全局
- 风险: 修改
- 工具: python
- 格: 日常

### win
- 命令: python
- 用法: `python -m venv .venv` 然后 `.\.venv\Scripts\Activate.ps1`
- 示例: `python -m venv .venv`
- 拆解: `-m venv .venv` 在当前目录建 .venv 文件夹; `Activate.ps1` 启用后提示符前面出现 (.venv); `deactivate` 退出
- 撤销: 虚拟环境就是一个文件夹，不要了直接删掉 .venv
- 踩坑: 启用时报「禁止运行脚本」是执行策略问题；把 .venv 加进 .gitignore

### mac
- 命令: python3
- 用法: python3 -m venv .venv && source .venv/bin/activate
- 示例: `python3 -m venv .venv`

## pip 用的镜像源和配置文件
- id: pip-config
- 别名: pip配置,pip镜像,pip源,pip.ini在哪,换源
- 作用: 看 pip 从哪里下载包、配置写在哪个文件
- 风险: 只读
- 工具: python
- 格: 配置

### 通用
- 命令: pip
- 用法: `python -m pip config list -v`
- 示例: `python -m pip config list -v`
- 拆解: `config list` 生效的配置项; `-v` 同时列出会去读的每个配置文件位置（全局、用户、虚拟环境）; `global.index-url` 下载源
- 踩坑: 换国内源 `python -m pip config set global.index-url https://pypi.tuna.tsinghua.edu.cn/simple`（修改）；conda 和 uv 各有自己的源配置

## pip 缓存在哪、占多大
- id: pip-cache
- 别名: pip缓存,清理pip缓存,pip cache,python占空间
- 作用: 看 pip 下载缓存的位置和大小，清理释放空间
- 风险: 只读
- 工具: python
- 格: 清理

### 通用
- 命令: pip
- 用法: `python -m pip cache dir` / `python -m pip cache info`；清理 `python -m pip cache purge`
- 示例: `python -m pip cache info`
- 拆解: `cache dir` 缓存目录; `cache info` 占用大小; `cache purge` 全部删掉（只影响以后重新下载，ibox 只给复制）
- 踩坑: 配置文件位置看 `python -m pip config list -v`

## uv：看版本和它管理的 Python
- id: uv-info
- 别名: uv版本,uv python,uv管理的python,uv在哪
- 作用: 看 uv 的版本、它下载和找到的 Python、缓存位置
- 风险: 只读
- 工具: uv
- 格: 定位

### 通用
- 命令: uv
- 用法: `uv --version` / `uv python list` / `uv cache dir`
- 示例: `uv python list --only-installed`
- 拆解: `uv python list` uv 能用的 Python; `--only-installed` 只看已经在本机的; `uv cache dir` 缓存目录（通常很大）
- 踩坑: uv 下载的 Python 在 `%APPDATA%\uv\python`，和系统 Python 相互独立

## uv：建项目、加依赖、同步环境
- id: uv-project
- 别名: uv add,uv sync,uv init,uv安装包,uv venv
- 作用: 用 uv 管理项目依赖：写进 pyproject.toml 并锁定版本
- 风险: 修改
- 工具: uv
- 格: 日常

### 通用
- 命令: uv
- 用法: `uv init` / `uv add <包>` / `uv sync` / `uv run <脚本>`
- 示例: `uv add <包>`
- 拆解: `uv add` 装包并写进 pyproject.toml 与 uv.lock; `uv sync` 按锁文件把 .venv 装得一模一样; `uv run` 在项目环境里运行，不用手动激活
- 撤销: `uv remove <包>`；pyproject.toml 和 uv.lock 进了 git 的话也可以 `git restore` 它们
- 踩坑: 老项目没有 pyproject.toml 时用 `uv pip install -r requirements.txt`

## uv：安装命令行工具
- id: uv-tool
- 别名: uv tool,uvx,uv tool install,python命令行工具
- 作用: 把 Python 写的命令行工具装进独立环境（类似 pipx）
- 风险: 修改
- 工具: uv
- 格: 日常

### 通用
- 命令: uv, uvx
- 用法: `uv tool install <工具>` / `uv tool list` / `uvx <工具>` 临时运行
- 示例: `uv tool list`
- 拆解: `tool install` 每个工具一个独立环境; `uv tool list` 已装的工具（只读）; `uvx` 用完即走，不留安装
- 撤销: `uv tool uninstall <工具>`
- 踩坑: 装完提示 PATH 里没有 uv 的 bin 目录时，运行 `uv tool update-shell`

## conda：列出环境
- id: conda-envs
- 别名: conda环境,conda env list,有哪些环境,anaconda环境
- 作用: 列出 conda 的所有环境以及当前激活的是哪个
- 风险: 只读
- 工具: conda
- 格: 状态

### 通用
- 命令: conda
- 用法: `conda env list` / `conda info`
- 示例: `conda env list`
- 拆解: `*` 当前激活的环境; `base` Anaconda 自带的根环境; `conda info` 看版本、配置文件和包缓存位置
- 踩坑: 配置在 `~\.condarc`；在 PowerShell 里用 conda 要先 `conda init powershell` 一次

## conda：新建、激活、删除环境
- id: conda-create
- 别名: conda新建环境,conda activate,conda create,删除conda环境
- 作用: 建一个指定 Python 版本的 conda 环境，或删掉不用的
- 风险: 修改
- 工具: conda
- 格: 日常

### 通用
- 命令: conda
- 用法: `conda create -n <名字> python=3.12` / `conda activate <名字>` / `conda env remove -n <名字>`
- 示例: `conda create -n <名字> python=3.12 -y`
- 拆解: `-n` 环境名; `python=3.12` 指定版本; `-y` 不再逐项确认; `env remove` 删整个环境（ibox 只给复制）
- 撤销: 新建的环境：`conda env remove -n <名字>`；删除前先导出 `conda env export -n <名字> > env.yml`，之后 `conda env create -f env.yml` 重建
- 踩坑: 同一环境里尽量别混用 conda install 和 pip install

## conda：清理缓存
- id: conda-clean
- 别名: conda清理,conda clean,anaconda占空间
- 作用: 清掉 conda 的包缓存和压缩包，通常能释放好几个 GB
- 风险: 修改
- 工具: conda
- 格: 清理

### 通用
- 命令: conda
- 用法: `conda clean --all --dry-run` 先看，再 `conda clean --all`
- 示例: `conda clean --all --dry-run`
- 拆解: `--all` 清理下载的压缩包、没用的包和索引缓存; `--dry-run` 只列出会删什么
- 撤销: 被清掉的只是缓存，以后需要时会重新下载
- 踩坑: 用硬链接共享包的环境不受影响；先 dry-run 看看能省多少

## jupyter：看内核和路径
- id: jupyter-kernels
- 别名: jupyter内核,kernelspec,jupyter找不到环境,jupyter路径
- 作用: 看 Jupyter 有哪些内核（每个内核对应一个 Python 环境）以及配置路径
- 风险: 只读
- 工具: jupyter
- 格: 定位

### 通用
- 命令: jupyter
- 用法: `jupyter kernelspec list` / `jupyter --paths`
- 示例: `jupyter kernelspec list`
- 拆解: `kernelspec list` 内核名和它们的目录; `--paths` 配置、数据、运行时文件分别在哪
- 踩坑: 新建的虚拟环境要在里面 `python -m ipykernel install --user --name <名字>` 才会出现在 Jupyter 里

## jupyter：启动
- id: jupyter-start
- 别名: 启动jupyter,打开notebook,jupyter lab,jupyter notebook
- 作用: 在当前目录启动 Jupyter Lab，浏览器里写 notebook
- 风险: 修改
- 工具: jupyter
- 格: 日常

### 通用
- 命令: jupyter
- 用法: `jupyter lab` / `jupyter notebook`
- 示例: `jupyter lab`
- 拆解: `lab` 新界面; `notebook` 经典界面; 启动后终端会一直占着，Ctrl+C 两次停止
- 撤销: 在终端按 Ctrl+C 停止服务
- 踩坑: 会占住终端，ibox 只给复制；正在运行的服务用 `jupyter server list` 看
