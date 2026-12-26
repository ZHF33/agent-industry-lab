# 双传感器滞后候选复核 Agent

供设备数据工程师复核等间隔、同向响应的双传感器轨迹。输入复核编号、时点和说明，模型自主选择规则、信号与评分工具，回读结果，最多四轮后交人工接受/退回。

在固定共同A窗口内比较有限正负滞后，使用精确Pearson相关平方并保留相关方向。合成样例8个共同配对，+2采样步（2000毫秒）得正相关平方1，且位于搜索边界。输出候选分数、并列/弱匹配/常量不可评分状态与选定配对依据；只有分数达到合成下限且唯一才选定。有限搜索结果不是因果、物理延迟或时钟故障证明，不自动移位资料、改时钟、控制设备或发送业务消息。

## 运行

准备 Python 3.11+、Ollama 及支持工具调用的模型。在 PowerShell 手动执行。

```powershell
cd examples/sensor-lag-review
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:SENSOR_LAG_API_KEY = Read-Host '本地 API 密钥'
$env:OLLAMA_MODEL = 'qwen3:4b'
.\.venv\Scripts\python.exe -m uvicorn api:app --host 127.0.0.1 --port 8165 --workers 1
```

另一终端在相同目录提交和审核。

```powershell
$headers = @{'X-API-Key' = Read-Host '同一密钥'}
$case = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8165/triage -Headers $headers -ContentType application/json -Body (Get-Content sample.json -Raw -Encoding UTF8)
$case | ConvertTo-Json -Depth 20
$review = @{decision='approve'; reviewer='demo-reviewer'} | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8165/threads/$($case.thread_id)/review" -Headers $headers -ContentType application/json -Body $review
```

[n8n 工作流](n8n-workflow.json)提供提交和审核入口。Webhook 设置 Header Auth，HTTP 节点配置 X-API-Key 凭据。使用 Test Webhook。容器环境填写可达的受控 API 地址。内存审核状态随单 worker 进程保留，重启后重新提交。

手动验收命令为 `.\.venv\Scripts\python.exe -m unittest -v test_tools test_graph`。参见[工程记录](CHECKS.md)与[Skill](SKILL.md)。原创 MIT，依赖保留各自许可。
