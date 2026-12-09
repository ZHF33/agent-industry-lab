# 两工序流水排程复核 Agent

面向车间计划员。每项任务必须先在A机完成第一工序，再在B机完成第二工序；不能像同型机负载分配那样任选一台。输入复核编号、时点及说明，模型自主选择规则、任务快照与排程工具，读取反馈，最多四轮后交人工审核。

工具在最多7个任务的共同排列内穷举，计算两工序最早相对时间线、最晚完成时间、下界和搜索数。同一任务的B开始时点取“A已完成”和“上一任务B已结束”的较大值。样例B→A→C为12秒、下界12秒，共6个排列；原始A→B→C为13秒。

仅支持两专用机器、所有任务同时就绪、不可抢占、两工序共同顺序、无限中间缓冲、零换型/转运且无日历限制的简化模型。最优性只覆盖该模型，偏移不是实际开工预订。计划员确认条件后接受或退回报告，不派工、不锁机、不修改生产数据。

## 运行

准备 Python 3.11+、Ollama 及支持工具调用的模型。在 PowerShell 手动执行。

```powershell
cd examples/two-stage-flowshop-review
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:FLOWSHOP_API_KEY = Read-Host '本地 API 密钥'
$env:OLLAMA_MODEL = 'qwen3:4b'
.\.venv\Scripts\python.exe -m uvicorn api:app --host 127.0.0.1 --port 8150 --workers 1
```

另一终端在相同目录提交和审核。

```powershell
$headers = @{'X-API-Key' = Read-Host '同一密钥'}
$case = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8150/triage -Headers $headers -ContentType application/json -Body (Get-Content sample.json -Raw -Encoding UTF8)
$case | ConvertTo-Json -Depth 20
$review = @{decision='approve'; reviewer='demo-reviewer'} | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8150/threads/$($case.thread_id)/review" -Headers $headers -ContentType application/json -Body $review
```

[n8n 工作流](n8n-workflow.json)提供提交和审核入口。Webhook 设置 Header Auth，HTTP 节点配置 X-API-Key 凭据。使用 Test Webhook。容器环境填写可达的受控 API 地址。内存审核状态随单 worker 进程保留，重启后重新提交。

手动验收命令为 `.\.venv\Scripts\python.exe -m unittest -v test_tools test_graph`。参见[工程记录](CHECKS.md)与[Skill](SKILL.md)。原创 MIT，依赖保留各自许可。
