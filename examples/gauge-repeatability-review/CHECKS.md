# 工程记录

2026-12-10。独立场景为同条件下单零件重复测量散布筛查，与gauge-calibration-review基于参考值和误差区间检查校准测点不同。也与cycle-time-outlier-review的MAD相对异常筛查不同：这里不删点、不定异常，保存全部读数并估算样本散布。复用模型循环、LangGraph人审、FastAPI和n8n转发。

## 契约与计算

同review、证据不晚于复核，快照60秒含边界，61秒拒绝。严格True的完整、相同条件、无调整与环境稳定声明；声明不是现场独立证据。固定G-01/P-01/OP-01/PROC-01四条件，每条精确字段、唯一ASCII reading_id，所有读数时点落在最多120秒含边界的采样窗口，窗口结束不晚于快照发布时间。5..30次，正整数1..10^9微米，分辨力严格整数1微米；拒绝布尔、小数、重复身份、混条件、超窗与错误单位。读取JSON时拒绝重名键。5是演示合同下限，不宣称普适标准。

计算先以第一读数为整数中心c，d_i=x_i−c，S=Σd_i、Q=Σd_i²。均值c+S/n，样本方差(nQ−S²)/(n(n−1))，Fraction保留精确有理数，避免浮点大数相减消减。Python整数在范围内精确；整体移位、输入重排不改变方差。显示在独立Decimal精度40上下文开平方，三位小数ROUND_HALF_UP。阈值用精确variance≤limit²，含等号；不比较舍入后的标准差。极差max−min。O(n)时间、O(n)额外空间；不增补或去除读数。

样例c=10000，偏移0/2/−2/1/−1，S=0,Q=10,n=5。均值10000，方差(5×10−0)/20=5/2，标准差√2.5显示1.581，极差4，精确2.5≤2²，within_demo_limit。它只是演示政策下的散布筛查，不是计量验收阈值。全部相同给0和zero_observed_spread=True，不代表无误差。没有参考真值不计算偏差，没有多零件/多操作员设计不计算完整R&R。只有同条件、独立且同方差等统计假设合适时，n−1估计量的总体方差无偏解释才适用；样本标准差本身不因此无偏。

## 流程、检查范围与测试预期

模型自主选择lookup_policy/lookup_readings/compute_repeatability并读role=tool反馈，四轮、每轮三调用上限。必须三工具成功且最终引用至少一个真实来源ID，才能形成advice_untrusted和结构化repeatability_report。来源出现不代表解释正确，人审仍检查结论。未知工具/错参数回传错误，超轮/模型失败保留已保存轨迹并502。LangGraph只暂停和恢复报告；无量具调整、删测量、零件放行或外发业务工具。

测试源码预期：样例均值/极差/精确方差/显示SD、整体移位900000000不变方差、反转读数不变、全相同标记、方差等于阈值平方含等号、方差6/5超过1²、强制显示0也不改变精确筛查；读数类型/数量/唯一性/条件/声明/单位/时效和窗口拒绝；脚本模型工具反馈、人审、纠错及轮限。手动命令见README。

本次仅静态Python3.11 AST、JSON和工作流结构、Markdown链接/围栏/代码片段、Git差异与人工公式推演。测试、课堂、模型与平台不执行；不安装依赖或启动服务。四个直接依赖精确固定，传递依赖尚未完整锁定。

## 完整基建评估

| 基建 | 使用及范围 |
| --- | --- |
| 模型接入与推理 | 回环 Ollama Chat 工具调用，每请求网络超时参数为 120 秒。实机未验证。 |
| API 契约 | FastAPI/Pydantic 输入限长、拒绝额外字段及不支持的复核或晚于复核时点的证据。 |
| 数据库与状态 | 单进程内存检查点，重启需重交。上线前需租户隔离和持久状态。 |
| Redis、缓存与限流 | 合成数据直接读，缓存暂不需要。使用单进程忙时拒绝。 |
| 对象存储 | 无附件，暂不需要。 |
| 向量、全文检索与 RAG | 固定范围的固定重复读数按键读取，暂不需要。 |
| 异步队列 | 本地同步演示。生产长推理可改异步并配合有界队列。 |
| MCP 与业务适配器 | 使用本地白名单工具，暂无跨客户端协议需求。生产需受限计量采集适配。 |
| 编排 | LangGraph 管理轮次和待审核状态，n8n 转发 HTTP。Dify 与额外 LangChain Agent 层会重复职责。平台未实机验证。 |
| 容器与代理 | 仅回环单进程，本例直接启动。部署时评估代理超时、TLS 与健康检查。 |
| 观测与评估 | 记录工具名称、参数、结果和轮次。失败回传已保存的工具轨迹。生产需持久指标及独立评估样本。 |
| 认证、密钥与审计 | 本地共享密钥读环境变量，生产需审核者身份绑定、密钥轮换和访问审计。 |
| 幂等、超时与重试 | 无隐式应用重试，提交重发可能产生新线程。人工审核通过同一线程恢复；完成后拒绝再次审核。 |
| 审批与备份恢复 | 只审核报告。内存态不做备份，持久化后需恢复演练。 |

## 真实不足与官方核查

窗口内环境稳定、无调整、同条件声明缺少独立采集证据；时间先后不证明样本独立，相关/漂移/粗分辨力会改变统计含义。仅单部件单操作者单量具短期样本，不估长期稳定性、系统偏差、测量不确定度或GRR百分比；演示阈值不能替代计量标准。共享密钥、自报审核者与内存检查点只适合单进程本地MVP；生产需可信身份、数据采集、持久化和恢复演练。无业务写操作。

2026-12-10阅读：[NIST散布指标](https://www.itl.nist.gov/div898/handbook/eda/section3/eda356.htm)核对样本方差/标准差/极差定义与尾部敏感性；[NIST采样时距](https://www.itl.nist.gov/div898/handbook/mpc/section4/mpc43.htm)核对短期与跨天/跨运行层次；[NIST R&R问题](https://www.itl.nist.gov/div898/handbook/mpc/section4/mpc41.htm)区分重复、再现、稳定及偏差。没有套用其研究设计或宣称认证。

核对接口：[Python Fraction](https://docs.python.org/3.11/library/fractions.html)、[Decimal平方根](https://docs.python.org/3.11/library/decimal.html)、[Ollama工具调用](https://docs.ollama.com/capabilities/tool-calling)、[LangGraph中断恢复](https://docs.langchain.com/oss/python/langgraph/interrupts)、[FastAPI模型](https://fastapi.tiangolo.com/tutorial/body/)、[n8n完整响应](https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.httprequest/)、[Dify职责](https://docs.dify.ai/en/home)。n8n延续4.2导出结构，未导入验证；Dify/额外LangChain Agent/RAG暂不需要。原创MIT，第三方许可保留。

实际元数据核对：Git凭据账号ZHF33，GitHub Actions enabled=false；四项PyPI固定版本均有未撤回分发且兼容Python3.11，未安装。gh不在当前PATH，改用Git凭据和只读GitHub API核对，凭据未输出或落盘。七份Python（含两课堂脚本）3.11 AST、三JSON、六节点禁用工作流连接/HTTP状态转发、五Markdown的围栏/链接/Python与JSON片段静态检查完成。
