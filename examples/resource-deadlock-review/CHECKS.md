# 工程记录

2026-11-29。新场景为工装资源等待环证据复核，与前置依赖拓扑排序不同：边来自同一快照内“请求资源→当前持有人”，不是预先声明的任务前置关系。复用既有Ollama/LangGraph/FastAPI/n8n组件，新增所有权验证、等待图和环的逐边见证。

仅进行AST语法、JSON/n8n结构、链接、Git差异静态检查及人工逻辑推演。未执行测试、模型、课堂脚本或平台导入。测试预期：A→B→A，JIG-2/JIG-1对应两边；C被阻塞但不在所返回环上。删A等待后无环；仅C等待无占用JIG-3时不生成阻塞边；不可重入自等待为A→A。两个独立环只取按编号排序发现的首环，不宣称找全。

合同：任务/资源各1–12个不重复ASCII编号，编号1–32字符；占用行最多12且资源唯一持有人，等待最多48且任务/资源组合不重复，所有引用必须已声明。只接受exclusive_nonreentrant及all_required；多实例、可重入、共享锁、任选一个资源即可、抢占及租约释放不在算法证明前提内。atomic_snapshot与declared_complete必须是布尔True，但只能证明输入声明，不能独立证明采集一致性。未来/跨域证据拒绝；快照60秒含边界，61秒拒绝。每次初始化只读一次固定JSON。

手推：持有人映射JIG-1→A、JIG-2→B；请求A/JIG-2形成A→B，请求B/JIG-1形成B→A，C/JIG-1形成C→A。深度优先访问A、B时，B指向仍在当前路径的A，取当前路径片段并补A形成闭合见证。访问完成节点的边不是新环；无持有人请求单列。图按编号稳定遍历，只取一条见证，blocked_tasks是有已占用资源请求的任务，不是所有死锁任务集合。

图搜索本体O(V+E)，加排序O(V log V+E log E)，见证逐边查表最多O(VE)，在固定12/48上限内；递归深度最多12。没有资源侧事务、数据库锁检测、设备锁释放或牺牲任务选择。固定文件和内存检查点均为教学MVP，生产需可信同步采集、身份、持久证据及独立恢复规则。网络timeout参数是阻塞I/O等待，不承诺总请求硬截止；四轮也不构成严格墙钟预算。

| 基建 | 使用及范围 |
| --- | --- |
| 模型接入与推理 | 回环 Ollama Chat 工具调用，每请求网络超时参数为 120 秒。实机未验证。 |
| API 契约 | FastAPI/Pydantic 输入限长、拒绝额外字段及不支持的单元或晚于复核时点的证据。 |
| 数据库与状态 | 单进程内存检查点，重启需重交。上线前需租户隔离和持久状态。 |
| Redis、缓存与限流 | 合成数据直接读，缓存暂不需要。使用单进程忙时拒绝。 |
| 对象存储 | 无附件，暂不需要。 |
| 向量、全文检索与 RAG | 固定范围的资源快照与等待规则按键读取，暂不需要。 |
| 异步队列 | 本地同步演示。生产长推理可改异步并配合有界队列。 |
| MCP 与业务适配器 | 使用本地白名单工具，暂无跨客户端协议需求。生产需受限资源占用/等待快照适配。 |
| 编排 | LangGraph 管理轮次和待审核状态，n8n 转发 HTTP。Dify 与额外 LangChain Agent 层会重复职责。平台未实机验证。 |
| 容器与代理 | 仅回环单进程，本例直接启动。部署时评估代理超时、TLS 与健康检查。 |
| 观测与评估 | 记录工具名称、参数、结果和轮次。失败回传已保存的工具轨迹。生产需持久指标及独立评估样本。 |
| 认证、密钥与审计 | 本地共享密钥读环境变量，生产需审核者身份绑定、密钥轮换和访问审计。 |
| 幂等、超时与重试 | 无隐式应用重试，提交重发可能产生新线程。人工审核通过同一线程恢复；完成后拒绝再次审核。 |
| 审批与备份恢复 | 只审核报告。内存态不做备份，持久化后需恢复演练。 |


2026-11-29核查官方接口，直接依赖沿用上一项目四项精确版本；传递依赖未做完整锁定，安装器解析。模型工具请求/结果消息、LangGraph检查点与interrupt/Command恢复、FastAPI请求体、n8n HTTP错误转发使用官方接口。来源与许可各自保留；源码原创MIT。

[Ollama工具调用](https://docs.ollama.com/capabilities/tool-calling) · [LangGraph暂停恢复](https://docs.langchain.com/oss/python/langgraph/interrupts) · [FastAPI请求体](https://fastapi.tiangolo.com/tutorial/body/) · [n8n HTTP Request](https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.httprequest/) · [Dify职责参考](https://docs.dify.ai/en/home) · [PostgreSQL死锁原理参考](https://www.postgresql.org/docs/current/explicit-locking.html#LOCKING-DEADLOCKS)

发布前只读核对：仓库credential.username为ZHF33，origin指向ZHF33/agent-industry-lab，ff-only同步无新增远端提交；GitHub Actions权限接口enabled=False。已读取四项PyPI精确版本元数据，版本存在且有未撤回构件，声明Python要求兼容3.11；没有执行依赖安装或模型推理。
