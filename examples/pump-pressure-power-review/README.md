# 泵组压差功率复核 Agent

面向设备与能源工程师。出口压力不等于泵压升，铭牌功率也不等于当前电输入。输入复核编号、明确时点和说明，模型自主查规则、同步工况快照与功率工具，读取反馈，最多四轮交人工审核。

工具将相同基准的进出口表压差换成Pa，将L/min换成m³/s，计算压差功率与实测整机有功电输入之比。样例入口100kPa、出口400kPa、流量100L/min、电输入1000W，得到压力功率500W、比率1/2。输出精确分数、未归因功率差及模型前提。

只支持稳态、不可压、等端口高度和流速、同步同边界读数的正流量增压工况。该比率不是实测泵轴效率；功率差不能直接定位为泵体发热或故障。模型内输出高于电输入时退回核对，不裁剪。工程师只接受或退回报告，不启停泵、不调速、不改设定或发工单。

## 运行

准备 Python 3.11+、Ollama 及支持工具调用的模型。在 PowerShell 手动执行。

```powershell
cd examples/pump-pressure-power-review
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:PUMP_API_KEY = Read-Host '本地 API 密钥'
$env:OLLAMA_MODEL = 'qwen3:4b'
.\.venv\Scripts\python.exe -m uvicorn api:app --host 127.0.0.1 --port 8149 --workers 1
```

另一终端在相同目录提交和审核。

```powershell
$headers = @{'X-API-Key' = Read-Host '同一密钥'}
$case = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8149/triage -Headers $headers -ContentType application/json -Body (Get-Content sample.json -Raw -Encoding UTF8)
$case | ConvertTo-Json -Depth 20
$review = @{decision='approve'; reviewer='demo-reviewer'} | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8149/threads/$($case.thread_id)/review" -Headers $headers -ContentType application/json -Body $review
```

[n8n 工作流](n8n-workflow.json)提供提交和审核入口。Webhook 设置 Header Auth，HTTP 节点配置 X-API-Key 凭据。使用 Test Webhook。容器环境填写可达的受控 API 地址。内存审核状态随单 worker 进程保留，重启后重新提交。

手动验收命令为 `.\.venv\Scripts\python.exe -m unittest -v test_tools test_graph`。参见[工程记录](CHECKS.md)与[Skill](SKILL.md)。原创 MIT，依赖保留各自许可。
