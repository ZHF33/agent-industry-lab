# 工程记录

2026-12-09。独立场景：两工序顺序流水排程。每项任务都需先A机再B机，优化共同排列；与two-machine-balance-review把每项分给两台可互换机器不同，不能复用那个“最小ID锚定首机”的对称删半逻辑。复用模型循环、LangGraph人审、FastAPI和n8n，不接MES派工。

## 合同、递推与最优性范围

固定STAGE-A/MC-A和STAGE-B/MC-B专用阶段。快照两阶段均available严格True，任务全部就绪、不可抢占、无限中间缓冲、零转运、完整声明严格True；政策固定无换型/日历的共同排列模型。声明不是独立现场证据。1..7唯一ASCII任务ID，每项精确字段job_id/stage_a_s/stage_b_s，两工时1..3600严格整数秒，拒绝布尔/小数/零。阶段字段精确、ID/机器映射匹配，单位s。来源同review、不晚于复核、60秒含边界，61秒拒绝；JSON重名键拒绝。

固定排列时A最早连续加工，B_i.start=max(A_i.end,B_(i−1).end)，再加B工时。max同时满足自身前置与资源互斥；该无换型/转运/释放时刻/阻塞模型下，人为延迟不会降低任何后续最早完成时点。初始两机都从假设相对0可用。专用阶段不互换，不允许拆任务或B在A前。

排列空间N!，最大7!=5040；先检查预算再进入permutations，不返回半途的假最优。逐排列模拟，key=(makespan,job_id元组)选择稳定并列；完整枚举后optimal_within_model=True，只覆盖当前共同排列模型，不声称一般车间或实际生产全局最优。时间O(N*N!)、额外工作/结果空间O(N)，不保存所有排列。

样例任务A(3,4)、B(2,5)、C(4,1)：B/A/C的A时间0–2、2–5、5–9，B时间2–7、7–11、11–12，完成12。A/B/C完成13。三个任务6排列。下界max(sumA+minB,minA+sumB,max(a_i+b_i))=max(10,12,7)=12，因此样例达下界。下界推导：A最后完成后还有其B工时；首个B至少等一个A完成且要加工所有B；单任务两工序链不能缩短。通用gap_to_lower_bound_s是到这个下界的差，不冒称到真实最优值的差。

报告idle_within_horizon_s在共同[0,makespan]范围计空闲，A=12−9=3、B=12−10=2，A含末尾等待；不是实测停机时间。时间线仅相对偏移，无真实预订、日历或资源锁。

## 流程、实际检查与预期测试

模型自主选择三工具并读role=tool反馈，最多四轮、每轮三调用，固定参数/范围、三工具成功和至少一个来源ID引用后形成advice_untrusted和结构化flowshop_report。引用不保证解释真实。失败502回传已保存工具轨迹，忙时429；人审同thread恢复，完成后409拒绝重复审核。人工只接受或退回报告。

实际仅Python3.11 AST、JSON/禁用n8n结构、Markdown链接/片段/围栏、Git差异静态检查及人工推演，未执行测试、课堂、模型或平台。源码预期覆盖样例12/下界/6排列/时间线约束、原序13、单任务7秒、相同工时稳定并列、输入反转、预算5拒绝6排列、8任务拒绝、工时类型/范围/重复ID/声明/资源/单位/时效，以及工具纠错/轮限/人审；手动命令见README。

## 完整基建评估

| 基建 | 使用及范围 |
| --- | --- |
| 模型接入与推理 | 回环 Ollama Chat 工具调用，每请求网络超时参数为 120 秒。实机未验证。 |
| API 契约 | FastAPI/Pydantic 输入限长、拒绝额外字段及不支持的复核或晚于复核时点的证据。 |
| 数据库与状态 | 单进程内存检查点，重启需重交。上线前需租户隔离和持久状态。 |
| Redis、缓存与限流 | 合成数据直接读，缓存暂不需要。使用单进程忙时拒绝。 |
| 对象存储 | 无附件，暂不需要。 |
| 向量、全文检索与 RAG | 固定范围的固定任务工时按键读取，暂不需要。 |
| 异步队列 | 本地同步演示。生产长推理可改异步并配合有界队列。 |
| MCP 与业务适配器 | 使用本地白名单工具，暂无跨客户端协议需求。生产需受限任务/资源状态适配。 |
| 编排 | LangGraph 管理轮次和待审核状态，n8n 转发 HTTP。Dify 与额外 LangChain Agent 层会重复职责。平台未实机验证。 |
| 容器与代理 | 仅回环单进程，本例直接启动。部署时评估代理超时、TLS 与健康检查。 |
| 观测与评估 | 记录工具名称、参数、结果和轮次。失败回传已保存的工具轨迹。生产需持久指标及独立评估样本。 |
| 认证、密钥与审计 | 本地共享密钥读环境变量，生产需审核者身份绑定、密钥轮换和访问审计。 |
| 幂等、超时与重试 | 无隐式应用重试，提交重发可能产生新线程。人工审核通过同一线程恢复；完成后拒绝再次审核。 |
| 审批与备份恢复 | 只审核报告。内存态不做备份，持久化后需恢复演练。 |










## 真实不足与官方资料

不处理有限缓冲导致的阻塞、转运、换型、释放/交期、日历、故障、共享工装或多阶段多机选择；工时实际偏差未建模。无可信现场资源/任务采集和生产锁。共享密钥、自报审核者与内存态仅本地单进程MVP，生产需可信适配、持久身份与审计另行迭代。

2026-12-09研读[Google OR-Tools Job Shop](https://developers.google.com/optimization/scheduling/job_shop)的前置、机器互斥和makespan概念，本例不是该页面完整模型，也不安装OR-Tools。[Python permutations](https://docs.python.org/3.11/library/itertools.html#itertools.permutations)核对有限全排列迭代接口。递推/下界证明、数据与穷举实现原创，不复制求解器示例。

核查稳定接口：[Ollama](https://docs.ollama.com/capabilities/tool-calling)、[LangGraph中断恢复](https://docs.langchain.com/oss/python/langgraph/interrupts)、[FastAPI](https://fastapi.tiangolo.com/tutorial/body/)、[n8n HTTP响应](https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.httprequest/)、[Dify职责](https://docs.dify.ai/en/home)。平台未实机验证；四项直接依赖精确版本，传递依赖未完整锁定，不安装。原创MIT，第三方许可保留。

实际元数据核对：ZHF33账号匹配，GitHub Actions enabled=false；四项PyPI固定版本存在且有未撤回分发，未安装。七份Python（含两课堂脚本）3.11 AST、三JSON、六节点禁用工作流连接/HTTP状态转发、Markdown围栏/链接/Python和JSON片段检查完成。
