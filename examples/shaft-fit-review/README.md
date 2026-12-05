# 轴孔配合公差复核 Agent

面向工艺员和图样审核人员。孔径和轴径的中心值接近，不代表所有极限尺寸组合都满足所需间隙。输入装配编号、复核时点与说明，模型自主选择规则、固定图样快照和区间计算工具，读取结果，最多四轮后交人工审核。

工具对1..12组轴孔的整数微米闭区间计算：最小间隙=最小孔径−最大轴径；最大间隙=最大孔径−最小轴径。输出逐组端点证据、目标包含/分离/交叠及间隙符号。合成四组分别为[5,25]、[-5,30]、[-25,-5]、[30,40]微米，对照目标[5,25]。

工艺员核对图样修订、配对范围及功能要求后接受或退回报告。图样限值不是实测尺寸，也不代表合格概率或ISO公差等级认证。批准只接受报告，不放行零件、不改图、不执行装配。

## 运行

准备 Python 3.11+、Ollama 及支持工具调用的模型。在 PowerShell 手动执行。

```powershell
cd examples/shaft-fit-review
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:FIT_API_KEY = Read-Host '本地 API 密钥'
$env:OLLAMA_MODEL = 'qwen3:4b'
.\.venv\Scripts\python.exe -m uvicorn api:app --host 127.0.0.1 --port 8146 --workers 1
```

另一终端在相同目录提交和审核。

```powershell
$headers = @{'X-API-Key' = Read-Host '同一密钥'}
$case = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8146/triage -Headers $headers -ContentType application/json -Body (Get-Content sample.json -Raw -Encoding UTF8)
$case | ConvertTo-Json -Depth 20
$review = @{decision='approve'; reviewer='demo-reviewer'} | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8146/threads/$($case.thread_id)/review" -Headers $headers -ContentType application/json -Body $review
```

[n8n 工作流](n8n-workflow.json)提供提交和审核入口。Webhook 设置 Header Auth，HTTP 节点配置 X-API-Key 凭据。使用 Test Webhook。容器环境填写可达的受控 API 地址。内存审核状态随单 worker 进程保留，重启后重新提交。

手动验收命令为 `.\.venv\Scripts\python.exe -m unittest -v test_tools test_graph`。参见[工程记录](CHECKS.md)与[Skill](SKILL.md)。原创 MIT，依赖保留各自许可。
