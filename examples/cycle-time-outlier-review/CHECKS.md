# 工程记录

2026-12-03。新增设备节拍相对离群复核，与压力绝对阈值滞回、产量比率和传感器缺值校验不同：本例在一个同机同品声明窗口内计算中位数及原始MAD，提供相对偏离候选，不诊断故障。复用既有模型/工具/审核/API/n8n组件。

实际仅Python3.11 AST、JSON/n8n结构、Markdown链接/片段和Git差异静态检查及手推。未执行测试、模型、课堂或平台。预期排序后980,990,1000,1000,1010,1020,1040,2000,3000，中位1010；偏差排序0,10,10,10,20,30,30,990,1990，MAD=20。C08偏差990/20=99/2、C09=199/2，严格大于6，作为候选。没有加正态分布缩放或0.6745。

合同：5..31条，cycle_id为不同的1..32字符ASCII标识符，duration_ms为1..600000严格整数。重复、缺值、布尔/浮点/零拒绝，不自动丢点。机器/产品须匹配服务端固定值，单位ms、方法unscaled_median_mad_v1。阈值1..20整数倍，本例6，恰好等于不标记。中位数偶数时取中间两项平均，用Fraction保留半毫秒；MAD同法。

窗口声明跨度0..3600秒且必须正，窗口末端不晚于快照issued_at，快照不晚于as_of。末端年龄60秒含边界、61秒拒绝。declared_complete严格True但只是一项源声明。每条样本未提供独立发生时刻/产品证书，机器、产品和窗口归属不能独立证明；实际接入必须校核可信采集。初始化固定JSON只读一次共用。

MAD=0时全部ratio及review_candidate=None、flagged_cycle_ids=None、status=zero_mad_requires_review。即使只有一个不同值，也不能用epsilon伪造可比较的评分或把None当空列表。非零MAD时返回原始偏差、无量纲比值和候选；空列表仅表示本启发式未触发，不证明过程稳定、设备正常或产品合格。整个样本既作基线又被筛查，不是独立历史基线。

测试源码覆盖中位数/MAD手算、偶数精确分数、严格阈值边界、MAD零、原顺序保留、类型/重复身份、数量、产品范围、窗口/时效/单位、JSON重名键与工具参数；脚本模型测试结果反馈、纠错、轮限及人审，不算模型实机验证。排序时间O(N log N)，最多31项；输出O(N)，不迭代删点重算。

真实不足：6倍原始MAD是固定本地启发式，不是NIST改进Z分数阈值、概率或置信界。未建独立稳定基线、分布、趋势、自相关、采样代表性、测量误差或产品规格模型。少量或多峰样本、混工况、整体变慢可能误导，不能据此自动停机、判废或删除。生产需可信采集、工程评审、持久状态和身份，单进程内存/共享密钥仅本地MVP。

| 基建 | 使用及范围 |
| --- | --- |
| 模型接入与推理 | 回环 Ollama Chat 工具调用，每请求网络超时参数为 120 秒。实机未验证。 |
| API 契约 | FastAPI/Pydantic 输入限长、拒绝额外字段及不支持的复核批次或晚于复核时点的证据。 |
| 数据库与状态 | 单进程内存检查点，重启需重交。上线前需租户隔离和持久状态。 |
| Redis、缓存与限流 | 合成数据直接读，缓存暂不需要。使用单进程忙时拒绝。 |
| 对象存储 | 无附件，暂不需要。 |
| 向量、全文检索与 RAG | 固定范围的同机同品节拍样本按键读取，暂不需要。 |
| 异步队列 | 本地同步演示。生产长推理可改异步并配合有界队列。 |
| MCP 与业务适配器 | 使用本地白名单工具，暂无跨客户端协议需求。生产需受限设备节拍采样适配。 |
| 编排 | LangGraph 管理轮次和待审核状态，n8n 转发 HTTP。Dify 与额外 LangChain Agent 层会重复职责。平台未实机验证。 |
| 容器与代理 | 仅回环单进程，本例直接启动。部署时评估代理超时、TLS 与健康检查。 |
| 观测与评估 | 记录工具名称、参数、结果和轮次。失败回传已保存的工具轨迹。生产需持久指标及独立评估样本。 |
| 认证、密钥与审计 | 本地共享密钥读环境变量，生产需审核者身份绑定、密钥轮换和访问审计。 |
| 幂等、超时与重试 | 无隐式应用重试，提交重发可能产生新线程。人工审核通过同一线程恢复；完成后拒绝再次审核。 |
| 审批与备份恢复 | 只审核报告。内存态不做备份，持久化后需恢复演练。 |





2026-12-03核查官方接口：Ollama工具消息反馈、LangGraph interrupt及同thread恢复、FastAPI请求体、n8n HTTP转发。四项直接依赖保持精确版本，传递依赖未完整锁定；不安装、不推理。原创MIT，第三方许可保留。

[NIST原始MAD](https://www.itl.nist.gov/div898/software/dataplot/refman2/auxillar/mad.htm) · [NIST离群检测边界](https://www.itl.nist.gov/div898/handbook/eda/section3/eda35h.htm) · [Ollama](https://docs.ollama.com/capabilities/tool-calling) · [LangGraph](https://docs.langchain.com/oss/python/langgraph/interrupts) · [FastAPI](https://fastapi.tiangolo.com/tutorial/body/) · [n8n](https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.httprequest/) · [Dify](https://docs.dify.ai/en/home)

发布前只读核对：origin为ZHF33/agent-industry-lab，credential.username=ZHF33，ff-only同步完成，Actions enabled=False。PyPI四项精确版本均有未撤回构件，Python声明兼容3.11；没有安装依赖、运行模型或导入平台，catalog各verified保持false。
