# 缺陷 Pareto 复核 Agent

面向质量工程师。缺陷频次表需要先核对总数和分类口径，才能累计筛选关注范围。输入复核编号、明确时点与说明，模型自主选择规则、固定快照和Pareto工具，读取反馈，最多四轮后交人工审核。

按频次从高到低分组累计，达到设定覆盖目标后停止；阈值落在相同频次组内时整组保留，避免按ID任意拆并列。合成频次40/25/20/10/5，总100，目标4/5，候选DEF-A/B/C覆盖85项，即17/20。报告保留各并列组、累计数、分数覆盖和分类对账。

计数采用“每个不合格件恰有一个主缺陷类别”的明确合同，不能混入一件多标签频次。频率不等于严重度、成本或根因，80%是目标参数。无不合格件时覆盖率为空，无检验时另列状态。质量工程师接受或退回报告，不重分类、不放行产品、不发工单。

## 运行

准备 Python 3.11+、Ollama 及支持工具调用的模型。在 PowerShell 手动执行。

```powershell
cd examples/defect-pareto-review
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:PARETO_API_KEY = Read-Host '本地 API 密钥'
$env:OLLAMA_MODEL = 'qwen3:4b'
.\.venv\Scripts\python.exe -m uvicorn api:app --host 127.0.0.1 --port 8148 --workers 1
```

另一终端在相同目录提交和审核。

```powershell
$headers = @{'X-API-Key' = Read-Host '同一密钥'}
$case = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8148/triage -Headers $headers -ContentType application/json -Body (Get-Content sample.json -Raw -Encoding UTF8)
$case | ConvertTo-Json -Depth 20
$review = @{decision='approve'; reviewer='demo-reviewer'} | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8148/threads/$($case.thread_id)/review" -Headers $headers -ContentType application/json -Body $review
```

[n8n 工作流](n8n-workflow.json)提供提交和审核入口。Webhook 设置 Header Auth，HTTP 节点配置 X-API-Key 凭据。使用 Test Webhook。容器环境填写可达的受控 API 地址。内存审核状态随单 worker 进程保留，重启后重新提交。

手动验收命令为 `.\.venv\Scripts\python.exe -m unittest -v test_tools test_graph`。参见[工程记录](CHECKS.md)与[Skill](SKILL.md)。原创 MIT，依赖保留各自许可。
