# 储液名义周转区间复核 Agent

面向过程工程师，复核恒存量、定常通流、同控制体、单液相且体积口径一致时的名义周转 t=V/Q。V为L，Q为L/min。它表示库存相对于流量的名义时间尺度，不能作为实际最短/最长或单分子停留时间、清洗消毒、反应完成或安全放行结论。

样例 V=1000±100 L、Q=100±10 L/min：名义10 min；保守外包络下界900/110=90/11，上界1100/90=110/9 min。12 min为固定合成筛查预算，完整区间跨界，time_budget_status=crosses_budget。不能因名义10小于12就认定全区间满足。两误差是合成界，不声明统计独立性或置信区间，也不承诺所有端点同时真实可达。

用户提交sample.json工单；inventory_snapshot.json提供合成储液体积、稳定流量、绝对误差、完整单位和五项真正true声明。领域四个数必须严格整数，完整V/Q输入区间下界严格正且上界分别不超过1000000 L、100000 L/min。快照与策略的source/review/vessel身份固定，两份证据与as_of相差0..60秒，含微秒边界，拒绝未来及重复JSON键。

流程：工单 → LangGraph最多四轮模型自主选择lookup_policy/lookup_inventory/compute_turnover → 执行只读工具并读取反馈 → 引用精确source → nominal_turnover_review中断 → 具名approve/reject。execute成功给模型list；result.turnover_report直接保留最新成功计算dict，含volume_l、flow_l_min、nominal_turnover_minutes三端Fraction字符串、time_budget_status、raw_inputs及warnings。模型文字在advice_untrusted中；确定性报告不被模型文字覆盖。

在本目录使用Python 3.11+环境，准备支持工具调用的本地Ollama，然后配置密钥与模型：

```powershell
python -m pip install -r requirements.txt
$env:NOMINAL_TURNOVER_API_KEY = '<本地生成的密钥>'
$env:OLLAMA_MODEL = 'qwen3:4b'
python -m uvicorn api:app --host 127.0.0.1 --port 8172 --workers 1
```

POST /triage发送sample.json并带X-API-Key；返回thread_id、pending_review及result。POST /threads/{thread_id}/review发送{"decision":"approve","reviewer":"具名审阅者"}或reject。批准只认可报告，actions_executed/vessel_controlled/flow_updated恒false；无泵、阀、排程、消息或流量控制工具。API单进程内存会话重启丢失；缺密钥503、错密钥401、忙429、输入422、代理失败502，异常正文不回传。

n8n-workflow.json含提交和复核两条三节点链，默认inactive，不含credentials键或凭据值。部署方在界面配置Webhook Header Auth与HTTP Header Auth，后者头名X-API-Key。两分支转发响应body及statusCode；跨容器需另配地址。模板的节点版本及配置边界见CHECKS.md。

[SKILL.md](SKILL.md)为使用边界，[CHECKS.md](CHECKS.md)记录实际静态检查、手推、基建取舍与许可证。
