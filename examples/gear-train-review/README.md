# 复合齿轮轴速复核 Agent

供机械工程师核对普通定轴外啮合直齿轮链的逐级轴速和方向。输入复核编号、时点和说明，模型自主选择规则、传动链与计算工具，读取结果，最多四轮后交人工接受或退回。

合成样例两级：A轴900 rpm，经20/60齿得到B轴−300 rpm，B轴同轴15齿带动C轴45齿，得到+100 rpm。输出精确分数、每级齿轮身份/轴关系、带符号转速和合成目标带比较。负号使用所有平行轴同一观察方向；同轴刚性连接是必要声明。报告审核不下发驱动、不认证硬件、不替代齿形/强度/装配设计，也不计算未提供条件的转矩或功率。

## 运行

准备Python 3.11+、Ollama及支持工具调用的模型。在PowerShell手动执行。

```powershell
cd examples/gear-train-review
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:GEAR_TRAIN_API_KEY = [System.Net.NetworkCredential]::new('', (Read-Host '本地 API 密钥' -AsSecureString)).Password
$env:OLLAMA_MODEL = 'qwen3:4b'
.\.venv\Scripts\python.exe -m uvicorn api:app --host 127.0.0.1 --port 8166 --workers 1
```

另一终端在相同目录提交和审核。

```powershell
$headers = @{'X-API-Key' = [System.Net.NetworkCredential]::new('', (Read-Host '同一密钥' -AsSecureString)).Password}
$case = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8166/triage -Headers $headers -ContentType application/json -Body (Get-Content sample.json -Raw -Encoding UTF8)
$case | ConvertTo-Json -Depth 20
$review = @{decision='approve'; reviewer='demo-reviewer'} | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8166/threads/$($case.thread_id)/review" -Headers $headers -ContentType application/json -Body $review
```

[n8n工作流](n8n-workflow.json)提供提交和审核入口。Webhook设置Header Auth，HTTP节点配置X-API-Key凭据。使用Test Webhook；容器环境填写可达的受控API地址。单worker内存态在进程重启后需重新提交。API密钥属于服务端认证配置，不放入工单描述或模型上下文。

手动验收命令为 `.\.venv\Scripts\python.exe -m unittest -v test_tools test_graph`。预期与检查范围见[工程记录](CHECKS.md)，复核步骤见[Skill](SKILL.md)。原创MIT，依赖保留各自许可。
