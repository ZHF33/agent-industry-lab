# 4–20 mA电流环量程复核 Agent

供仪表工程师复核单通道读数、量程映射和越界证据。输入复核编号、时点和说明，模型自主选择规则、读数与计算工具，回读结果，最多四轮后交人工接受或退回报告。

合成量程4–20 mA对应0–1000 kPa表压，读数12000±100微安得到1975/4..2025/4 kPa表压。工具保留电流区间、精确映射斜率、数学投影与可支持的压力区间；电流区间部分或全部越过映射端点时，压力区间留空，不截断、不冒充有效读数。误差仅为声明绝对界，演示目标带不是安全标准；不据此诊断断线、采用未知设备故障阈值、修改PLC量程、控制阀门或发业务消息。

## 运行

准备Python 3.11+、Ollama及支持工具调用的模型。在PowerShell手动执行。

```powershell
cd examples/current-loop-range-review
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:CURRENT_LOOP_RANGE_API_KEY = [System.Net.NetworkCredential]::new('', (Read-Host '本地 API 密钥' -AsSecureString)).Password
$env:OLLAMA_MODEL = 'qwen3:4b'
.\.venv\Scripts\python.exe -m uvicorn api:app --host 127.0.0.1 --port 8167 --workers 1
```

另一终端在相同目录提交和审核。

```powershell
$headers = @{'X-API-Key' = [System.Net.NetworkCredential]::new('', (Read-Host '同一密钥' -AsSecureString)).Password}
$case = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8167/triage -Headers $headers -ContentType application/json -Body (Get-Content sample.json -Raw -Encoding UTF8)
$case | ConvertTo-Json -Depth 20
$review = @{decision='approve'; reviewer='demo-reviewer'} | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8167/threads/$($case.thread_id)/review" -Headers $headers -ContentType application/json -Body $review
```

[n8n工作流](n8n-workflow.json)提供提交和审核入口。Webhook设置Header Auth，HTTP节点配置X-API-Key凭据。使用Test Webhook；容器环境填写可达的受控API地址。单worker内存态在进程重启后需重新提交。API密钥属于服务端认证配置，不放入工单描述或模型上下文。

手动验收命令为 `.\.venv\Scripts\python.exe -m unittest -v test_tools test_graph`。预期与检查范围见[工程记录](CHECKS.md)，复核步骤见[Skill](SKILL.md)。原创MIT，依赖保留各自许可。
