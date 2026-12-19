# 直流馈线压降复核 Agent

供电气与设备工程师复核合成直流馈线计算。输入复核编号、时点和说明，模型自主选择规则、馈线和计算工具，回读结果，在四轮上限内生成带来源报告，等待人工接受/退回。

样例双线各10米、截面2.5平方毫米，合成电阻率17500皮欧姆米、固定20°C、10安培恒流、24伏电源：回路0.14欧姆，压降1.4伏，模型负载端22.6伏，线损14瓦。保留精确分数和假定电流不可行标记。系数与最低电压均为演示值，不是材料证书或选线标准。只审核报告；不决定载流量、保护器件、安装合规或交流阻抗，不控制设备或发业务消息。

## 运行

准备 Python 3.11+、Ollama 及支持工具调用的模型。在 PowerShell 手动执行。

```powershell
cd examples/dc-feeder-drop-review
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:DC_FEEDER_API_KEY = Read-Host '本地 API 密钥'
$env:OLLAMA_MODEL = 'qwen3:4b'
.\.venv\Scripts\python.exe -m uvicorn api:app --host 127.0.0.1 --port 8159 --workers 1
```

另一终端在相同目录提交和审核。

```powershell
$headers = @{'X-API-Key' = Read-Host '同一密钥'}
$case = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8159/triage -Headers $headers -ContentType application/json -Body (Get-Content sample.json -Raw -Encoding UTF8)
$case | ConvertTo-Json -Depth 20
$review = @{decision='approve'; reviewer='demo-reviewer'} | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8159/threads/$($case.thread_id)/review" -Headers $headers -ContentType application/json -Body $review
```

[n8n 工作流](n8n-workflow.json)提供提交和审核入口。Webhook 设置 Header Auth，HTTP 节点配置 X-API-Key 凭据。使用 Test Webhook。容器环境填写可达的受控 API 地址。内存审核状态随单 worker 进程保留，重启后重新提交。

手动验收命令为 `.\.venv\Scripts\python.exe -m unittest -v test_tools test_graph`。参见[工程记录](CHECKS.md)与[Skill](SKILL.md)。原创 MIT，依赖保留各自许可。
