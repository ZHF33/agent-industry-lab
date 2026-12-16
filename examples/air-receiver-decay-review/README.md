# 储气罐压降复核 Agent

供能源工程师复核隔离储气罐两端点记录。输入复核编号、时点和说明，模型自主选择规则、储气罐和计算工具，读取结果，四轮上限后交人工审核。

工具把表压加当地大气压转成绝压，按温度修正理想气体库存，换算到明确的100000Pa/300K参考状态。样例1000升罐，绝压800000降至700000Pa、温度均300K、600秒，参考气量8000降至7000升，平均损失100参考升/分钟。

参考升不是未注明条件的标准升。降温可能导致降压而没有气量减少；校正库存增加时保留异常，不给负泄漏率。隔离、无用气、固定容积和代表性气温都是待工程师确认的前提，未建真实气体或测量不确定度。人工只审核报告，不操作阀门/压缩机、不外发维修消息。

## 运行

准备 Python 3.11+、Ollama 及支持工具调用的模型。在 PowerShell 手动执行。

```powershell
cd examples/air-receiver-decay-review
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:RECEIVER_DECAY_API_KEY = Read-Host '本地 API 密钥'
$env:OLLAMA_MODEL = 'qwen3:4b'
.\.venv\Scripts\python.exe -m uvicorn api:app --host 127.0.0.1 --port 8155 --workers 1
```

另一终端在相同目录提交和审核。

```powershell
$headers = @{'X-API-Key' = Read-Host '同一密钥'}
$case = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8155/triage -Headers $headers -ContentType application/json -Body (Get-Content sample.json -Raw -Encoding UTF8)
$case | ConvertTo-Json -Depth 20
$review = @{decision='approve'; reviewer='demo-reviewer'} | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8155/threads/$($case.thread_id)/review" -Headers $headers -ContentType application/json -Body $review
```

[n8n 工作流](n8n-workflow.json)提供提交和审核入口。Webhook 设置 Header Auth，HTTP 节点配置 X-API-Key 凭据。使用 Test Webhook。容器环境填写可达的受控 API 地址。内存审核状态随单 worker 进程保留，重启后重新提交。

手动验收命令为 `.\.venv\Scripts\python.exe -m unittest -v test_tools test_graph`。参见[工程记录](CHECKS.md)与[Skill](SKILL.md)。原创 MIT，依赖保留各自许可。
