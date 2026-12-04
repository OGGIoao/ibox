# SSH 远程

## 远程登录另一台电脑
- id: ssh
- 别名: 远程登录,远程连接,ssh登录,连服务器,登录服务器,远程执行命令
- 作用: 登录远程主机执行命令（全程加密），所有远程操作的地基
- 风险: 修改
- 工具: ssh
- 格: 日常

### 通用
- 命令: ssh
- 用法: `ssh [选项] 用户@主机` ；只跑一条命令 `ssh 用户@主机 "命令"`
- 示例: `ssh <用户>@<主机>`
- 拆解: `用户@主机` 用哪个账号登录哪台机器; `-p 2222` 非默认端口; `-i 私钥` 指定密钥
- 撤销: 输入 `exit` 退出；在远程做的操作要在远程撤回
- 踩坑: 首次连接要确认主机指纹（输 yes）；连不上按三步查——网络通不通、22 端口开没开、认证对不对

## 生成 SSH 密钥
- id: ssh-keygen
- 别名: 生成密钥,ssh密钥,密钥对,ssh-keygen
- 作用: 生成一对 SSH 密钥（公钥 + 私钥），免密登录、GitHub 推送都用它
- 风险: 修改
- 工具: ssh-keygen
- 格: 配置

### 通用
- 命令: ssh-keygen
- 用法: `ssh-keygen -t ed25519 -C "<备注>"`
- 示例: `ssh-keygen -t ed25519 -C "<备注>"`
- 拆解: `-t ed25519` 推荐的算法; `-C` 备注，常写邮箱或机器名; 结果在 ~\.ssh\id_ed25519（私钥）和 id_ed25519.pub（公钥）
- 撤销: 新生成的两个文件删掉即可；已有同名密钥时它会先问是否覆盖，回答 n
- 踩坑: 私钥（没有 .pub 那个）永不外传；覆盖已有私钥会让用它登录的服务器全部连不上

## 看本机有哪些 SSH 密钥
- id: ssh-keys-list
- 别名: 我的ssh密钥,公钥在哪,ssh指纹,看公钥
- 作用: 列出 ~\.ssh 里的密钥和它们的指纹
- 风险: 只读
- 工具: ssh-keygen
- 格: 定位

### win
- 命令: Get-ChildItem, ssh-keygen
- 用法: `Get-ChildItem "$HOME\.ssh"` / `ssh-keygen -lf <公钥文件>`
- 示例: `Get-ChildItem "$HOME\.ssh" | Select-Object Name, Length, LastWriteTime`
- 拆解: `id_*.pub` 公钥，可以给别人; `known_hosts` 连过的主机指纹; `config` 主机别名配置; `ssh-keygen -lf` 显示指纹，和 GitHub 设置页里的对照
- 踩坑: 私钥文件权限太宽时 OpenSSH 会拒绝使用

## 设置 SSH 免密登录
- id: ssh-copy-id
- 别名: 装公钥,配置免密,免密登录,拷贝公钥
- 作用: 把本地公钥追加到远端 authorized_keys，以后登录不用密码
- 风险: 修改
- 工具: ssh
- 格: 配置

### win
- 命令: ssh
- 用法: `Get-Content "$HOME\.ssh\id_ed25519.pub" | ssh <用户>@<主机> "mkdir -p ~/.ssh && cat >> ~/.ssh/authorized_keys"`
- 示例: `Get-Content "$HOME\.ssh\id_ed25519.pub" | ssh <用户>@<主机> "mkdir -p ~/.ssh && cat >> ~/.ssh/authorized_keys"`
- 拆解: `Get-Content … .pub` 读出公钥; `| ssh … "…"` 交给远端执行; `cat >> ~/.ssh/authorized_keys` 追加到允许登录的公钥列表
- 撤销: 登录远端，在 ~/.ssh/authorized_keys 里删掉那一行
- 踩坑: Windows 没有 ssh-copy-id；目标是 Windows 管理员账户时公钥要放 `C:\ProgramData\ssh\administrators_authorized_keys`

### mac
- 命令: ssh-copy-id
- 用法: ssh-copy-id <用户>@<主机>
- 示例: `ssh-copy-id <用户>@<主机>`

## 给常用服务器起短名
- id: ssh-config
- 别名: 主机别名,ssh配置,简化ssh,跳板机配置
- 作用: 在 ~\.ssh\config 给主机起短名，省去每次敲 IP、端口、用户名
- 风险: 只读
- 工具: ssh
- 格: 配置

### 通用
- 命令: ssh
- 用法: 编辑 `~\.ssh\config`，一台主机一个 `Host` 块；`ssh -G <短名>` 查看最终生效的配置
- 示例: `ssh -G <短名>`
- 拆解: `Host lab` 短名; `HostName` 真实地址; `User` 用户名; `Port` 端口; `IdentityFile` 用哪把私钥; `ssh -G` 只解析配置不连接
- 踩坑: 用记事本保存时别被加上 .txt 后缀

## 在两台电脑之间拷文件
- id: scp
- 别名: 跨机复制,复制到服务器,传文件,传到另一台电脑,传到另一台机器,发文件到服务器,把文件传到另一台机器
- 作用: 一条命令在两台机器之间拷贝文件
- 风险: 修改
- 工具: scp
- 格: 日常

### 通用
- 命令: scp
- 用法: `scp [选项] 源 目标`（远端写作 `用户@主机:路径`）
- 示例: `scp <本地文件> <用户>@<主机>:<远程目录>`
- 拆解: `用户@主机:路径` 冒号后面是远端路径; `-r` 拷贝整个文件夹; `-P` 端口（大写 P）
- 撤销: 拷过去的是新文件，在目标机器上删掉即可；同名文件会被直接覆盖
- 踩坑: 大量文件、断点续传用 rsync 或 sftp；路径有空格要加引号

## 交互式上传 / 下载文件（SFTP）
- id: sftp
- 别名: 上传下载,远程文件,交互传输,sftp
- 作用: 基于 SSH 的交互式文件传输，可浏览、上传、下载
- 风险: 修改
- 工具: sftp
- 格: 日常

### 通用
- 命令: sftp
- 用法: `sftp 用户@主机` → 进入 `sftp>` 提示符
- 示例: `sftp <用户>@<主机>`
- 拆解: `ls` 看远端; `lls` 看本地; `get` 下载; `put` 上传; `bye` 退出
- 撤销: 上传的文件在远端 `rm` 删掉
- 踩坑: 交互程序，ibox 只给复制

## 记住 SSH 密钥密码，不用每次输
- id: ssh-agent
- 别名: 密钥代理,免重复输密码,记住密钥,ssh-add
- 作用: 让 ssh-agent 记住解锁后的私钥，之后不再每次输密码
- 风险: 修改
- 工具: ssh-add
- 格: 配置

### win
- 命令: Set-Service, Start-Service, ssh-add
- 用法: 管理员：`Get-Service ssh-agent | Set-Service -StartupType Automatic; Start-Service ssh-agent`；然后 `ssh-add`
- 示例: `ssh-add -l`
- 拆解: `ssh-agent` 服务默认禁用，要先改成自动; `ssh-add` 加载默认私钥; `ssh-add -l` 看已加载哪些
- 撤销: `ssh-add -D` 清空已加载的密钥；服务改回 `Set-Service ssh-agent -StartupType Disabled`
- 踩坑: Git for Windows 自带另一个 ssh，和系统的 agent 不通；让 git 用系统 ssh：`git config --global core.sshCommand C:/Windows/System32/OpenSSH/ssh.exe`

## 让别的电脑能 SSH 连进来
- id: ssh-server
- 别名: 开启ssh,开sshd,openssh server,windows被远程,装sshd
- 作用: 在这台 Windows 上装好并启动 OpenSSH 服务端
- 风险: 修改
- 工具: ssh
- 格: 配置

### win
- 命令: Add-WindowsCapability, Start-Service, Set-Service
- 用法: 管理员 PowerShell：先装功能，再启动并设为自启
- 示例: `Add-WindowsCapability -Online -Name OpenSSH.Server~~~~0.0.1.0`
- 拆解: `Add-WindowsCapability` 安装可选功能; `Start-Service sshd` 启动; `Set-Service sshd -StartupType Automatic` 开机自启; `Get-Service sshd` 查状态
- 撤销: `Stop-Service sshd; Set-Service sshd -StartupType Disabled`；卸载用 `Remove-WindowsCapability -Online -Name OpenSSH.Server~~~~0.0.1.0`
- 踩坑: 默认登录 shell 是 cmd；防火墙要放行 22 端口；只在可信网络开启

### mac
- 命令: systemsetup
- 用法: 系统设置 → 通用 → 共享 → 远程登录
- 示例: `sudo systemsetup -setremotelogin on`
