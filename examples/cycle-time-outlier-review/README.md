# 设备节拍离群复核 Agent

面向工艺工程师。少量长节拍可能拉高均值，不同产品混在一起也会制造错误比较。输入复核批次编号、明确时点与说明，模型自主读取固定规则、同机同品样本及中位数/MAD工具结果，最多四轮交人工审核。

合成样例中位数1010ms，原始MAD为20ms。使用服务端固定的严格“绝对偏差/MAD > 6”启发式，C08和C09列为相对偏离候选。逐条保留原始时长、偏差、比值与候选状态。MAD为零时不补小数、不继续评分，转人工复核。

工程师核对原记录、采样口径、产品/工况与候选原因后接受或退回报告。该规则不等于标准改进Z分数、故障概率或过程能力判定；未标记也不证明过程稳定。不删记录、不改设备、不自动判废产品。

## 运行

准备 Python 3.11+、Ollama 及支持工具调用的模型。在 PowerShell 手动执行。

```powershell
cd examples/cycle-time-outlier-review
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:CYCLE_API_KEY = Read-Host '本地 API 密钥'
$env:OLLAMA_MODEL = 'qwen3:4b'
.\.venv\Scripts\python.exe -m uvicorn api:app --host 127.0.0.1 --port 8144 --workers 1
```

另一终端在相同目录提交和审核。

```powershell
$headers = @{'X-API-Key' = Read-Host '同一密钥'}
$case = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8144/triage -Headers $headers -ContentType application/json -Body (Get-Content sample.json -Raw -Encoding UTF8)
$case | ConvertTo-Json -Depth 20
$review = @{decision='approve'; reviewer='demo-reviewer'} | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8144/threads/$($case.thread_id)/review" -Headers $headers -ContentType application/json -Body $review
```

[n8n 工作流](n8n-workflow.json)提供提交和审核入口。Webhook 设置 Header Auth，HTTP 节点配置 X-API-Key 凭据。使用 Test Webhook。容器环境填写可达的受控 API 地址。内存审核状态随单 worker 进程保留，重启后重新提交。

手动验收命令为 `.\.venv\Scripts\python.exe -m unittest -v test_tools test_graph`。参见[工程记录](CHECKS.md)与[Skill](SKILL.md)。原创 MIT，依赖保留各自许可。
