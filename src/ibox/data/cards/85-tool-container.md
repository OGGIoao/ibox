# 容器与 WSL（docker / compose / kubectl / wsl）

## Docker 在不在运行、什么版本
- id: docker-info
- 别名: docker版本,docker在运行吗,docker info,docker desktop
- 作用: 看 Docker 客户端和引擎的版本，以及引擎有没有启动
- 风险: 只读
- 工具: docker
- 格: 定位

### 通用
- 命令: docker
- 用法: `docker version` / `docker info`
- 示例: `docker version`
- 拆解: `Client` 命令行这一端; `Server` 引擎那一端，报错连不上说明 Docker Desktop 没启动; `docker info` 存储位置、容器数、镜像数
- 踩坑: Windows 上引擎跑在 WSL2 里，Docker Desktop 关了命令就用不了

## 列出容器
- id: docker-ps
- 别名: docker容器,正在运行的容器,docker ps,容器列表
- 作用: 看有哪些容器、在不在运行、映射了哪些端口
- 风险: 只读
- 工具: docker
- 格: 状态

### 通用
- 命令: docker
- 用法: `docker ps` / `docker ps -a`
- 示例: `docker ps -a --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"`
- 拆解: `-a` 连已停止的也列; `--format "table …"` 只要名字、状态、端口三列; `0.0.0.0:8080->80/tcp` 本机 8080 转到容器里的 80
- 踩坑: 端口被占用导致容器起不来时，查「端口被谁占用」

## 看容器日志
- id: docker-logs
- 别名: 容器日志,docker logs,容器报错
- 作用: 看一个容器最近输出了什么（启动失败先看这个）
- 风险: 只读
- 工具: docker
- 格: 状态

### 通用
- 命令: docker
- 用法: `docker logs --tail 100 <容器>` / 实时跟踪加 `-f`
- 示例: `docker logs --tail 100 <容器>`
- 拆解: `--tail 100` 最后 100 行; `-f` 持续跟踪（会占住终端）; `--since 10m` 最近 10 分钟
- 踩坑: 容器名在 `docker ps -a` 的 NAMES 列

## 镜像和磁盘占用
- id: docker-df
- 别名: docker占空间,docker镜像,docker system df,docker images
- 作用: 看镜像、容器、数据卷、构建缓存各占多少磁盘
- 风险: 只读
- 工具: docker
- 格: 清理

### 通用
- 命令: docker
- 用法: `docker system df` / `docker images`
- 示例: `docker system df`
- 拆解: `Images` 镜像; `Containers` 容器可写层; `Local Volumes` 数据卷（数据库数据常在这里）; `RECLAIMABLE` 能清掉多少
- 踩坑: Windows 上这些都在一个 WSL 虚拟磁盘（ext4.vhdx）里，清理后虚拟磁盘不会自动缩小

## 启动、停止、删除容器
- id: docker-container
- 别名: 停止容器,删除容器,启动容器,docker stop,docker rm
- 作用: 停掉、重启或删除一个容器
- 风险: 修改
- 工具: docker
- 格: 日常

### 通用
- 命令: docker
- 用法: `docker stop <容器>` / `docker start <容器>` / `docker rm <容器>`
- 示例: `docker stop <容器>`
- 拆解: `stop` 先发退出信号，10 秒后强停; `start` 启动已存在的容器; `rm` 删除已停止的容器（数据卷保留）
- 撤销: stop 的用 start 恢复；rm 的容器可以用原来的 run 或 compose 命令重建，容器里没挂卷的数据会丢
- 踩坑: `docker rm -f` 直接强删运行中的容器，ibox 只给复制

## 清理不用的镜像和缓存
- id: docker-prune
- 别名: docker清理,docker prune,清理镜像,释放docker空间
- 作用: 删掉悬空镜像、停止的容器和构建缓存，释放磁盘
- 风险: 危险
- 工具: docker
- 格: 清理

### 通用
- 命令: docker
- 用法: `docker system prune`（加 `-a` 连没被使用的镜像一起删，加 `--volumes` 连数据卷）
- 示例: `docker system prune`
- 拆解: `system prune` 停止的容器、没被引用的网络、悬空镜像、构建缓存; `-a` 所有没被容器使用的镜像; `--volumes` 数据卷——数据库数据会没
- 撤销: 删掉的镜像能重新拉取；数据卷删了找不回。先 `docker system df -v` 看清楚，重要数据卷先备份
- 踩坑: 千万别随手加 `--volumes`

## docker compose：起、停、看状态
- id: compose
- 别名: docker compose,compose up,compose down,多容器启动
- 作用: 按 compose.yaml 一次启动或停止一组容器
- 风险: 修改
- 工具: docker
- 格: 日常

### 通用
- 命令: docker
- 用法: `docker compose up -d` / `docker compose ps` / `docker compose down`
- 示例: `docker compose ps`
- 拆解: `up -d` 后台启动; `ps` 这组容器的状态（只读）; `down` 停止并删除容器和网络，数据卷保留; `logs --tail 50` 看日志
- 撤销: down 之后再 up 就回来了（数据卷没删的话）
- 踩坑: `down -v` 会删数据卷，ibox 只给复制；要在 compose.yaml 所在目录运行

## kubectl：当前连的是哪个集群
- id: kubectl-context
- 别名: kubectl上下文,当前集群,kubeconfig,k8s集群
- 作用: 看 kubectl 现在操作的是哪个集群（动手前必看，避免误操作生产环境）
- 风险: 只读
- 工具: kubectl
- 格: 配置

### 通用
- 命令: kubectl
- 用法: `kubectl config get-contexts` / `kubectl config current-context`
- 示例: `kubectl config get-contexts`
- 拆解: `*` 当前上下文; `CLUSTER` 集群; `NAMESPACE` 默认命名空间; 配置文件在 `~\.kube\config`
- 踩坑: Docker Desktop 自带的 kubectl 默认指向 docker-desktop 集群；切换用 `kubectl config use-context <名字>`（修改）

## kubectl：看 Pod 状态
- id: kubectl-get
- 别名: 看pod,kubectl get pods,pod状态,k8s资源
- 作用: 列出 Pod 和它们的状态，查看某个资源的详情
- 风险: 只读
- 工具: kubectl
- 格: 状态

### 通用
- 命令: kubectl
- 用法: `kubectl get pods -A` / `kubectl describe pod <名字>`
- 示例: `kubectl get pods -A`
- 拆解: `get pods` 列 Pod; `-A` 所有命名空间; `describe` 详情和最近事件（起不来时看最下面的 Events）
- 踩坑: 集群没启动时会报连接被拒绝

## kubectl：删除资源
- id: kubectl-delete
- 别名: kubectl delete,删除pod,删除deployment
- 作用: 删除 Pod、Deployment 等资源
- 风险: 危险
- 工具: kubectl
- 格: 清理

### 通用
- 命令: kubectl
- 用法: `kubectl delete <类型> <名字> -n <命名空间>`
- 示例: `kubectl delete <类型> <名字> -n <命名空间> --dry-run=client`
- 拆解: `--dry-run=client` 只演练不执行; `-n` 命名空间，不写就是 default
- 撤销: 先导出：`kubectl get <类型> <名字> -n <命名空间> -o yaml > backup.yaml`，之后 `kubectl apply -f backup.yaml` 恢复
- 踩坑: 先确认 current-context；删 Deployment 管理的 Pod 会被自动重建

## WSL：装了哪些发行版
- id: wsl-list
- 别名: wsl列表,wsl版本,wsl -l -v,linux子系统
- 作用: 看装了哪些 Linux 发行版、是 WSL1 还是 WSL2、在不在运行
- 风险: 只读
- 工具: wsl
- 格: 状态

### win
- 命令: wsl
- 用法: `wsl -l -v` / `wsl --status`
- 示例: `wsl -l -v`
- 拆解: `-l -v` 列出发行版和版本; `*` 默认发行版; `STATE` Running / Stopped; `docker-desktop` 是 Docker 自己用的，别动
- 踩坑: 输出是 UTF-16，管道给 findstr 会乱码

## WSL：关闭、重启
- id: wsl-shutdown
- 别名: 关闭wsl,重启wsl,wsl --shutdown,wsl占内存
- 作用: 关掉所有 WSL 发行版，释放内存（vmmem 占内存很大时）
- 风险: 修改
- 工具: wsl
- 格: 日常

### win
- 命令: wsl
- 用法: `wsl --shutdown` / `wsl --terminate <发行版>`
- 示例: `wsl --shutdown`
- 拆解: `--shutdown` 关掉整个 WSL 虚拟机; `--terminate` 只停一个发行版
- 撤销: 下次运行 `wsl` 或打开 Docker Desktop 会自动启动
- 踩坑: 里面没保存的工作会丢；Docker 容器会一起停

## WSL：导出备份与注销
- id: wsl-backup
- 别名: wsl备份,wsl导出,wsl迁移,wsl注销,wsl --unregister
- 作用: 把一个发行版导出成 tar 备份；注销会彻底删掉它
- 风险: 危险
- 工具: wsl
- 格: 撤销

### win
- 命令: wsl
- 用法: 备份 `wsl --export <发行版> <备份.tar>`；删除 `wsl --unregister <发行版>`
- 示例: `wsl --unregister <发行版>`
- 拆解: `--export` 导出整个文件系统; `--import <名字> <目录> <备份.tar>` 恢复到任意盘; `--unregister` 删除发行版和里面所有文件
- 撤销: 先 `wsl --export <发行版> "D:\wsl-backup.tar"`，之后用 `wsl --import` 恢复
- 踩坑: unregister 不进回收站，没导出就找不回；迁移到别的盘就是 export + unregister + import

## WSL 配置文件
- id: wsl-config
- 别名: wslconfig,wsl内存限制,wsl配置,.wslconfig
- 作用: 看 .wslconfig（限制 WSL 的内存、CPU）
- 风险: 只读
- 工具: wsl
- 格: 配置

### win
- 命令: Get-Content
- 用法: `Get-Content "$HOME\.wslconfig"`
- 示例: `Test-Path "$HOME\.wslconfig"`
- 拆解: `.wslconfig` 在用户目录，对所有发行版生效; `[wsl2]` 段里 `memory=8GB`、`processors=4` 限制资源
- 踩坑: 改完要 `wsl --shutdown` 才生效；发行版内部的设置在 /etc/wsl.conf
