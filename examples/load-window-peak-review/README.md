# 负载滑动窗口峰值复核 Agent

供能源与生产数据工程师复核完整分段恒定功率轨迹，避免把单段最高功率、整段平均和指定窗口平均混为一谈。输入复核编号、时点和说明，模型自主选择规则、负载和计算工具，回读结果，在四轮上限内交人工接受/退回。

合成1800秒轨迹为1000/5000/2000W各600秒，900秒滑动窗口的最早峰值为600..1500秒，能量3600000J、平均4000W；最高单段5000W。输出候选边界评估、峰值重叠贡献、精确分数与合成限值比较，平峰取最早窗口而不枚举所有并列窗口。只审核模型报告，不验证电费计量需量、调整计费或控制负载，不改排产或外发业务消息。

## 运行

准备 Python 3.11+、Ollama 及支持工具调用的模型。在 PowerShell 手动执行。

```powershell
cd examples/load-window-peak-review
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:LOAD_WINDOW_PEAK_API_KEY = Read-Host '本地 API 密钥'
$env:OLLAMA_MODEL = 'qwen3:4b'
.\.venv\Scripts\python.exe -m uvicorn api:app --host 127.0.0.1 --port 8164 --workers 1
```

另一终端在相同目录提交和审核。

```powershell
$headers = @{'X-API-Key' = Read-Host '同一密钥'}
$case = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8164/triage -Headers $headers -ContentType application/json -Body (Get-Content sample.json -Raw -Encoding UTF8)
$case | ConvertTo-Json -Depth 20
$review = @{decision='approve'; reviewer='demo-reviewer'} | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8164/threads/$($case.thread_id)/review" -Headers $headers -ContentType application/json -Body $review
```

[n8n 工作流](n8n-workflow.json)提供提交和审核入口。Webhook 设置 Header Auth，HTTP 节点配置 X-API-Key 凭据。使用 Test Webhook。容器环境填写可达的受控 API 地址。内存审核状态随单 worker 进程保留，重启后重新提交。

手动验收命令为 `.\.venv\Scripts\python.exe -m unittest -v test_tools test_graph`。参见[工程记录](CHECKS.md)与[Skill](SKILL.md)。原创 MIT，依赖保留各自许可。
