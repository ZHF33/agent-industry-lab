# 工装资源等待环复核 Agent

面向车间调度员。任务持有部分工装又等待其他工装时，普通排队与相互等待容易混淆。输入单元编号、复核时点和说明，模型自主选择规则、资源快照与等待图工具，读取结果，最多四轮后交人工审核。

样例中TASK-A持有JIG-1、等待TASK-B持有的JIG-2；TASK-B等待TASK-A的JIG-1，形成A→B→A。工具返回闭合环及每条边的工装证据。TASK-C也等待A，但不在这一条环证据上。无占用人的等待单独列出，不能直接说任务可运行。

范围限定为单持有人、不可重入资源与“全部需要”的等待。只报告一条条件性等待环，不枚举全部环，不把快照声明当作现场已确认死锁。调度员核对同一时点、完整性、实际释放规则和现场状态，再接受或退回报告；不释放工装、不终止任务、不控制设备。

## 运行

准备 Python 3.11+、Ollama 及支持工具调用的模型。在 PowerShell 手动执行。

```powershell
cd examples/resource-deadlock-review
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:RESOURCE_API_KEY = Read-Host '本地 API 密钥'
$env:OLLAMA_MODEL = 'qwen3:4b'
.\.venv\Scripts\python.exe -m uvicorn api:app --host 127.0.0.1 --port 8140 --workers 1
```

另一终端在相同目录提交和审核。

```powershell
$headers = @{'X-API-Key' = Read-Host '同一密钥'}
$case = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8140/triage -Headers $headers -ContentType application/json -Body (Get-Content sample.json -Raw -Encoding UTF8)
$case | ConvertTo-Json -Depth 20
$review = @{decision='approve'; reviewer='demo-reviewer'} | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8140/threads/$($case.thread_id)/review" -Headers $headers -ContentType application/json -Body $review
```

[n8n 工作流](n8n-workflow.json)提供提交和审核入口。Webhook 设置 Header Auth，HTTP 节点配置 X-API-Key 凭据。使用 Test Webhook。容器环境填写可达的受控 API 地址。内存审核状态随单 worker 进程保留，重启后重新提交。

手动验收命令为 `.\.venv\Scripts\python.exe -m unittest -v test_tools test_graph`。参见[工程记录](CHECKS.md)与[Skill](SKILL.md)。原创 MIT，依赖保留各自许可。
