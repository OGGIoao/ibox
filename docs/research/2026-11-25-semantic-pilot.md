# R1｜白话检索评测与云端选项

日期为 2026-11-25，状态为 `Verification`。老李已同意固定候选模型在空闲、训练并发、服务失联三种状态的评测，并明确要求避免静默退回基础检索；同时询问云端方案是否值得。现已测量基础检索、本地语义空闲、受控 CPU 训练并发与服务失联，GPU 深度学习训练仍未覆盖。R1 为独立评测任务，M2.3 仍处于 Review，产品新阶段仍待确认。

| Boundary Gate | 本轮范围 |
| --- | --- |
| Goal | 用可重复的输入观察检索效果和失败表现，提供本地与云端选择依据。 |
| Non-Goal | 开通付费云资源、上传真实对话、安装训练框架、修改产品搜索接口或接入 Agent。 |
| Deliverables | 人工试验样本、仅标准库的评测脚本、实际测量记录和缺失条件。 |
| Technical Boundary | 复用现有 Windows 卡库、排序代码及本地 Ollama 方案，隔离用户配置；不执行任何卡片里的命令。 |
| Exit Criteria | 三状态分别记录真实测量或明确未测原因；候选模型身份、样本与卡库可核对；质量与延迟分开报告，未知不计为通过。 |

## 已交付的评测材料

- [人工试验样本](../../evaluation/plain-language-pilot.json)共 104 条，其中 80 条普通任务说法、4 条带否定约束的查询、10 条需澄清输入、10 条当前卡库未支持的输入。此集由本轮人工编写，不能代表真实用户分布，也不能替代独立验收样本。
- [评测脚本](../../evaluation/run_search_pilot.py)直接调用当前 `search.rank` 或 `search.search`，固定 Windows 平台、内置卡及独立配置目录。记录模型标识、样本／卡库摘要、每条候选、是否实际用到语义、是否有可见提示及延迟。
- 输出路径由 `--output` 指定，已有结果不覆盖。建议使用被 Git 忽略的 E 盘项目 `build/semantic-evaluation/`。向量缓存写入同目录内独立状态，不使用真实用户查询历史。

```powershell
python evaluation/run_search_pilot.py --mode lexical --phase idle --output build/semantic-evaluation/lexical-idle.json
python evaluation/run_search_pilot.py --mode offline --phase service-offline --output build/semantic-evaluation/service-offline.json
python evaluation/run_search_pilot.py --mode semantic --phase idle --model bge-m3:567m --output build/semantic-evaluation/semantic-idle.json
```

训练并发需在另一个终端先启动明确的训练任务，再加 `--phase training --workload "实际负载说明"`。脚本只记录操作者说明与 GPU 快照，不声称自行验证了训练步骤。本轮采用[限时 CPU 训练脚本](../../evaluation/cpu_training_fixture.py)提供实际训练证据。第一条模型请求与缓存冷启动应单独查看，预检耗时单列；单条检索的中位与 P95 不等于应用启动总耗时。

## 实际结果

当前关键词基线在 84 条已标注任务输入中，首条命中 51 条，前三候选命中 66 条。4 条否定约束中，有 2 条将用户明确排除的动作排在首位，例如「只看代码具体改了什么先不要提交」返回 `git-commit` 第一。仅返回卡片，评测未执行提交或删除动作。

真实服务失联状态下，104 条都未用到语义，检索返回了基础候选，搜索层没有输出状态提示。复现了需要避免的静默降级。当前产品实现尚未修正；该要求已确认，后续需在界面与模式处理设计中落地并验收。

| 状态 | 首条命中／84 | 前三命中／84 | 检索中位耗时 | P95 |
| --- | --- | --- | --- | --- |
| 基础检索，空闲 | 51 | 66 | 2.4ms | 2.8ms |
| 本地语义＋关键词，空闲 | 53 | 70 | 46.1ms | 60.8ms |
| 同一语义模型，受控 CPU 训练并发 | 53 | 70 | 48.7ms | 63.2ms |
| 停止本次评测服务后 | 51 | 66 | 2.5ms | 3.2ms |

结果摘要保存在[测量 JSON](../../evaluation/results/2026-11-25-summary.json)，原始逐条结果位于本机 `build/semantic-evaluation/`。两次语义运行 104 条均确实调用了语义通路，前三候选顺序没有变化。4 条否定约束中仍有 2 条误推，20 条需澄清／未支持输入均被返回了候选；这些问题尚未修正，测量不表示质量通过。

训练负载使用本机已有 NumPy，在合成数据上做 35 秒线性回归训练，请求两个 BLAS 线程，损失从约 253.28 降至约 1.43e-9。该负载不占用 GPU；不能把结果外推为 GPU 训练抢占显存时仍有同样延迟。本机尚未安装相应训练框架，本轮未添加 PyTorch 或其他新训练框架。

现有配置优先选择的 `bge-m3` 作为候选基线。老李已明确授权下载便携 Ollama 与 bge-m3，全部放 E 盘独立评测目录。本轮使用 `E:\iBox-Evaluation`，不增加开机自启或修改全局 PATH。下载完成后核对发布文件摘要，模型启动后读取 digest 固定版本；未把这项授权扩展为安装训练框架或开通云资源。

实际运行 Ollama 0.40.18，bge-m3 参数量 566.70M、F16、向量维度 1024，模型 manifest digest 为 `96b2f097c0c0684b48248643027a36238447e5077aed712d883d833381e9c0fd`。模型管理器的网络拉取超时后，改从同一官方 registry 下载并校验 GGUF，再按[官方导入方式](https://docs.ollama.com/import#importing-a-gguf-model)导入。GGUF SHA-256 为 `daec91ffb5dd0c27411bd71f29932917c49cf529a641d0168496c3a501e3062c`，保留原精度，未重新量化。使用当前产品的输入前缀和融合分值，未据本样本调整排序。

`/api/ps` 返回模型完全驻留 GPU，报告运行占用 689,187,061 字节。评测专用服务仅绑定 `127.0.0.1:11435`，最后已卸载模型并核验进程身份后停止。运行目录与模型保留在 E 盘，校验过的 ZIP 与重复 GGUF 下载件共约 2.87GB 已清理；源权重在独立模型缓存中保留并再次校验。应用默认端口与用户配置未修改，不能据此宣称安装版 iBox 的语义服务已自动接好。

## 云端判断

建议把托管嵌入 API 作为可选语义来源，任务库、参数处理和命令执行继续留在本机。它能避免本机模型争用训练资源，但依然有网络、限流与服务失联；切换来源和降为基础检索都必须可见。暂不自建常驻云 GPU 服务。

不同模型的向量空间不混用。云端与本地若使用不同模型，分别生成并核对卡片向量；切换后的检索效果也要通过同一批样本评估。嵌入价格不能当成生成式对话总结的价格，后者需要另计用量或复用用户当前 Agent。

仅作数量级估算，假设每次查询输入 100 tokens，1 万次共 100 万 tokens。以下均为查询日标准单价，不含其他服务、重试和建库请求，未开通账户或发生调用费用。

| 官方参考模型 | 输入 100 万 tokens |
| --- | --- |
| OpenAI text-embedding-3-small | USD 0.02 |
| 阿里云 Model Studio text-embedding-v4，新加坡／国际范围 | USD 0.07 |

这是成本参照，不构成效果排名或供应商选择。正式推广的账户、API 密钥托管、地区可用性与额度安排仍待决定。本轮没有访问用户密钥或把评测文本发送到云端。

## 来源与日期

- [OpenAI 模型定价](https://developers.openai.com/api/docs/models/text-embedding-3-small)与[阿里云标准价格](https://www.alibabacloud.com/help/en/model-studio/model-pricing#text-embedding)，核对于 2026-11-25。
- [Ollama Windows 独立运行包说明](https://github.com/ollama/ollama/blob/main/docs/windows.mdx)。查询时 [v0.40.18 运行包](https://github.com/ollama/ollama/releases/tag/v0.40.18)的 Windows amd64 ZIP 为 1,717,307,988 字节，官方 SHA-256 为 `ca97292ac1e9acc77fcf473bb2741fa6acd12e3798f261b419680068b7cc4c16`；[bge-m3 模型页](https://ollama.com/library/bge-m3)标示约 1.2GB。本轮按授权下载、校验并用于隔离评测；重跑方式见[评测说明](../../evaluation/README.md)。

## 源码阅读与下一步

样本定义期望任务 → 载入内置卡 → 运行真实排序函数 → 收集前三结果及语义使用状态 → 将测量写入指定 JSON。先读样本的 constraints，再读脚本的 tracked 包装及 summary，最后对照 `src/ibox/search.py::search` 的异常分支，即可理解本次问题复现。

下一步优先确定可见状态、否定约束与澄清的产品行为，再验证改进；GPU 训练并发与云端供应商、付费接入另行决定。当前证据支持继续改进检索及状态提示，不能据此宣称语义模型或云端方案已经达到质量目标。Agent 接入仍处于[设计讨论](../ideas/agent-command-trace.md)，本轮未安装采集 Hooks、Skill、MCP 或插件。
