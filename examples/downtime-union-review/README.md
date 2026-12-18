# 停机区间并集复核 Agent

供设备与生产数据工程师复核原始停机区间，避免重叠记录重复累计。输入复核编号、时点和说明，模型自主选择规则、事件和并集计算三个工具，读取反馈，最多四轮后交工程师接受/退回报告。

合成样例十分钟窗口中，裁剪后逐条合计360秒，实际覆盖并集300秒，重复累计60秒；未被停机记录覆盖的比例为1/2。输出整数微秒、逐条裁剪依据、合并段及事件编号，支持窗口外记录、相接和嵌套区间。这里的“非停机”只代表声明完整记录的补集，不等于生产运行、OEE或SLA。只审核报告，不控制设备、改事件或发送业务消息。

## 运行

准备 Python 3.11+、Ollama 及支持工具调用的模型。在 PowerShell 手动执行。

```powershell
cd examples/downtime-union-review
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:DOWNTIME_UNION_API_KEY = Read-Host '本地 API 密钥'
$env:OLLAMA_MODEL = 'qwen3:4b'
.\.venv\Scripts\python.exe -m uvicorn api:app --host 127.0.0.1 --port 8158 --workers 1
```

另一终端在相同目录提交和审核。

```powershell
$headers = @{'X-API-Key' = Read-Host '同一密钥'}
$case = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8158/triage -Headers $headers -ContentType application/json -Body (Get-Content sample.json -Raw -Encoding UTF8)
$case | ConvertTo-Json -Depth 20
$review = @{decision='approve'; reviewer='demo-reviewer'} | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8158/threads/$($case.thread_id)/review" -Headers $headers -ContentType application/json -Body $review
```

[n8n 工作流](n8n-workflow.json)提供提交和审核入口。Webhook 设置 Header Auth，HTTP 节点配置 X-API-Key 凭据。使用 Test Webhook。容器环境填写可达的受控 API 地址。内存审核状态随单 worker 进程保留，重启后重新提交。

手动验收命令为 `.\.venv\Scripts\python.exe -m unittest -v test_tools test_graph`。参见[工程记录](CHECKS.md)与[Skill](SKILL.md)。原创 MIT，依赖保留各自许可。
