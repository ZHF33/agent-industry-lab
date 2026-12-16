# 传感器直线拟合复核 Agent

供计量工程师复核3..12个参考值与读数配对。输入复核编号、时点、说明，模型自主读取规则/测点/拟合工具并读反馈，最多四轮交人审。精确有理数计算读数对参考值的普通最小二乘，报告斜率、截距、逐点残差和残差平方和。

样例参考0/10/20微米、读数1/12/21，斜率1、截距4/3微米，残差−1/3、2/3、−1/3，平方和2/3。固定方向为reading=a×reference+b；不能直接把系数写成反向标定。低残差不是准确度或校准证书。未处理两轴不确定度、外推或非线性。工程师接受/退回报告，不写参数、不放行产品、不外发消息。

## 运行

准备 Python 3.11+、Ollama 及支持工具调用的模型。在 PowerShell 手动执行。

```powershell
cd examples/sensor-linear-fit-review
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:LINEAR_FIT_API_KEY = Read-Host '本地 API 密钥'
$env:OLLAMA_MODEL = 'qwen3:4b'
.\.venv\Scripts\python.exe -m uvicorn api:app --host 127.0.0.1 --port 8156 --workers 1
```

另一终端在相同目录提交和审核。

```powershell
$headers = @{'X-API-Key' = Read-Host '同一密钥'}
$case = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8156/triage -Headers $headers -ContentType application/json -Body (Get-Content sample.json -Raw -Encoding UTF8)
$case | ConvertTo-Json -Depth 20
$review = @{decision='approve'; reviewer='demo-reviewer'} | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8156/threads/$($case.thread_id)/review" -Headers $headers -ContentType application/json -Body $review
```

[n8n 工作流](n8n-workflow.json)提供提交和审核入口。Webhook 设置 Header Auth，HTTP 节点配置 X-API-Key 凭据。使用 Test Webhook。容器环境填写可达的受控 API 地址。内存审核状态随单 worker 进程保留，重启后重新提交。

手动验收命令为 `.\.venv\Scripts\python.exe -m unittest -v test_tools test_graph`。参见[工程记录](CHECKS.md)与[Skill](SKILL.md)。原创 MIT，依赖保留各自许可。
