# 振动采样窗口复核 Agent

面向设备状态分析员。输入复核编号、时点和说明，模型自主读取单轴速度窗口、规则和RMS工具，先检查采样完整性、等间隔、单位及削顶，再读取计算结果，最多四轮交人工审核。

工具对4..64个有符号速度样本计算均值、总均方、去均值均方及RMS，展示毫米/秒。样例8点交替3000/−1000微米/秒：直流均值1.000、总RMS2.236、去均值RMS2.000毫米/秒。筛查用精确去均值均方比较演示阈值平方，不受显示舍入影响。

仅分析这段离散记录，不计算频谱、不做加速度积分或频带认证，不诊断轴承故障，也不代表ISO设备判级。等间隔时间戳和未削顶声明不是现场采集质量证明。分析员核对记录和口径后接受或退回报告；不发维修消息、不调整传感器、不控制设备。去均值RMS为0也不能证明设备健康。

## 运行

准备 Python 3.11+、Ollama 及支持工具调用的模型。在 PowerShell 手动执行。

```powershell
cd examples/vibration-window-review
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:VIBRATION_API_KEY = Read-Host '本地 API 密钥'
$env:OLLAMA_MODEL = 'qwen3:4b'
.\.venv\Scripts\python.exe -m uvicorn api:app --host 127.0.0.1 --port 8154 --workers 1
```

另一终端在相同目录提交和审核。

```powershell
$headers = @{'X-API-Key' = Read-Host '同一密钥'}
$case = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8154/triage -Headers $headers -ContentType application/json -Body (Get-Content sample.json -Raw -Encoding UTF8)
$case | ConvertTo-Json -Depth 20
$review = @{decision='approve'; reviewer='demo-reviewer'} | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8154/threads/$($case.thread_id)/review" -Headers $headers -ContentType application/json -Body $review
```

[n8n 工作流](n8n-workflow.json)提供提交和审核入口。Webhook 设置 Header Auth，HTTP 节点配置 X-API-Key 凭据。使用 Test Webhook。容器环境填写可达的受控 API 地址。内存审核状态随单 worker 进程保留，重启后重新提交。

手动验收命令为 `.\.venv\Scripts\python.exe -m unittest -v test_tools test_graph`。参见[工程记录](CHECKS.md)与[Skill](SKILL.md)。原创 MIT，依赖保留各自许可。
