# 装软件（winget）

## 看装了哪些软件
- id: winget-list
- 别名: 装了哪些软件,已安装软件,软件列表,installed apps
- 作用: 列出这台电脑装过的软件和版本（包括不是用 winget 装的）
- 风险: 只读
- 工具: winget
- 格: 状态

### win
- 命令: winget
- 用法: `winget list [关键词]`
- 示例: `winget list --accept-source-agreements`
- 拆解: `winget list` 读系统的安装登记，再和软件源对照; `--accept-source-agreements` 首次使用时自动接受软件源条款，不然会停下来问
- 踩坑: ID 一列显示 `ARP\…` 或 `MSIX\…` 的是 winget 源里找不到的软件，不能用 winget 升级

### mac
- 命令: brew
- 用法: brew list
- 示例: `brew list --versions`

## 搜索可安装的软件
- id: winget-search
- 别名: 搜索软件,找软件包,winget search,有没有这个软件
- 作用: 在软件源里按名字找软件，拿到准确的 ID
- 风险: 只读
- 工具: winget
- 格: 定位

### win
- 命令: winget
- 用法: `winget search <关键词>` / `winget show --id <ID>`
- 示例: `winget search <关键词> --accept-source-agreements`
- 拆解: `search` 按名字、ID、标签搜; `show --id` 看一个包的发布者、主页、安装器网址
- 踩坑: 同名软件可能有好几个，认准发布者再装

### mac
- 命令: brew
- 用法: brew search <关键词>
- 示例: `brew search <关键词>`

## 用命令安装软件
- id: install-app
- 别名: 装软件,安装软件,装个新软件,winget install,包管理
- 作用: 按 ID 精确安装一个软件（命令行版的应用商店）
- 风险: 修改
- 工具: winget
- 格: 日常
- 常用: 是

### win
- 命令: winget
- 用法: `winget install --id <ID> -e`
- 示例: `winget install --id <ID> -e`
- 拆解: `--id` 按 ID 装，不按名字猜; `-e` 精确匹配，避免装到名字相近的另一个软件; `--scope user` 只给当前用户装，多数不用管理员
- 撤销: `winget uninstall --id <ID> -e`
- 踩坑: 安装器自己弹的 UAC 要手动点；装完新开终端，PATH 才有新命令

### mac
- 命令: brew
- 用法: brew install <包> ; brew install --cask <应用>
- 示例: `brew install <包>`

## 升级软件
- id: winget-upgrade
- 别名: 升级软件,更新软件,winget upgrade,软件有更新吗
- 作用: 看哪些软件有新版本，并升级
- 风险: 修改
- 工具: winget
- 格: 日常

### win
- 命令: winget
- 用法: `winget upgrade` 看可升级的；`winget upgrade --id <ID> -e` 升级一个
- 示例: `winget upgrade --id <ID> -e`
- 拆解: 不带参数的 `winget upgrade` 只列出有更新的软件; `--id <ID> -e` 只升级这一个; `--all` 全部升级（不建议闭眼用）
- 撤销: winget 不能回退版本；要旧版用 `winget install --id <ID> -e --version <旧版本号> --force`
- 踩坑: 开着的软件要先关掉；有些软件自带更新器，用 winget 升级可能和它打架

## 卸载软件
- id: winget-uninstall
- 别名: 卸载软件,删除软件,winget uninstall
- 作用: 用命令卸载一个软件
- 风险: 危险
- 工具: winget
- 格: 清理

### win
- 命令: winget
- 用法: `winget uninstall --id <ID> -e`
- 示例: `winget uninstall --id <ID> -e`
- 拆解: `uninstall` 调用软件自己登记的卸载程序; `--id <ID> -e` 精确指定，避免卸错
- 撤销: 卸载前导出清单：`winget export -o "$HOME\winget-backup.json"`，之后能重装（但设置和数据不一定能回来）
- 踩坑: 用户数据通常留在 AppData 里；想彻底清理残留用 iBox 的「根系探测器」先看看留下了什么

## 导出软件清单（换电脑、重装前）
- id: winget-export
- 别名: 导出软件清单,备份软件列表,换电脑装软件,winget export,winget import
- 作用: 把装过的软件导出成 JSON，换电脑后一条命令全部装回
- 风险: 修改
- 工具: winget
- 格: 撤销

### win
- 命令: winget
- 用法: `winget export -o <文件.json>` / `winget import -i <文件.json>`
- 示例: `winget export -o "$HOME\winget-apps.json" --accept-source-agreements`
- 拆解: `export -o` 写出清单; `import -i` 照清单逐个安装; 只会导出 winget 源里能找到的软件
- 撤销: 产物是一个新文件，不要了删掉即可
- 踩坑: 导出的是「装了什么」，不含软件设置

## winget 配置和日志在哪
- id: winget-settings
- 别名: winget配置,winget日志,winget源,winget设置
- 作用: 看 winget 版本、软件源、日志与设置文件位置（装失败时查日志）
- 风险: 只读
- 工具: winget
- 格: 配置

### win
- 命令: winget
- 用法: `winget --info` / `winget source list`
- 示例: `winget --info`
- 拆解: `--info` 版本、日志目录、设置文件位置; `source list` 软件源（winget 官方源与微软商店）
- 踩坑: 源坏了（报找不到包）用 `winget source reset --force`（要管理员）
