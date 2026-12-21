# 称重件数复核 Agent

供仓库与计量工程师复核单SKU称重件数，避免把净重除以平均单重后直接四舍五入。输入复核编号、时点和说明，模型自主选择规则、称重和整数可行区间工具，回读结果，在四轮上限内交人工接受/退回。

合成样例毛重102000±1000mg、皮重2000±100mg、单件990..1010mg：净重可行98900..101100mg，对应98..102件共五候选，选定件数留空。工具区分唯一、多解、无整数解和全负净重范围，保留计算依据。误差字段是声明的绝对边界，独立区间、单SKU、匹配容器皮重等前提需人工确认；不是置信区间、校准证书或库存放行。只审核报告，不改库存、不放行产品、不控制秤或发业务消息。

## 运行

准备 Python 3.11+、Ollama 及支持工具调用的模型。在 PowerShell 手动执行。

```powershell
cd examples/count-by-weight-review
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:COUNT_BY_WEIGHT_API_KEY = Read-Host '本地 API 密钥'
$env:OLLAMA_MODEL = 'qwen3:4b'
.\.venv\Scripts\python.exe -m uvicorn api:app --host 127.0.0.1 --port 8161 --workers 1
```

另一终端在相同目录提交和审核。

```powershell
$headers = @{'X-API-Key' = Read-Host '同一密钥'}
$case = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8161/triage -Headers $headers -ContentType application/json -Body (Get-Content sample.json -Raw -Encoding UTF8)
$case | ConvertTo-Json -Depth 20
$review = @{decision='approve'; reviewer='demo-reviewer'} | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8161/threads/$($case.thread_id)/review" -Headers $headers -ContentType application/json -Body $review
```

[n8n 工作流](n8n-workflow.json)提供提交和审核入口。Webhook 设置 Header Auth，HTTP 节点配置 X-API-Key 凭据。使用 Test Webhook。容器环境填写可达的受控 API 地址。内存审核状态随单 worker 进程保留，重启后重新提交。

手动验收命令为 `.\.venv\Scripts\python.exe -m unittest -v test_tools test_graph`。参见[工程记录](CHECKS.md)与[Skill](SKILL.md)。原创 MIT，依赖保留各自许可。
