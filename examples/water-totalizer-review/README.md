# 用水累积表回卷复核 Agent

供计量与设备数据工程师复核有限表盘读数，避免把回卷直接当负用量，或在长采样间隔中擅自认定只回卷一次。输入复核编号、时点和说明，模型自主选择规则、读数和候选计算工具，回读结果，最多四轮后交人工接受/退回。

样例模数1000、每刻度100毫升，三次读数980→40→90，间隔各10秒，合成最大流量30刻度/秒并留1刻度相位余量：增量唯一为60+50=110刻度，共11000毫升。输出每段候选数量、增量/回卷上下界；有歧义或冲突时总量留空。完整、无重置、正向和增速上界需由工程师确认；唯一仅指声明模型内唯一，不是实测校准或计费结论。不改表、不计费、不控制阀门或发业务消息。

## 运行

准备 Python 3.11+、Ollama 及支持工具调用的模型。在 PowerShell 手动执行。

```powershell
cd examples/water-totalizer-review
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:WATER_TOTALIZER_API_KEY = Read-Host '本地 API 密钥'
$env:OLLAMA_MODEL = 'qwen3:4b'
.\.venv\Scripts\python.exe -m uvicorn api:app --host 127.0.0.1 --port 8160 --workers 1
```

另一终端在相同目录提交和审核。

```powershell
$headers = @{'X-API-Key' = Read-Host '同一密钥'}
$case = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8160/triage -Headers $headers -ContentType application/json -Body (Get-Content sample.json -Raw -Encoding UTF8)
$case | ConvertTo-Json -Depth 20
$review = @{decision='approve'; reviewer='demo-reviewer'} | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8160/threads/$($case.thread_id)/review" -Headers $headers -ContentType application/json -Body $review
```

[n8n 工作流](n8n-workflow.json)提供提交和审核入口。Webhook 设置 Header Auth，HTTP 节点配置 X-API-Key 凭据。使用 Test Webhook。容器环境填写可达的受控 API 地址。内存审核状态随单 worker 进程保留，重启后重新提交。

手动验收命令为 `.\.venv\Scripts\python.exe -m unittest -v test_tools test_graph`。参见[工程记录](CHECKS.md)与[Skill](SKILL.md)。原创 MIT，依赖保留各自许可。
