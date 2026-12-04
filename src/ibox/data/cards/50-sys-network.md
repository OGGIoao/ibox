# 网络与端口

## 查看端口被谁占用
- id: port-owner
- 别名: 查端口占用,端口被谁占用,谁占了端口,监听端口,端口被占用,port
- 作用: 查哪个程序在某个端口上等待连接
- 风险: 只读
- 格: 状态
- 常用: 是

### win
- 命令: Get-NetTCPConnection, Get-Process
- 用法: `Get-NetTCPConnection -LocalPort <端口> -State Listen`
- 示例: `Get-Process -Id (Get-NetTCPConnection -LocalPort 3000 -State Listen).OwningProcess`
- 拆解: `Get-NetTCPConnection` 列 TCP 连接; `-LocalPort 3000` 本机这一端的端口; `-State Listen` 只要「在等连接」的; `OwningProcess` 占着它的进程 PID
- 踩坑: 端口没人占用时会报错（这不是坏事）；老办法 `netstat -ano | findstr :3000`

### mac
- 命令: lsof
- 用法: lsof -i :<端口> ; lsof -iTCP -sTCP:LISTEN -n -P
- 示例: `lsof -i :3000`
- 踩坑: 查不到时可能需要 `sudo`

## 查看本机 IP 地址
- id: ip-address
- 别名: 我的ip地址,本机ip,ip是多少,局域网ip,ipconfig
- 作用: 看本机各网卡的 IP 地址、网关和 DNS
- 风险: 只读
- 格: 状态

### win
- 命令: Get-NetIPConfiguration, ipconfig
- 用法: `Get-NetIPConfiguration` / `ipconfig /all`
- 示例: `Get-NetIPConfiguration | Where-Object IPv4DefaultGateway | Select-Object InterfaceAlias, IPv4Address, IPv4DefaultGateway, DNSServer`
- 拆解: `Get-NetIPConfiguration` 每块网卡的地址配置; `Where-Object IPv4DefaultGateway` 只留真正在上网的那块; `DNSServer` 用哪台服务器解析域名
- 踩坑: 这是局域网地址（192.168.x / 10.x）；公网 IP 要问外面：`Invoke-RestMethod https://ifconfig.me/ip`

### mac
- 命令: ipconfig
- 用法: ipconfig getifaddr en0
- 示例: `ipconfig getifaddr en0`

## 测网络通不通
- id: ping
- 别名: ping不通,网络通不通,能不能连上,测试连通,ping
- 作用: 看能不能连到一台主机、延迟多少
- 风险: 只读
- 格: 状态

### win
- 命令: Test-Connection, ping
- 用法: `ping -n 4 <主机>` / `Test-Connection <主机> -Count 4`
- 示例: `ping -n 4 baidu.com`
- 拆解: `-n 4` 发 4 次就停（Windows 的 ping 默认也是 4 次）; `时间=` 往返延迟毫秒数; `TTL` 经过路由器的剩余跳数
- 踩坑: ping 不通不一定是断网，很多服务器禁 ping；测具体服务用「测某个端口能不能连」

### mac
- 命令: ping
- 用法: ping -c 4 <主机>
- 示例: `ping -c 4 baidu.com`

## 测某个端口能不能连上
- id: port-test
- 别名: 端口通不通,测试端口,telnet端口,端口能不能访问,test-netconnection
- 作用: 看从本机能不能连到另一台机器的某个端口（服务开没开、防火墙拦没拦）
- 风险: 只读
- 格: 状态

### win
- 命令: Test-NetConnection
- 用法: `Test-NetConnection <主机> -Port <端口>`
- 示例: `Test-NetConnection github.com -Port 443`
- 拆解: `Test-NetConnection` 网络诊断; `-Port 443` 试着建立 TCP 连接; `TcpTestSucceeded : True` 表示通
- 踩坑: 连不上会等很久才失败；通了只说明端口开着，不代表服务正常

### mac
- 命令: nc
- 用法: nc -vz <主机> <端口>
- 示例: `nc -vz github.com 443`

## 查域名解析到哪个 IP
- id: dns-lookup
- 别名: 域名解析,dns查询,nslookup,域名对应ip
- 作用: 查一个域名解析出哪些 IP（排查「网页打不开但能 ping IP」）
- 风险: 只读
- 格: 状态

### win
- 命令: Resolve-DnsName, nslookup
- 用法: `Resolve-DnsName <域名>`
- 示例: `Resolve-DnsName github.com`
- 拆解: `Resolve-DnsName` 用系统配置的 DNS 查询; `-Server 223.5.5.5` 指定用哪台 DNS 查，对比结果判断是不是本地 DNS 有问题
- 踩坑: 结果受 hosts 文件影响；代理软件开了 fake-ip 时会得到 198.18.x 这种地址

### mac
- 命令: dig
- 用法: dig <域名>
- 示例: `dig +short github.com`

## 清除 DNS 缓存
- id: dns-flush
- 别名: 清除dns缓存,刷新dns,flushdns,dns缓存
- 作用: 清掉本机缓存的域名解析结果（改了 hosts 或 DNS 不生效时）
- 风险: 修改
- 格: 撤销

### win
- 命令: Clear-DnsClientCache, ipconfig
- 用法: `ipconfig /flushdns`
- 示例: `ipconfig /flushdns`
- 拆解: `/flushdns` 清空 DNS 客户端缓存，下次访问重新查询
- 撤销: 不需要撤销，缓存会自动重新建立
- 踩坑: 浏览器自己也有 DNS 缓存，Chrome 要在 chrome://net-internals/#dns 里另清

### mac
- 命令: dscacheutil
- 用法: sudo dscacheutil -flushcache; sudo killall -HUP mDNSResponder
- 示例: `sudo dscacheutil -flushcache`

## 看哪些程序正在联网
- id: net-connections
- 别名: 哪个程序在联网,网络连接,正在连接,外连,netstat
- 作用: 列出已建立的网络连接，以及每条连接属于哪个程序
- 风险: 只读
- 格: 状态

### win
- 命令: Get-NetTCPConnection
- 用法: `Get-NetTCPConnection -State Established`
- 示例: `Get-NetTCPConnection -State Established | Select-Object LocalPort, RemoteAddress, RemotePort, @{n='程序';e={(Get-Process -Id $_.OwningProcess -ErrorAction SilentlyContinue).Name}} | Sort-Object 程序`
- 拆解: `-State Established` 只要已经连上的; `RemoteAddress` 对方地址; `@{n='程序';e={…}}` 用 PID 查出程序名
- 踩坑: UDP 不在这里（`Get-NetUDPEndpoint`）；一个程序连很多地址是正常的，浏览器尤其多

### mac
- 命令: lsof
- 用法: lsof -i -n -P | grep ESTABLISHED
- 示例: `lsof -i -n -P | grep ESTABLISHED`

## 追踪到目标经过哪些路由
- id: traceroute
- 别名: 路由追踪,tracert,traceroute,网络卡在哪
- 作用: 看数据包到目标一路经过哪些节点，判断卡在哪一段
- 风险: 只读
- 格: 坑

### win
- 命令: tracert, pathping
- 用法: `tracert -d -h 15 <主机>`
- 示例: `tracert -d -h 15 baidu.com`
- 拆解: `-d` 不反查主机名，快很多; `-h 15` 最多 15 跳; `* * *` 那一跳不回应，不一定是断点
- 踩坑: 要跑几十秒；中间几跳全是星号很常见，看最后能不能到达

## 查看代理设置
- id: proxy-show
- 别名: 代理设置,查看代理,系统代理,winhttp代理,终端代理
- 作用: 看系统代理、WinHTTP 代理和终端环境变量里的代理（「浏览器能上、终端不能上」时查）
- 风险: 只读
- 格: 配置

### win
- 命令: netsh, Get-ItemProperty
- 用法: `netsh winhttp show proxy` 与 `Get-ItemProperty 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Internet Settings' | Select-Object ProxyEnable, ProxyServer`
- 示例: `Get-ItemProperty 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Internet Settings' | Select-Object ProxyEnable, ProxyServer, AutoConfigURL`
- 拆解: `ProxyEnable` 1 表示开着系统代理; `ProxyServer` 代理地址; `AutoConfigURL` PAC 自动配置脚本
- 踩坑: git、npm、pip 不读系统代理，看的是 `HTTPS_PROXY` 环境变量或各自的配置

## 给终端设置代理
- id: proxy-set
- 别名: 终端走代理,设置代理,https_proxy,git代理
- 作用: 让命令行工具（git、npm、pip、curl）走本机代理
- 风险: 修改
- 格: 配置

### win
- 命令: $env:HTTPS_PROXY
- 用法: 当前窗口：`$env:HTTPS_PROXY = "http://127.0.0.1:<端口>"; $env:HTTP_PROXY = $env:HTTPS_PROXY`
- 示例: `$env:HTTPS_PROXY = "http://127.0.0.1:<端口>"; $env:HTTP_PROXY = $env:HTTPS_PROXY`
- 拆解: `HTTPS_PROXY` 大多数命令行工具认这个变量; `127.0.0.1:端口` 代理软件在本机开的端口，在它的设置里能看到
- 撤销: `Remove-Item Env:HTTPS_PROXY, Env:HTTP_PROXY` 或直接关掉这个窗口
- 踩坑: 只对当前窗口有效；git 也可以单独设 `git config --global http.proxy`，取消用 `--unset`

## 查看防火墙规则
- id: firewall-rules
- 别名: 防火墙规则,防火墙放行,入站规则,firewall
- 作用: 看哪些程序或端口被防火墙放行
- 风险: 只读
- 格: 状态

### win
- 命令: Get-NetFirewallRule, netsh
- 用法: `Get-NetFirewallRule -Enabled True -Direction Inbound -Action Allow`
- 示例: `Get-NetFirewallRule -Enabled True -Direction Inbound -Action Allow | Select-Object DisplayName, Profile | Sort-Object DisplayName`
- 拆解: `-Direction Inbound` 外面连进来的方向; `-Action Allow` 放行规则; `Profile` 规则对哪种网络生效（Domain / Private / Public）
- 踩坑: 规则对应的端口和程序在 `Get-NetFirewallPortFilter`、`Get-NetFirewallApplicationFilter`；新增放行用 `New-NetFirewallRule`（要管理员）

## 查看已保存的 Wi-Fi 和密码
- id: wifi-password
- 别名: 看wifi密码,wifi密码,保存的wifi,无线网络密码
- 作用: 列出连过的 Wi-Fi，看某个 Wi-Fi 保存的密码
- 风险: 只读
- 格: 状态

### win
- 命令: netsh
- 用法: `netsh wlan show profiles` 列出；`netsh wlan show profile name="<名称>" key=clear` 看密码
- 示例: `netsh wlan show profiles`
- 拆解: `wlan show profiles` 列出保存过的 Wi-Fi; `key=clear` 把密码以明文显示在「关键内容」一行
- 踩坑: 看密码要管理员；名称有空格时一定加引号

## 下载一个文件
- id: download-file
- 别名: 下载一个文件,命令行下载,wget,curl下载
- 作用: 用命令把网上的文件下载到本地
- 风险: 修改
- 格: 日常

### win
- 命令: curl.exe, Invoke-WebRequest
- 用法: `curl.exe -L -o <保存为> <网址>`
- 示例: `curl.exe -L -o <保存为> <网址>`
- 拆解: `curl.exe` 系统自带的真 curl; `-L` 跟随跳转（GitHub 下载链接都会跳）; `-o` 保存成什么文件名
- 撤销: 下载的是新文件，不要了删掉即可
- 踩坑: Windows PowerShell 5.1 里单写 `curl` 是 Invoke-WebRequest，参数完全不同；下载后用 Get-FileHash 校验

### mac
- 命令: curl
- 用法: curl -L -o <保存为> <网址>
- 示例: `curl -L -o <保存为> <网址>`

## 测网速（下载速度）
- id: speed-test
- 别名: 网速测试,测网速,下载速度,带宽
- 作用: 下载一个测速文件，看实际下载速度
- 风险: 只读
- 格: 状态

### win
- 命令: curl.exe
- 用法: `curl.exe -sS -o NUL -w "%{speed_download}" <测速文件地址>`
- 示例: `curl.exe -sS -o NUL -w "平均 %{speed_download} 字节/秒，用时 %{time_total} 秒" https://speed.cloudflare.com/__down?bytes=25000000`
- 拆解: `-o NUL` 下载内容直接丢掉，不占磁盘; `-w` 下完后打印统计; `speed_download` 平均每秒字节数，除以 125000 约等于 Mbps
- 踩坑: 测的是到这台服务器的速度，不代表全部网站；会消耗约 25MB 流量

## 查看 hosts 文件
- id: hosts-file
- 别名: hosts文件,看hosts,修改hosts,域名屏蔽
- 作用: 看本机手动指定的域名 → IP 映射（优先级高于 DNS）
- 风险: 只读
- 格: 配置

### win
- 命令: Get-Content
- 用法: `Get-Content "$env:SystemRoot\System32\drivers\etc\hosts"`
- 示例: `Get-Content "$env:SystemRoot\System32\drivers\etc\hosts" | Where-Object { $_ -notmatch '^\s*#' -and $_.Trim() }`
- 拆解: `drivers\etc\hosts` 系统 hosts 文件; `-notmatch '^\s*#'` 去掉注释行，只看生效的
- 踩坑: 修改需要以管理员身份打开记事本；改完执行一次「清除 DNS 缓存」

## 重置网络（最后手段）
- id: network-reset
- 别名: 重置网络,winsock重置,网络修复,netsh winsock reset
- 作用: 重置 Winsock 和 TCP/IP 设置（装过 VPN、代理软件后上不了网时的最后手段）
- 风险: 危险
- 格: 撤销

### win
- 命令: netsh
- 用法: `netsh winsock reset` 与 `netsh int ip reset`，之后重启
- 示例: `netsh winsock reset`
- 拆解: `winsock reset` 清掉第三方软件挂进网络栈的组件; `int ip reset` 把 TCP/IP 设置恢复默认
- 撤销: 不能撤销。先记下现有设置：`ipconfig /all > "$HOME\ipconfig-before.txt"`，手动配置过静态 IP 的要重设
- 踩坑: 会影响 VPN、代理软件，需要重装或重新配置；先试「清除 DNS 缓存」和重启路由器
