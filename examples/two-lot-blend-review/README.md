# 两批次固含量混配复核 Agent

面向工艺计划员。两批名义固含量不同的原料，直接平均百分数会忽略使用质量，算出的比例也可能超库存或无法按称量步长表示。输入混配任务编号、明确复核时点与说明，模型自主读取规则、固定两批证据及方程计算结果，最多四轮进入人工审核。

合成样例目标8000g、35%固体质量分数，低批20%、高批60%，名义需要5000g与3000g。工具核对总质量、组分加权结果、库存和称量步长。目标超两批范围、相关库存未知/不足、精确质量无法按步长表示时列出阻塞，不擅自舍入或换目标。

审核员核对两批身份、同组分口径、名义含量、无损耗假设及实际工艺前提后接受或退回报告。候选只是合成数值条件复核，不是已批准生产配方或质量放行；不混料、不预留库存、不发生产指令。

## 运行

准备 Python 3.11+、Ollama 及支持工具调用的模型。在 PowerShell 手动执行。

```powershell
cd examples/two-lot-blend-review
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:BLEND_API_KEY = Read-Host '本地 API 密钥'
$env:OLLAMA_MODEL = 'qwen3:4b'
.\.venv\Scripts\python.exe -m uvicorn api:app --host 127.0.0.1 --port 8143 --workers 1
```

另一终端在相同目录提交和审核。

```powershell
$headers = @{'X-API-Key' = Read-Host '同一密钥'}
$case = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8143/triage -Headers $headers -ContentType application/json -Body (Get-Content sample.json -Raw -Encoding UTF8)
$case | ConvertTo-Json -Depth 20
$review = @{decision='approve'; reviewer='demo-reviewer'} | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8143/threads/$($case.thread_id)/review" -Headers $headers -ContentType application/json -Body $review
```

[n8n 工作流](n8n-workflow.json)提供提交和审核入口。Webhook 设置 Header Auth，HTTP 节点配置 X-API-Key 凭据。使用 Test Webhook。容器环境填写可达的受控 API 地址。内存审核状态随单 worker 进程保留，重启后重新提交。

手动验收命令为 `.\.venv\Scripts\python.exe -m unittest -v test_tools test_graph`。参见[工程记录](CHECKS.md)与[Skill](SKILL.md)。原创 MIT，依赖保留各自许可。
