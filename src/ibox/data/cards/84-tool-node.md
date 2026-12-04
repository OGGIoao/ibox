# Node（node / npm / npx / bun）

## Node 版本和安装位置
- id: node-where
- 别名: node版本,node装在哪,npm版本,node -v
- 作用: 看 node、npm 的版本和安装位置
- 风险: 只读
- 工具: node
- 格: 定位

### 通用
- 命令: node, npm
- 用法: `node -v` / `npm -v` / `where.exe node`
- 示例: `node -v; npm -v`
- 拆解: `node -v` Node 运行时版本; `npm -v` 包管理器版本，跟着 Node 一起装的
- 踩坑: 用 nvm 管理时，切换版本后全局装的命令要重装

## npm 全局包装在哪、装了哪些
- id: npm-global-list
- 别名: 全局包,npm全局包,npm ls -g,全局命令在哪,npm prefix
- 作用: 看全局装了哪些命令行工具、它们装在哪个目录
- 风险: 只读
- 工具: npm
- 格: 状态

### 通用
- 命令: npm
- 用法: `npm ls -g --depth=0` / `npm prefix -g`
- 示例: `npm ls -g --depth=0`
- 拆解: `ls -g` 列出全局包; `--depth=0` 只看顶层，不展开依赖; `npm prefix -g` 全局目录（Windows 默认 %APPDATA%\npm）
- 踩坑: 这个目录必须在 PATH 里，全局命令才能直接敲

## 全局安装 Node 命令行工具
- id: npm-global
- 别名: 全局装包,安装npm包,装cli工具,npm install -g
- 作用: 用 npm 全局安装一个命令行工具（claude、codex 等都是这么装的）
- 风险: 修改
- 工具: npm
- 格: 日常

### 通用
- 命令: npm
- 用法: `npm install -g <包>`
- 示例: `npm install -g <包>`
- 拆解: `install -g` 装到全局目录，命令到处可用; `<包>@latest` 升级到最新
- 撤销: `npm uninstall -g <包>`（ibox 只给复制）
- 踩坑: 若提示「禁止运行脚本」，是 npm.ps1 被执行策略拦了，可改用 `npm.cmd install -g <包>`

## 装项目依赖、运行脚本
- id: npm-project
- 别名: npm install,npm run,装依赖,运行项目,npm ci
- 作用: 按 package.json 装依赖，运行项目里定义的脚本
- 风险: 修改
- 工具: npm
- 格: 日常

### 通用
- 命令: npm
- 用法: `npm install` / `npm ci` / `npm run <脚本>`
- 示例: `npm ci`
- 拆解: `npm install` 装依赖，可能更新 package-lock.json; `npm ci` 严格按锁文件装，先清空 node_modules; `npm run dev` 运行 package.json 里 scripts 的 dev
- 撤销: 依赖都在 node_modules，删掉重装即可；锁文件被改了可以 `git restore package-lock.json`
- 踩坑: 看有哪些脚本：`npm run` 不带参数

## npx：不安装直接运行一个包
- id: npx
- 别名: npx,临时运行,不安装运行
- 作用: 临时下载并运行一个 npm 包里的命令，用完不留全局安装
- 风险: 修改
- 工具: npx
- 格: 日常

### 通用
- 命令: npx
- 用法: `npx <包> [参数]`
- 示例: `npx <包> --help`
- 拆解: `npx` 先找本地 node_modules，找不到就临时下载; `-y` 不询问直接下载
- 撤销: 临时下载的包在 npm 缓存里，`npm cache verify` 会整理
- 踩坑: 会运行网上下载的代码，只对信任的包用

## npm 缓存与配置
- id: npm-cache
- 别名: npm缓存,npm配置,npmrc,npm源,npm镜像
- 作用: 看 npm 用的镜像源、配置文件、缓存目录
- 风险: 只读
- 工具: npm
- 格: 配置

### 通用
- 命令: npm
- 用法: `npm config list` / `npm config get registry` / `npm config get cache`
- 示例: `npm config list`
- 拆解: `config list` 生效的配置及来自哪个 .npmrc; `registry` 包从哪里下载; `cache` 缓存目录
- 踩坑: 换国内源 `npm config set registry https://registry.npmmirror.com`（修改）；清缓存 `npm cache clean --force` 只给复制

## node_modules 占了多少空间
- id: node-modules-size
- 别名: node_modules太大,清理node_modules,前端项目占空间
- 作用: 找出当前目录下各项目的 node_modules 有多大（清理旧项目前先量）
- 风险: 只读
- 工具: node
- 格: 清理

### win
- 命令: Get-ChildItem, Measure-Object
- 用法: 量完再决定删哪个；删掉后在项目里 `npm ci` 就能装回来
- 示例: `Get-ChildItem -Directory -Recurse -Filter node_modules -Depth 3 -ErrorAction SilentlyContinue | Where-Object { $_.FullName -notmatch 'node_modules.+node_modules' } | ForEach-Object { [pscustomobject]@{ 位置 = $_.FullName; MB = [math]::Round((Get-ChildItem $_.FullName -Recurse -File -Force -ErrorAction SilentlyContinue | Measure-Object Length -Sum).Sum / 1MB) } } | Sort-Object MB -Descending`
- 拆解: `-Filter node_modules -Depth 3` 往下三层找名叫 node_modules 的文件夹; `-notmatch 'node_modules.+node_modules'` 去掉嵌套在里面的; `/ 1MB` 换算成 MB
- 踩坑: 文件多时要跑一会儿；删除用资源管理器，命令行删 node_modules 可能遇到路径过长

## bun：版本与常用命令
- id: bun-basics
- 别名: bun,bun版本,bun install,bun run
- 作用: 用 bun 装依赖、运行脚本（兼容 package.json，速度快）
- 风险: 只读
- 工具: bun
- 格: 定位

### 通用
- 命令: bun
- 用法: `bun --version` / `bun install` / `bun run <脚本>` / `bunx <包>`
- 示例: `bun --version`
- 拆解: `bun install` 装依赖，生成 bun.lock; `bun run` 运行脚本或 .ts 文件; `bunx` 相当于 npx
- 踩坑: 同一项目别混用 npm 和 bun 两种锁文件；bun 装在 `~\.bun\bin`
