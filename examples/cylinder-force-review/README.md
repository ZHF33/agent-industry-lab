# 双腔气缸理想推力复核 Agent

供机械与气动工程师复核双作用单杆气缸的理想伸出推力。输入复核身份、时点与说明，模型自主选择规则、气缸资料和计算工具，读取结果，最多四轮后交人工接受或退回报告。

合成样例缸径40mm、杆径20mm，无杆腔400±10kPa表压、杆腔100±5kPa表压；理想推力系数为[249/2,271/2]乘π N，用向外圆周率界得到391.127955..425.6868N，跨过演示400N负载。输出两腔压力、全面积/环形面积、符号、分数界和比较证据。负值不截成零，名义值不代替区间结论。

这是理想静态压力模型，省略摩擦、动态、尺寸误差、杆屈曲与安全系数；报告审核不构成承载、夹持或起吊安全放行，不控制阀门、不改压力、不发业务消息。

## 运行

准备Python 3.11+、Ollama及支持工具调用的模型。在PowerShell手动执行。

```powershell
cd examples/cylinder-force-review
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:CYLINDER_FORCE_API_KEY = [System.Net.NetworkCredential]::new('', (Read-Host '本地 API 密钥' -AsSecureString)).Password
$env:OLLAMA_MODEL = 'qwen3:4b'
.\.venv\Scripts\python.exe -m uvicorn api:app --host 127.0.0.1 --port 8168 --workers 1
```

另一终端在相同目录提交和审核。

```powershell
$headers = @{'X-API-Key' = [System.Net.NetworkCredential]::new('', (Read-Host '同一密钥' -AsSecureString)).Password}
$case = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8168/triage -Headers $headers -ContentType application/json -Body (Get-Content sample.json -Raw -Encoding UTF8)
$case | ConvertTo-Json -Depth 20
$review = @{decision='approve'; reviewer='demo-reviewer'} | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8168/threads/$($case.thread_id)/review" -Headers $headers -ContentType application/json -Body $review
```

[n8n工作流](n8n-workflow.json)提供提交和审核入口。Webhook设置Header Auth，HTTP节点配置X-API-Key凭据。使用Test Webhook；容器环境填写可达的受控API地址。单worker内存态在进程重启后需重新提交。API密钥属于服务端认证配置，不放入工单描述或模型上下文。

手动验收命令为 `.\.venv\Scripts\python.exe -m unittest -v test_tools test_graph`。预期与检查范围见[工程记录](CHECKS.md)，复核步骤见[Skill](SKILL.md)。原创MIT，依赖保留各自许可。
