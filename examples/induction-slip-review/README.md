# 异步电机转差区间复核 Agent

供设备与电机工程师复核同步转速和转差计算。输入复核编号、时点和说明，模型自主选择规则、运行证据与区间工具，回读结果，最多四轮后提交人工接受/退回。

合成四极电机、50±0.05Hz、转子轴速1470±5rpm：同步转速1498.5..1501.5rpm，名义转差1/50，完整转差界47/2997..73/3003。工具用精确分数保留正负转差、方向及边界，并与合成1%..4%范围比较。绝对边界、同刻测量和方向参考需工程师确认；合成范围不是厂家限值。只审核报告，不诊断故障、推断转矩或发电状态，不调整驱动器、控制设备或外发业务消息。

## 运行

准备 Python 3.11+、Ollama 及支持工具调用的模型。在 PowerShell 手动执行。

```powershell
cd examples/induction-slip-review
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:INDUCTION_SLIP_API_KEY = Read-Host '本地 API 密钥'
$env:OLLAMA_MODEL = 'qwen3:4b'
.\.venv\Scripts\python.exe -m uvicorn api:app --host 127.0.0.1 --port 8163 --workers 1
```

另一终端在相同目录提交和审核。

```powershell
$headers = @{'X-API-Key' = Read-Host '同一密钥'}
$case = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8163/triage -Headers $headers -ContentType application/json -Body (Get-Content sample.json -Raw -Encoding UTF8)
$case | ConvertTo-Json -Depth 20
$review = @{decision='approve'; reviewer='demo-reviewer'} | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8163/threads/$($case.thread_id)/review" -Headers $headers -ContentType application/json -Body $review
```

[n8n 工作流](n8n-workflow.json)提供提交和审核入口。Webhook 设置 Header Auth，HTTP 节点配置 X-API-Key 凭据。使用 Test Webhook。容器环境填写可达的受控 API 地址。内存审核状态随单 worker 进程保留，重启后重新提交。

手动验收命令为 `.\.venv\Scripts\python.exe -m unittest -v test_tools test_graph`。参见[工程记录](CHECKS.md)与[Skill](SKILL.md)。原创 MIT，依赖保留各自许可。
