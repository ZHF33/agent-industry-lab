# OEE 损失复核 Agent

面向生产工程师。单看设备开机比例或良品率会漏掉速度损失；把三项百分比直接相加也会误算。输入复核编号、明确时点与说明，模型自主查规则、固定单机同品时段快照和计算工具，读取反馈，最多四轮交人工审核。

工具计算可用率A、性能P、首次通过质量Q、直接OEE及等价损失时间。合成样例A=5/6、P=5/6、Q=24/25，乘积与直接OEE均为2/3；停机、性能、质量损失分别600000、500000、100000毫秒。比率保留整数分子/分母，避免显示舍入影响核对。

零产出时直接比率可为0，质量因子保留空值；完全停机时性能也为空。性能超过1视为计数/理想节拍/时段口径冲突，拒绝而不裁到100%。生产工程师核对来源和首次通过口径后接受或退回报告。不改计数、不排产、不控制设备。

## 运行

准备 Python 3.11+、Ollama 及支持工具调用的模型。在 PowerShell 手动执行。

```powershell
cd examples/oee-loss-review
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:OEE_API_KEY = Read-Host '本地 API 密钥'
$env:OLLAMA_MODEL = 'qwen3:4b'
.\.venv\Scripts\python.exe -m uvicorn api:app --host 127.0.0.1 --port 8147 --workers 1
```

另一终端在相同目录提交和审核。

```powershell
$headers = @{'X-API-Key' = Read-Host '同一密钥'}
$case = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8147/triage -Headers $headers -ContentType application/json -Body (Get-Content sample.json -Raw -Encoding UTF8)
$case | ConvertTo-Json -Depth 20
$review = @{decision='approve'; reviewer='demo-reviewer'} | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8147/threads/$($case.thread_id)/review" -Headers $headers -ContentType application/json -Body $review
```

[n8n 工作流](n8n-workflow.json)提供提交和审核入口。Webhook 设置 Header Auth，HTTP 节点配置 X-API-Key 凭据。使用 Test Webhook。容器环境填写可达的受控 API 地址。内存审核状态随单 worker 进程保留，重启后重新提交。

手动验收命令为 `.\.venv\Scripts\python.exe -m unittest -v test_tools test_graph`。参见[工程记录](CHECKS.md)与[Skill](SKILL.md)。原创 MIT，依赖保留各自许可。
