# 本地大模型（ollama）

## 启动本地大模型服务
- id: ollama-serve
- 别名: 启动ollama,开ollama服务,ollama后台
- 作用: 启动 ollama 本地服务（默认监听 11434 端口），供本机程序调用
- 风险: 修改
- 工具: ollama
- 格: 日常

### 通用
- 命令: ollama
- 用法: `ollama serve`（装了桌面版时它通常已在托盘里自动运行）
- 示例: `ollama serve`
- 拆解: `serve` 前台运行服务，关掉窗口就停; `OLLAMA_HOST` 环境变量改监听地址; `OLLAMA_MODELS` 改模型存放位置
- 撤销: Ctrl+C 停止；托盘版右键退出
- 踩坑: 报端口 11434 被占用通常说明它本来就在跑

## 下载一个本地模型
- id: ollama-pull
- 别名: 下载模型,拉模型,装模型,ollama pull
- 作用: 从模型库拉取模型到本机
- 风险: 修改
- 工具: ollama
- 格: 日常

### 通用
- 命令: ollama
- 用法: `ollama pull <模型名>`
- 示例: `ollama pull <模型名>`
- 拆解: `<模型名>:<标签>` 例如 qwen2.5:7b，不写标签就是 latest
- 撤销: `ollama rm <模型名>` 删掉
- 踩坑: 中途断网重试即可续传；模型默认放在 `~\.ollama\models`，很占 C 盘

## 和本地模型对话
- id: ollama-run
- 别名: 跑模型,和模型对话,本地模型聊天,ollama run
- 作用: 进入模型对话（没有会自动先下载）
- 风险: 修改
- 工具: ollama
- 格: 日常

### 通用
- 命令: ollama
- 用法: `ollama run <模型名>`
- 示例: `ollama run <模型名>`
- 拆解: `run` 加载模型并进入对话; `/bye` 退出; `/show` 看模型信息
- 撤销: `/bye` 退出；`ollama stop <模型名>` 释放显存
- 踩坑: 交互程序，ibox 只给复制

## 看已下载的本地模型
- id: ollama-list
- 别名: ollama有哪些模型,模型列表,已装模型,ollama list
- 作用: 列出本机已下载的模型和大小
- 风险: 只读
- 工具: ollama
- 格: 状态

### 通用
- 命令: ollama
- 用法: `ollama list`
- 示例: `ollama list`
- 拆解: `NAME` 模型名:标签; `SIZE` 占用磁盘; `MODIFIED` 下载时间
- 踩坑: 服务没启动时会报连不上

## 看正在运行的模型
- id: ollama-ps
- 别名: 看运行中的模型,模型进程,ollama ps
- 作用: 看哪些模型已加载、占多少内存或显存
- 风险: 只读
- 工具: ollama
- 格: 状态

### 通用
- 命令: ollama
- 用法: `ollama ps`
- 示例: `ollama ps`
- 拆解: `PROCESSOR` 100% GPU 表示全在显卡上; `UNTIL` 闲置多久后自动卸载
- 踩坑: 不用时 `ollama stop <名>` 立刻释放

## 删除本地模型
- id: ollama-rm
- 别名: 删模型,删除模型,移除模型,ollama rm
- 作用: 删除本机模型，释放磁盘
- 风险: 危险
- 工具: ollama
- 格: 清理

### 通用
- 命令: ollama
- 用法: `ollama rm <模型名>`
- 示例: `ollama rm <模型名>`
- 拆解: `rm` 删除模型文件（共享的层不会删）
- 撤销: 删掉后只能重新 `ollama pull <模型名>` 下载
- 踩坑: 先 `ollama list` 确认名字和标签

## 用程序调用本地模型做向量化
- id: ollama-embed
- 别名: 向量化接口,embedding调用,文本转向量
- 作用: 用 HTTP 接口调用 ollama 把文本变成向量
- 风险: 修改
- 工具: ollama
- 格: 日常

### win
- 命令: Invoke-RestMethod
- 用法: `Invoke-RestMethod http://localhost:11434/api/embed -Method Post -Body '<JSON>'`
- 示例: `Invoke-RestMethod http://localhost:11434/api/embed -Method Post -Body '{"model":"<模型名>","input":"你好"}'`
- 拆解: `/api/embed` 向量化接口; `model` 用哪个嵌入模型; `input` 要转换的文本
- 撤销: 只是一次推理请求，不改动任何文件
- 踩坑: Windows PowerShell 5.1 里 `curl` 是 Invoke-WebRequest 的别名，照抄 mac 的 curl 命令会报错

## 查看模型的详细信息
- id: ollama-show
- 别名: 看模型详情,模型参数,模型信息,ollama show
- 作用: 看模型的参数量、上下文长度、模板
- 风险: 只读
- 工具: ollama
- 格: 定位

### 通用
- 命令: ollama
- 用法: `ollama show <模型名>`
- 示例: `ollama show <模型名>`
- 拆解: `parameters` 参数量; `context length` 上下文长度; `embedding length` 向量维度
- 踩坑: 名字带标签时要写全
