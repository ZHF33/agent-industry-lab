# 冷却液流量累计复核 Agent

面向公用工程值班员。流量是每分钟通过的数量，把采样值直接相加无法得到累计量；采样间隔不齐或中途缺测还会制造虚假总量。输入管线编号、明确复核时点和说明，模型自主读取规则、固定流量快照及累计工具结果，最多四轮后交人工审核。

工具按相邻点实际秒数与段内线性假设做梯形累计。合成样例的三段60、60、120秒分别估计900、900、1200mL，总计3000mL。相邻间隔超过120秒的段单列未知，保留已覆盖段估计，完整总量留空。零流量可以累计；缺值不能补零。

审核员核对时间轴、单位、窗口边界、缺测和段内变化假设后接受或退回报告。累计量是通过该测点的模型估计，不等于净消耗、泄漏量或库存变化，也不保证瞬时波动被捕捉；不控制泵阀、不改业务台账。

## 运行

准备 Python 3.11+、Ollama 及支持工具调用的模型。在 PowerShell 手动执行。

```powershell
cd examples/coolant-flow-review
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:COOLANT_API_KEY = Read-Host '本地 API 密钥'
$env:OLLAMA_MODEL = 'qwen3:4b'
.\.venv\Scripts\python.exe -m uvicorn api:app --host 127.0.0.1 --port 8142 --workers 1
```

另一终端在相同目录提交和审核。

```powershell
$headers = @{'X-API-Key' = Read-Host '同一密钥'}
$case = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8142/triage -Headers $headers -ContentType application/json -Body (Get-Content sample.json -Raw -Encoding UTF8)
$case | ConvertTo-Json -Depth 20
$review = @{decision='approve'; reviewer='demo-reviewer'} | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8142/threads/$($case.thread_id)/review" -Headers $headers -ContentType application/json -Body $review
```

[n8n 工作流](n8n-workflow.json)提供提交和审核入口。Webhook 设置 Header Auth，HTTP 节点配置 X-API-Key 凭据。使用 Test Webhook。容器环境填写可达的受控 API 地址。内存审核状态随单 worker 进程保留，重启后重新提交。

手动验收命令为 `.\.venv\Scripts\python.exe -m unittest -v test_tools test_graph`。参见[工程记录](CHECKS.md)与[Skill](SKILL.md)。原创 MIT，依赖保留各自许可。
