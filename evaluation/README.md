# AI 与白话检索评测

这些脚本用于研究检索效果，未接入产品菜单，也不执行命令卡里的任何命令。样本由人工编写，不能当作真实用户准确率。产品卡库与真实用户历史保持原样。

## 真实 AI 小样本试验（R3）

[研究记录与结果](../docs/research/2026-11-29-ai-intent-pilot.md)保存授权、边界、测量和源码阅读入口。[20 条人工样本](ai-intent-pilot.json)包括 16 条任务理解与 4 组演示结果；[试验入口](run_ai_intent_pilot.py)只通过已有 Anthropic 兼容接口发送这些样本，不调用产品执行器。

每次请求前先把次数写入指定目录，失败与中断都占额度，同一批最多 20 次且不自动重试；缺配置、接口失败、无效回答均明确记录，不回退关键词。固定模型、样本与提示词摘要，续跑不能更换它们。密钥只从环境读取，不保存接口地址或请求头；拒绝带凭据的 URL、远程明文 HTTP 和重定向。

本轮有费用的真实测试已获单独授权；重新开一批测试不自动继承本轮额度。原始请求、回答、耗时和接口报告的用量保存在 `build/ai-intent-pilot-2026-11-29/`，不随代码提交。以下命令只重算已有报告与运行模拟测试，**不会调用模型**：

```powershell
python evaluation/run_ai_intent_pilot.py --summarize --output-dir build/ai-intent-pilot-2026-11-29
python -m unittest discover -s evaluation -p test_ai_intent_pilot.py -v
```

程序检查任务、参数与结构化事实，中文解释还需人工核对；不能用 JSON 合法代替“说对了”。[本轮测量摘要](results/2026-11-29-ai-intent-summary.json)保留实际失败和人工审核。正式 iBox 安装版仍未接入此模型接口。

[后续修正与复测准备](../docs/research/2026-11-29-ai-intent-pilot.md#后续修正离线验证完成真实复测待确认)保留单独的[20 条样本](ai-intent-followup.json)，用 `--suite followup` 选择。新的任务说明按当前任务隔离，支持携带固定演示前文，输出校验会拒绝丢失任务、夹带旧参数、截断响应与返回模型名称不一致。17 项离线检查通过；真实复测尚未进行，不能沿用已用尽的上一批额度。新提示不能续写第一轮目录，原测量成绩保持原样。

## 本地检索试验（R1）

- [试验样本](plain-language-pilot.json)：84 条有期望任务的输入、10 条需澄清输入、10 条未支持输入。
- [检索评测](run_search_pilot.py)：只用 Python 标准库，记录候选、实际语义使用状态和延迟。
- [CPU 训练负载](cpu_training_fixture.py)：仅使用本机已有 NumPy，在合成数据上执行限时线性回归训练；请求两个 BLAS 线程，不代表 GPU 深度学习训练。
- [2026-11-25 测量摘要](results/2026-11-25-summary.json)与[研究记录](../docs/research/2026-11-25-semantic-pilot.md)。

输出路径必须指定，已有结果不会覆盖。建议放到项目中已被 Git 忽略的 `build/semantic-evaluation/`，避免把模型或大量原始输出混入仓库。

```powershell
python evaluation/run_search_pilot.py --mode lexical --phase idle --output build/semantic-evaluation/new-lexical.json
```

本次使用的便携环境位于 `E:\iBox-Evaluation`，Ollama 为 0.40.18，模型为 bge-m3:567m，模型文件与 manifest 标识见测量摘要。运行包和模型已校验，下载临时件已清理；环境为评测用途，不设开机自启、不改全局 PATH，评测结束后服务已停止。

若要重复测量，可以在单独的 PowerShell 窗口启动该服务。以下变量只作用于这个终端及其子进程。

```powershell
$env:OLLAMA_HOST = '127.0.0.1:11435'
$env:OLLAMA_MODELS = 'E:\iBox-Evaluation\models'
$env:OLLAMA_NO_CLOUD = '1'
$env:OLLAMA_NUM_PARALLEL = '1'
$env:OLLAMA_MAX_LOADED_MODELS = '1'
& 'E:\iBox-Evaluation\ollama-0.40.18\ollama.exe' serve
```

在另一个终端从本仓库运行语义评测，结束后在服务终端按 Ctrl+C。

```powershell
python evaluation/run_search_pilot.py --mode semantic --phase idle --model bge-m3:567m --base http://127.0.0.1:11435 --output build/semantic-evaluation/new-semantic.json
```

训练并发需先启动并说明实际负载，再用 `--phase training --workload "负载说明"`。只填写这个参数不能证明正在训练；脚本保留描述和 GPU 快照，具体证据需另附。服务失联测量不会主动关闭用户的模型服务，发现服务仍可连接会拒绝该状态标记。

R1 的 `run_search_pilot.py` 不包含云端模型请求，只有回环地址可用。R3 的云端调用单独按上方授权边界处理。未经测量的 GPU 训练并发不应从 CPU 结果外推。
