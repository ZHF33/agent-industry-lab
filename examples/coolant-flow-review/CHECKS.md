# 工程记录

2026-12-01。新场景为冷却液测点流量累计，区别于能耗账单差分、压力滞回与冷链阈值区间：本例从速率曲线按实际时长估算通过体积。复用Ollama/LangGraph/FastAPI/n8n组件，新增不等间隔梯形累计与缺测阻断。

实际仅AST、JSON、Markdown链接/片段、n8n结构和Git差异静态检查及人工推演；未执行测试、模型、课堂脚本或平台。预期600→1200、1200→600各60秒，体积900+900mL；600→600共120秒为1200mL，总3000mL。删12:02点后，12:01..12:04为180秒超上限，只保留首段900mL/60秒估计，未知180秒，estimated_total=None。

合同：窗口服务端固定为12:00..12:04，跨度1..3600整数秒，2..32读数，时间带偏移且解析后为整秒、严格递增、全部在窗口内，必须有两端实际观测；不自动排序或补边界。流量0..6000整数mL/min，布尔/浮点/缺值拒绝。max_gap_seconds为正整数且最大600，本例120秒含边界可累计、121秒不累计。单位和段内linear模型均固定。declared_complete须布尔True，只是声明，不证明无漏采。

快照issued_at不能早于末读数且不晚于as_of。末读数年龄60秒含边界，61秒拒绝；范围、规则与快照先核对。窗口末点和快照issued_at不同，不用新包装时间替代旧读数新鲜度。初始化固定JSON只读一次，共用快照。没有外部时钟同步或真实采集适配。

累计公式(q_left+q_right)*seconds/120，因为两点平均先除2、mL/min换到秒再除60。Fraction精确保存模型内分数；不表示测量准确。每对独立判断间隔，超限跳过并保留理由；covered_seconds+unknown_seconds=window_seconds。若所有段超限，covered_segment_estimate=0且estimated_total=None；0不能冒充全窗零流量。O(N)时间与轨迹，最多31段。边界缺失拒绝，长段缺测为部分估计，两种状态分开。

测试源码覆盖不等间隔、恰好120秒、长间隔阻断、全缺覆盖、零/缺值、乱序/同刻、缺窗口端点、类型/单位、分秒精度、快照时间、60/61秒、行数/声明及白名单。脚本模型测试结果反馈、纠错、轮限、人审，不代替真实模型验证。模型advice_untrusted，引用字符串门槛不保证每句判断正确。

真实不足：瞬时流量之间是否线性无法从端点独立证明；采样内突发、传感器误差、回流、温度密度、计量溯源、净消耗与泄漏判断不在本例。实际长期累计优先评估可信累计表和复位证据；不能用本估计代替贸易计量。内存审核与共享密钥仍是单进程本地MVP，生产需身份、持久化、源时钟与恢复设计。

| 基建 | 使用及范围 |
| --- | --- |
| 模型接入与推理 | 回环 Ollama Chat 工具调用，每请求网络超时参数为 120 秒。实机未验证。 |
| API 契约 | FastAPI/Pydantic 输入限长、拒绝额外字段及不支持的管线或晚于复核时点的证据。 |
| 数据库与状态 | 单进程内存检查点，重启需重交。上线前需租户隔离和持久状态。 |
| Redis、缓存与限流 | 合成数据直接读，缓存暂不需要。使用单进程忙时拒绝。 |
| 对象存储 | 无附件，暂不需要。 |
| 向量、全文检索与 RAG | 固定范围的流量采样与累计规则按键读取，暂不需要。 |
| 异步队列 | 本地同步演示。生产长推理可改异步并配合有界队列。 |
| MCP 与业务适配器 | 使用本地白名单工具，暂无跨客户端协议需求。生产需受限流量时序适配。 |
| 编排 | LangGraph 管理轮次和待审核状态，n8n 转发 HTTP。Dify 与额外 LangChain Agent 层会重复职责。平台未实机验证。 |
| 容器与代理 | 仅回环单进程，本例直接启动。部署时评估代理超时、TLS 与健康检查。 |
| 观测与评估 | 记录工具名称、参数、结果和轮次。失败回传已保存的工具轨迹。生产需持久指标及独立评估样本。 |
| 认证、密钥与审计 | 本地共享密钥读环境变量，生产需审核者身份绑定、密钥轮换和访问审计。 |
| 幂等、超时与重试 | 无隐式应用重试，提交重发可能产生新线程。人工审核通过同一线程恢复；完成后拒绝再次审核。 |
| 审批与备份恢复 | 只审核报告。内存态不做备份，持久化后需恢复演练。 |




2026-12-01核查官方接口：Ollama工具消息反馈、LangGraph interrupt及同thread恢复、FastAPI请求体与n8n HTTP错误转发。直接依赖四项精确版本复用，传递依赖未完整锁定，安装器解析。原创MIT，第三方依赖和资料保留各自许可。

[Ollama](https://docs.ollama.com/capabilities/tool-calling) · [LangGraph](https://docs.langchain.com/oss/python/langgraph/interrupts) · [FastAPI](https://fastapi.tiangolo.com/tutorial/body/) · [n8n](https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.httprequest/) · [Dify](https://docs.dify.ai/en/home) · [NumPy梯形法原理参考](https://numpy.org/doc/stable/reference/generated/numpy.trapezoid.html)

发布前只读核对：origin=ZHF33/agent-industry-lab，credential.username=ZHF33，ff-only同步完成，GitHub Actions enabled=False。读取PyPI四项精确版本元数据，版本均有未撤回构件且Python要求兼容3.11；没有安装依赖。平台未实机执行，各verified标志保持false。
