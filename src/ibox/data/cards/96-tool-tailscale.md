# Tailscale 内网

## 查看 Tailscale 连接状态
- id: tailscale
- 别名: tailscale状态,虚拟内网,异地组网,组网设备,tailscale status
- 作用: 看已组网的设备、各自的 100.x 地址和在不在线
- 风险: 只读
- 工具: tailscale
- 格: 状态

### 通用
- 命令: tailscale
- 用法: `tailscale status` / `tailscale ip -4`
- 示例: `tailscale status`
- 拆解: `status` 列出设备和地址; `ip -4` 本机的虚拟 IP; `netcheck` 看能不能直连、走了哪个中继
- 踩坑: 组网只负责「路通」，连上后目标机还要自己开着 SSH/RDP 服务

## 本机的 Tailscale 地址
- id: tailscale-ip
- 别名: tailscale地址,tailscale ip,100开头的地址,本机虚拟ip
- 作用: 看这台电脑在 Tailscale 内网里的地址和版本
- 风险: 只读
- 工具: tailscale
- 格: 定位

### 通用
- 命令: tailscale
- 用法: `tailscale ip -4` / `tailscale version`
- 示例: `tailscale ip -4`
- 拆解: `ip -4` 只要 IPv4 的 100.x 地址; `version` 客户端版本
- 踩坑: 别的设备连你时用这个地址，或用 MagicDNS 的机器名

## 连接或断开 Tailscale
- id: tailscale-up
- 别名: 连接tailscale,断开tailscale,tailscale up,内网穿透
- 作用: 登录并加入内网，或临时断开
- 风险: 修改
- 工具: tailscale
- 格: 日常

### 通用
- 命令: tailscale
- 用法: `tailscale up` / `tailscale down`
- 示例: `tailscale up`
- 拆解: `up` 连接（首次会打开浏览器登录）; `down` 断开但保留登录; `logout` 彻底退出
- 撤销: `tailscale down` 断开
- 踩坑: 企业网络拦 UDP 时会走 DERP 中继，变慢
