# 单机交期顺序复核 Agent

供生产计划员复核一台设备上已就绪工单的顺序。输入复核编号、时点和说明，模型自主选择规则、工单和排程工具，回读结果，在四轮上限内提交人工接受/退回。

工具按最早交期排序，同交期按工单编号稳定定序，保留每项开工/完工偏移、有符号延迟与非负拖期。样例顺序B→A→C，完工4/11/17秒，延迟−1/1/5秒，最大延迟5秒，存在逾期。最小化最大延迟仅适用于单机、全部同时就绪、不可抢占、无换型/中断模型；不等于总拖期或逾期件数最优，也不保证全部准时。只审核报告，不派工、不改交期、不占设备或发送业务消息。

## 运行

准备 Python 3.11+、Ollama 及支持工具调用的模型。在 PowerShell 手动执行。

```powershell
cd examples/single-machine-due-review
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:SINGLE_MACHINE_DUE_API_KEY = Read-Host '本地 API 密钥'
$env:OLLAMA_MODEL = 'qwen3:4b'
.\.venv\Scripts\python.exe -m uvicorn api:app --host 127.0.0.1 --port 8162 --workers 1
```

另一终端在相同目录提交和审核。

```powershell
$headers = @{'X-API-Key' = Read-Host '同一密钥'}
$case = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8162/triage -Headers $headers -ContentType application/json -Body (Get-Content sample.json -Raw -Encoding UTF8)
$case | ConvertTo-Json -Depth 20
$review = @{decision='approve'; reviewer='demo-reviewer'} | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8162/threads/$($case.thread_id)/review" -Headers $headers -ContentType application/json -Body $review
```

[n8n 工作流](n8n-workflow.json)提供提交和审核入口。Webhook 设置 Header Auth，HTTP 节点配置 X-API-Key 凭据。使用 Test Webhook。容器环境填写可达的受控 API 地址。内存审核状态随单 worker 进程保留，重启后重新提交。

手动验收命令为 `.\.venv\Scripts\python.exe -m unittest -v test_tools test_graph`。参见[工程记录](CHECKS.md)与[Skill](SKILL.md)。原创 MIT，依赖保留各自许可。
