# 双产品生产组合复核 Agent

面向车间计划员。在一个规划周期的专属机时和物料容量内，选择两种产品的整数产量。输入复核编号、时点和说明，模型自主选择规则、产品/资源快照和组合优化工具，读取结果，最多四轮后交人工审核。

每产品有最低/最高产量、单件资源用量和合成贡献点；工具穷举最多441个组合，检查两项容量约束，再最大化贡献点。样例A每件用2分钟、3份物料、贡献7点，B用3分钟、2份物料、贡献8点；各最多5件，资源各10。36组合中11个可行，最佳A/B各2件、贡献30，两资源均用10。

若最低产量已经超容量，报告无可行组合及最低方案的缺口，不编造计划。容量用量核算不代表真实时间排程；模型未包含换型、工序、故障、良率、跨周期和需求不确定性。计划员核对假设后接受或退回报告，不派工、不预留库存或机台、不放行生产。贡献点是演示评分，不是真实收入或利润。

## 运行

准备 Python 3.11+、Ollama 及支持工具调用的模型。在 PowerShell 手动执行。

```powershell
cd examples/two-product-mix-review
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:PRODUCT_MIX_API_KEY = Read-Host '本地 API 密钥'
$env:OLLAMA_MODEL = 'qwen3:4b'
.\.venv\Scripts\python.exe -m uvicorn api:app --host 127.0.0.1 --port 8153 --workers 1
```

另一终端在相同目录提交和审核。

```powershell
$headers = @{'X-API-Key' = Read-Host '同一密钥'}
$case = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8153/triage -Headers $headers -ContentType application/json -Body (Get-Content sample.json -Raw -Encoding UTF8)
$case | ConvertTo-Json -Depth 20
$review = @{decision='approve'; reviewer='demo-reviewer'} | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8153/threads/$($case.thread_id)/review" -Headers $headers -ContentType application/json -Body $review
```

[n8n 工作流](n8n-workflow.json)提供提交和审核入口。Webhook 设置 Header Auth，HTTP 节点配置 X-API-Key 凭据。使用 Test Webhook。容器环境填写可达的受控 API 地址。内存审核状态随单 worker 进程保留，重启后重新提交。

手动验收命令为 `.\.venv\Scripts\python.exe -m unittest -v test_tools test_graph`。参见[工程记录](CHECKS.md)与[Skill](SKILL.md)。原创 MIT，依赖保留各自许可。
