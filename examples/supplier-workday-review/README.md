# 供应商工作日交期复核 Agent

面向采购员。把“3个工作日”直接加3个自然日，会忽略周末、停工与补班；把日历未覆盖日期当作普通工作日又会产生虚假确定交期。输入订单编号、复核时点与说明，模型自主选择工具读取交期规则、固定订单/工厂日历及计算结果，最多四轮后交人工审核。

工具排除基准日，按星期规则计数，并优先应用明确的停工/补班覆盖。样例基准日2026-11-27，周一至周五工作，11月30日为合成停工日，3个工作日依次为12月1、2、3日。报告逐日计数；日历覆盖或扫描预算不足时返回unknown_due_date，不外推缺失日期。

采购员核对合同起算、实际工厂日历、基准日与例外后接受或退回日期建议。本例只算工厂本地日期，不输出小时截止、不判法律节假日、不代表供应商已承诺；不发消息、不修改订单。

## 运行

准备 Python 3.11+、Ollama 及支持工具调用的模型。在 PowerShell 手动执行。

```powershell
cd examples/supplier-workday-review
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:WORKDAY_API_KEY = Read-Host '本地 API 密钥'
$env:OLLAMA_MODEL = 'qwen3:4b'
.\.venv\Scripts\python.exe -m uvicorn api:app --host 127.0.0.1 --port 8139 --workers 1
```

另一终端在相同目录提交和审核。

```powershell
$headers = @{'X-API-Key' = Read-Host '同一密钥'}
$case = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8139/triage -Headers $headers -ContentType application/json -Body (Get-Content sample.json -Raw -Encoding UTF8)
$case | ConvertTo-Json -Depth 20
$review = @{decision='approve'; reviewer='demo-reviewer'} | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8139/threads/$($case.thread_id)/review" -Headers $headers -ContentType application/json -Body $review
```

[n8n 工作流](n8n-workflow.json)提供提交和审核入口。Webhook 设置 Header Auth，HTTP 节点配置 X-API-Key 凭据。使用 Test Webhook。容器环境填写可达的受控 API 地址。内存审核状态随单 worker 进程保留，重启后重新提交。

手动验收命令为 `.\.venv\Scripts\python.exe -m unittest -v test_tools test_graph`。参见[工程记录](CHECKS.md)与[Skill](SKILL.md)。原创 MIT，依赖保留各自许可。
