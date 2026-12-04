# 双机批次负载平衡复核 Agent

面向车间计划员。任务总工时相同，分配不均会让一台闲置、另一台拖尾；仅按任务数量均分不能保证最晚完工更早。输入计划编号、明确复核时点与说明，模型自主读取规则、固定任务快照及分配工具结果，最多四轮后交人工审核。

工具对最多12个不可拆任务穷举两台同型机器的分配，以两台负载最大值最小为目标。样例8、7、6、5、4秒，总30秒，分为8+7与6+5+4，两台各15秒，达到15秒下界。报告包含相对零点排程、搜索数量、下界和有限模型内最优性范围。

计划员确认两机同速、任务全部就绪、无换型/前置/日历限制等前提后接受或退回报告。相对偏移不是已预订的真实开工时刻；模型最优不代表现场最优。不派工、不锁机、不控制设备。

## 运行

准备 Python 3.11+、Ollama 及支持工具调用的模型。在 PowerShell 手动执行。

```powershell
cd examples/two-machine-balance-review
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:BALANCE_API_KEY = Read-Host '本地 API 密钥'
$env:OLLAMA_MODEL = 'qwen3:4b'
.\.venv\Scripts\python.exe -m uvicorn api:app --host 127.0.0.1 --port 8145 --workers 1
```

另一终端在相同目录提交和审核。

```powershell
$headers = @{'X-API-Key' = Read-Host '同一密钥'}
$case = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8145/triage -Headers $headers -ContentType application/json -Body (Get-Content sample.json -Raw -Encoding UTF8)
$case | ConvertTo-Json -Depth 20
$review = @{decision='approve'; reviewer='demo-reviewer'} | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8145/threads/$($case.thread_id)/review" -Headers $headers -ContentType application/json -Body $review
```

[n8n 工作流](n8n-workflow.json)提供提交和审核入口。Webhook 设置 Header Auth，HTTP 节点配置 X-API-Key 凭据。使用 Test Webhook。容器环境填写可达的受控 API 地址。内存审核状态随单 worker 进程保留，重启后重新提交。

手动验收命令为 `.\.venv\Scripts\python.exe -m unittest -v test_tools test_graph`。参见[工程记录](CHECKS.md)与[Skill](SKILL.md)。原创 MIT，依赖保留各自许可。
