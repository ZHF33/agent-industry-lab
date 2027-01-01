# 泵相似定律复核 Agent

面向泵工程师与设备工程师，把“转速减半，所以肯定节能且能选型”的口头结论拆成可核对的理想计算、输入假设和人工复核。针对同一离心泵、同一叶轮直径、同一流体及同源相似工作点，在恒效率假设下，用转速比例 r 投影 Qr、Hr²、轴功率 Pr³。目标转速误差保留为完整闭区间，Fraction 字符串避免浮点比较误差。

样例：2000 rpm 参考点，100 L/min、40 m、10000 W；目标1000±100 rpm。名义结果50 L/min、10 m、1250 W；轴功率区间3645/4–6655/4 W跨越1500 W合成预算。预算只是筛查，不代表真实系统曲线交点、电功率或选型安全保证。reference_values_exact=true只声明简化模型中的名义精确，不声明实测无误差。

流程：提交工单 → LangGraph最多四轮自主选择lookup_policy/lookup_pump/project_affinity → 读取工具反馈与精确source → 保留计算报告 → pump_affinity_review中断 → 具名approve/reject。execute返回列表；result.affinity_report直接给出最新成功计算dict。所有动作标记恒false，无VFD、阀门或消息工具。

输入为sample.json工单与pump_snapshot.json泵快照，包括参考转速/流量/扬程/轴功率、目标转速及绝对误差、单位与明确假设；输出为含精确区间、power_budget_status、raw_inputs、warnings、工具来源与人审状态的JSON。技能入口见[SKILL.md](SKILL.md)，领域测试源码见[test_tools.py](test_tools.py)，图控制测试见[test_graph.py](test_graph.py)，预期边界见[CHECKS.md](CHECKS.md)。

在本目录准备Python 3.11环境，本地Ollama需支持工具调用。以下是后续运行步骤：

```powershell
python -m pip install -r requirements.txt
$env:PUMP_AFFINITY_API_KEY = '<本地生成的密钥>'
$env:OLLAMA_MODEL = 'qwen3:4b'
python -m uvicorn api:app --host 127.0.0.1 --port 8171 --workers 1
```

向POST /triage发送sample.json，使用X-API-Key头。返回thread_id和pending_review；向POST /threads/{thread_id}/review发送{"decision":"approve","reviewer":"具名审阅者"}或reject。批准仅认可报告。单进程内存会话重启丢失；忙时429，缺密钥503，错密钥401，代理执行失败502且不回传异常正文。

可选n8n模板含两条三节点链，分别提交与复核；在n8n界面分别配置Webhook Header Auth和HTTP Header Auth，后者头名X-API-Key，值与API环境变量一致。模板默认inactive，无凭据值，HTTP响应按body与statusCode原样转发。跨容器时需在部署环境调整回环地址。校验记录及执行范围见[CHECKS.md](CHECKS.md)。
