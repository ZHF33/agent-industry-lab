# 量具重复测量复核 Agent

面向质量工程师和计量员。同一零件在同一量具、人员、方法与声明稳定环境下重复测量，先复核记录完整性和条件，再计算离散程度。输入复核编号、时点和说明；模型自主选择规则、读数及统计工具，读取结果，最多四轮后交人工审核。

固定样例为10000、10002、9998、10001、9999微米：均值10000.000微米、极差4微米、样本方差5/2平方微米、样本标准差显示1.581微米。工具用精确方差与演示阈值2微米的平方比较，显示舍入不参与判定。所有读数保留。

复核只评价这组重复读数的散布。未提供可信参考值，不能据此判断准确度、校准有效性或零件合格，也不是完整量具R&R研究。相同读数可能受1微米分辨力限制。工程师核对条件、原始记录及演示阈值后接受或退回报告，不调整量具、不删读数、不放行产品。

## 运行

准备 Python 3.11+、Ollama 及支持工具调用的模型。在 PowerShell 手动执行。

```powershell
cd examples/gauge-repeatability-review
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:REPEATABILITY_API_KEY = Read-Host '本地 API 密钥'
$env:OLLAMA_MODEL = 'qwen3:4b'
.\.venv\Scripts\python.exe -m uvicorn api:app --host 127.0.0.1 --port 8151 --workers 1
```

另一终端在相同目录提交和审核。

```powershell
$headers = @{'X-API-Key' = Read-Host '同一密钥'}
$case = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8151/triage -Headers $headers -ContentType application/json -Body (Get-Content sample.json -Raw -Encoding UTF8)
$case | ConvertTo-Json -Depth 20
$review = @{decision='approve'; reviewer='demo-reviewer'} | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8151/threads/$($case.thread_id)/review" -Headers $headers -ContentType application/json -Body $review
```

[n8n 工作流](n8n-workflow.json)提供提交和审核入口。Webhook 设置 Header Auth，HTTP 节点配置 X-API-Key 凭据。使用 Test Webhook。容器环境填写可达的受控 API 地址。内存审核状态随单 worker 进程保留，重启后重新提交。

手动验收命令为 `.\.venv\Scripts\python.exe -m unittest -v test_tools test_graph`。参见[工程记录](CHECKS.md)与[Skill](SKILL.md)。原创 MIT，依赖保留各自许可。
