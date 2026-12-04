# 显卡（nvidia-smi）

## 显卡状态一览
- id: gpu-status
- 别名: 显卡占用,显存占用,gpu使用率,nvidia-smi,显卡温度
- 作用: 看 N 卡的型号、驱动、显存占用、利用率和温度
- 风险: 只读
- 工具: nvidia-smi
- 格: 状态

### win
- 命令: nvidia-smi
- 用法: `nvidia-smi`
- 示例: `nvidia-smi --query-gpu=name,driver_version,memory.used,memory.total,utilization.gpu,temperature.gpu --format=csv`
- 拆解: `--query-gpu=` 只取想要的字段; `memory.used / memory.total` 已用和总显存; `utilization.gpu` GPU 利用率; `--format=csv` 逗号分隔
- 踩坑: 只支持 NVIDIA；表格右上角的 CUDA Version 是驱动最高支持的版本，不是你装的 CUDA 工具包版本

## 哪些程序在用显卡
- id: gpu-procs
- 别名: 谁在用显卡,显存被谁占了,gpu进程
- 作用: 列出正在用 GPU 计算的进程和各自占的显存
- 风险: 只读
- 工具: nvidia-smi
- 格: 状态

### win
- 命令: nvidia-smi
- 用法: `nvidia-smi --query-compute-apps=pid,process_name,used_memory --format=csv`
- 示例: `nvidia-smi --query-compute-apps=pid,process_name,used_memory --format=csv`
- 拆解: `--query-compute-apps` 计算类进程（CUDA、PyTorch）; `used_memory` 每个进程占的显存
- 踩坑: Windows 的 WDDM 模式下显存一栏常显示 N/A；图形程序不一定出现在这里

## 显卡驱动版本与 nvidia-smi 在哪
- id: gpu-driver
- 别名: 显卡驱动版本,nvidia驱动,nvidia-smi在哪,驱动装没装
- 作用: 看 NVIDIA 驱动版本、nvidia-smi 的位置，以及系统认到的显卡
- 风险: 只读
- 工具: nvidia-smi
- 格: 定位

### win
- 命令: nvidia-smi, where.exe
- 用法: `where.exe nvidia-smi` / `nvidia-smi -L`
- 示例: `where.exe nvidia-smi; nvidia-smi -L`
- 拆解: `where.exe nvidia-smi` 驱动装好后它在 C:\Windows\System32; `-L` 列出每块 GPU 的编号、型号和 UUID
- 踩坑: 更新驱动用 NVIDIA App 或官网安装包；装完要重启，nvidia-smi 才会显示新版本

## 持续监控显卡
- id: gpu-watch
- 别名: 实时看显卡,显卡监控,gpu监控
- 作用: 每秒刷新一次显卡状态（训练模型时盯着显存）
- 风险: 只读
- 工具: nvidia-smi
- 格: 日常

### win
- 命令: nvidia-smi
- 用法: `nvidia-smi -l 1`
- 示例: `nvidia-smi -l 1` → Ctrl+C 退出
- 拆解: `-l 1` 每 1 秒刷新; `dmon` 子命令输出更紧凑
- 踩坑: 会一直占住终端，ibox 只给复制

## CUDA 版本对不上
- id: cuda-version
- 别名: cuda版本,nvcc版本,pytorch用不了gpu,cuda不可用
- 作用: 对照驱动支持的 CUDA、装的 CUDA 工具包和 PyTorch 用的 CUDA
- 风险: 只读
- 工具: nvidia-smi
- 格: 坑

### win
- 命令: nvidia-smi, python
- 用法: `nvidia-smi` 右上角；`nvcc --version`；`python -c "import torch; print(torch.version.cuda, torch.cuda.is_available())"`
- 示例: `nvidia-smi --query-gpu=driver_version --format=csv`
- 拆解: 驱动支持的 CUDA ≥ PyTorch 的 CUDA 才能用; `nvcc` 只有自己编译 CUDA 代码时才需要; `torch.cuda.is_available()` False 多半是装了 CPU 版 PyTorch
- 踩坑: PyTorch 自带 CUDA 运行时，不需要单独装 CUDA 工具包
