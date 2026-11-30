# 储罐液位体积复核 Agent

供罐区操作员复核液位与容量表。输入储罐编号、明确复核时点和说明，模型自主选择规则、罐体快照与插值工具，读取结果，最多四轮后交人工审核。工具输出容量表版本、使用的相邻测点、名义体积和液位误差对应的体积范围。

合成容量表在100mm时为1000L、200mm时为2600L。125mm对应1400L；液位绝对误差±5mm时，按单调分段线性表得到1320–1480L。高度范围超出表格端点时返回未知，不向外推算或钳制端点。分数用分子、分母和L单位表示。

审核员核对罐号、容量表版本、液位来源、误差含义和覆盖范围后接受或退回报告。结果只是给定表格与误差界下的估计，不代表统计置信区间、实际库存确认或贸易计量；不控制阀门、泵或修改库存。

## 运行

准备 Python 3.11+、Ollama 及支持工具调用的模型。在 PowerShell 手动执行。

```powershell
cd examples/tank-volume-review
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:TANK_API_KEY = Read-Host '本地 API 密钥'
$env:OLLAMA_MODEL = 'qwen3:4b'
.\.venv\Scripts\python.exe -m uvicorn api:app --host 127.0.0.1 --port 8141 --workers 1
```

另一终端在相同目录提交和审核。

```powershell
$headers = @{'X-API-Key' = Read-Host '同一密钥'}
$case = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8141/triage -Headers $headers -ContentType application/json -Body (Get-Content sample.json -Raw -Encoding UTF8)
$case | ConvertTo-Json -Depth 20
$review = @{decision='approve'; reviewer='demo-reviewer'} | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8141/threads/$($case.thread_id)/review" -Headers $headers -ContentType application/json -Body $review
```

[n8n 工作流](n8n-workflow.json)提供提交和审核入口。Webhook 设置 Header Auth，HTTP 节点配置 X-API-Key 凭据。使用 Test Webhook。容器环境填写可达的受控 API 地址。内存审核状态随单 worker 进程保留，重启后重新提交。

手动验收命令为 `.\.venv\Scripts\python.exe -m unittest -v test_tools test_graph`。参见[工程记录](CHECKS.md)与[Skill](SKILL.md)。原创 MIT，依赖保留各自许可。
