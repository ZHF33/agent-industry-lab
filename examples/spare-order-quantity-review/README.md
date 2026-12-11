# 单周期备件补货复核 Agent

面向维修备件计划员。对一个备件、一个规划周期，输入复核编号、时点和说明；模型自主选择规则、库存/需求场景和方案比较工具，读取反馈，最多四轮后提交人工审核。

工具枚举最多21个整包补货量，按声明的场景权重计算补货、周期末剩余和缺货的期望成本点，保留逐场景缺口及缺货概率。固定样例有5件可用库存，需求5/10/15件分别占25%/50%/25%；候选补货0/5/10/15件的期望成本为30/18.750/25/40点，有限模型选择补5件，仍有25%场景缺货，最坏缺5件。

成本点与概率是合成假设，不是供应商报价或真实需求预测。方案只在当前单周期、整包候选、按期到货及已声明成本内最优；未加服务水平硬约束。计划员核对库存、概率、成本和到货前提后接受或退回报告，不创建采购单、不预留库存、不发送业务消息。

## 运行

准备 Python 3.11+、Ollama 及支持工具调用的模型。在 PowerShell 手动执行。

```powershell
cd examples/spare-order-quantity-review
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:SPARE_ORDER_API_KEY = Read-Host '本地 API 密钥'
$env:OLLAMA_MODEL = 'qwen3:4b'
.\.venv\Scripts\python.exe -m uvicorn api:app --host 127.0.0.1 --port 8152 --workers 1
```

另一终端在相同目录提交和审核。

```powershell
$headers = @{'X-API-Key' = Read-Host '同一密钥'}
$case = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8152/triage -Headers $headers -ContentType application/json -Body (Get-Content sample.json -Raw -Encoding UTF8)
$case | ConvertTo-Json -Depth 20
$review = @{decision='approve'; reviewer='demo-reviewer'} | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8152/threads/$($case.thread_id)/review" -Headers $headers -ContentType application/json -Body $review
```

[n8n 工作流](n8n-workflow.json)提供提交和审核入口。Webhook 设置 Header Auth，HTTP 节点配置 X-API-Key 凭据。使用 Test Webhook。容器环境填写可达的受控 API 地址。内存审核状态随单 worker 进程保留，重启后重新提交。

手动验收命令为 `.\.venv\Scripts\python.exe -m unittest -v test_tools test_graph`。参见[工程记录](CHECKS.md)与[Skill](SKILL.md)。原创 MIT，依赖保留各自许可。
