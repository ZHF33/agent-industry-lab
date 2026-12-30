# 湿基／干基与脱水质量复核 Agent

供工程师复核均匀批次在干物质守恒假设下，到指定湿基目标的质量平衡。输入复核身份、时点与说明，模型自主选取规则、批次和计算工具，读取工具反馈，最多四轮后交人工接受或退回报告。

样例总质量100000g，湿基200±10‰，目标100‰。20%湿基等于25%干基；干物质区间79000..81000g，理论脱水10000..110000/9g，名义100000/9g，最终总质量790000/9..90000g。输出原输入、名义值与精确分数端点。带符号质量差始终保留；需要加水或区间跨目标时，脱水估计为空。审核只针对报告，不改加热器、不放行批次，不估热量、时间或产品质量。

## 运行

准备Python 3.11+、Ollama及支持工具调用的模型。在PowerShell手动执行。

```powershell
cd examples/moisture-basis-review
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:MOISTURE_BASIS_API_KEY = [System.Net.NetworkCredential]::new('', (Read-Host '本地 API 密钥' -AsSecureString)).Password
$env:OLLAMA_MODEL = 'qwen3:4b'
.\.venv\Scripts\python.exe -m uvicorn api:app --host 127.0.0.1 --port 8169 --workers 1
```

另一终端在相同目录提交和审核。

```powershell
$headers = @{'X-API-Key' = [System.Net.NetworkCredential]::new('', (Read-Host '同一密钥' -AsSecureString)).Password}
$case = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8169/triage -Headers $headers -ContentType application/json -Body (Get-Content sample.json -Raw -Encoding UTF8)
$case | ConvertTo-Json -Depth 20
$review = @{decision='approve'; reviewer='demo-reviewer'} | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8169/threads/$($case.thread_id)/review" -Headers $headers -ContentType application/json -Body $review
```

[n8n工作流](n8n-workflow.json)保持未启用，提供提交与人工审核入口。Webhook配置Header Auth，HTTP节点配置X-API-Key凭据；使用Test Webhook，容器需填写可达的受控API地址。单worker内存态重启需重交。密钥留在认证配置，不放入工单或模型上下文。

手动验收命令为 `.\.venv\Scripts\python.exe -m unittest -v test_tools test_graph`。源码发布期间未运行这些命令。预期与检查范围见[工程记录](CHECKS.md)，流程见[Skill](SKILL.md)。原创MIT，依赖保留各自许可。
