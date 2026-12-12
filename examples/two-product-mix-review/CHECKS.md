# 工程记录

2026-12-12。独立场景：两产品在同周期机时与物料共享容量内选择整数产量、最大化合成贡献。与material-kitting-review的固定产品配比齐套、spare-order-quantity-review的单备件需求场景期望补货不同，本例是确定容量下可变产品组合。复用受控模型循环、LangGraph报告人审、FastAPI和n8n转发，不接MES派工。

## 合同与算法

固定SKU-A/SKU-B、PERIOD-01，piece产量，machine_minutes单位min、material_units单位piece。合成贡献点非真实利润。完整、资源专属、输入就绪、无换型损失声明严格True，不视作现场独立证据。同review、不晚于复核、快照60秒含边界，61秒拒绝；JSON重名键拒绝。

两产品精确字段且唯一ASCII ID，范围与政策一致。最低/最高产量0..20严格整数且min≤max，每资源单件用量1..1000整数，贡献0..10^6整数；容量精确两字段0..10000整数；拒绝布尔/小数、缺资源、单位错和超范围。两产品都消耗两种资源为本演示合同，零资源消耗产品暂不支持。

范围B_i=max_i−min_i+1，K=B_A×B_B≤441；先检预算，再对范围做product全枚举。每组合计算两个线性用量Σq_i×usage_i及贡献Σq_i×value_i，用量不超两项容量才可行。选key=(负贡献,总件数,按产品ID升序的产量元组)，确定性并列。没有保存所有候选；product会缓存两个有限取值池，时间O(K)，额外空间O(B_A+B_B)，两资源/产品数量固定。报告计数examined必须等于K，完整枚举只证明当前有限模型最优。

样例约束2a+3b≤10、3a+2b≤10，0≤a,b≤5且整数；目标7a+8b最大。a=0/1/2/3/4/5时可行b分别0..3/0..2/0..2/0/无/无，总11。36候选中最佳(2,2)，贡献30，机时10/10、物料10/10。两容量相加得a+b≤4，4件里只有(2,2)同时满足，两/三件贡献最多24，手推也支持该最优。不是实际时间排程；未建工序、共享工装、需求、良率、故障或换型。

最低组合单独留minimum_mix及resource_remaining/resource_deficit。用量均正，任何产量不低于最低量的组合用量也不低于最低组合；最低组合超容量是无可行的证据。仍完整枚举并给feasible_count=0，selected=None、status=no_feasible_mix、optimal_within_model=False，不把约束冲突当缺证或模型错误。若双方最低为2、机时容量9，最低用量10，机时缺1；搜索16组合全不可行。最低为0且容量0时，零产量是合法可行方案，不等于无解。

## 流程与检查范围

模型自主选择lookup_policy/lookup_products/optimize_mix并读取role=tool结果，最多四轮、每轮三调用，三工具成功且至少一个来源ID引用后形成advice_untrusted和mix_report。未知工具/错参数可回读错误纠正；引用不验证结论真实性。失败502带已保存轨迹，忙时429。LangGraph同thread恢复报告人审，完成后409拒绝重复审核。无派工、资源预留或外发业务工具。

测试源码预期：36/11计数，最佳2/2、30点和资源守恒；输入反转、全零贡献选0、贡献/总量并列按产量元组选择；最低超容量无解、16/0及缺1，零容量/零最低合法；预算35拒绝36、范围/布尔/小数/用量/身份/容量/单位/声明/时效/JSON重名；脚本模型读反馈、人审、纠错与轮限。手动命令见README。

实际仅静态Python3.11 AST、JSON/禁用工作流、Markdown链接/围栏/片段、Git差异及人工推演；未执行测试、课堂、模型或平台，不安装依赖或启动服务。四直接依赖精确固定，传递依赖未完整锁定。

## 完整基建评估

| 基建 | 使用及范围 |
| --- | --- |
| 模型接入与推理 | 回环 Ollama Chat 工具调用，每请求网络超时参数为 120 秒。实机未验证。 |
| API 契约 | FastAPI/Pydantic 输入限长、拒绝额外字段及不支持的复核或晚于复核时点的证据。 |
| 数据库与状态 | 单进程内存检查点，重启需重交。上线前需租户隔离和持久状态。 |
| Redis、缓存与限流 | 合成数据直接读，缓存暂不需要。使用单进程忙时拒绝。 |
| 对象存储 | 无附件，暂不需要。 |
| 向量、全文检索与 RAG | 固定范围的产品和资源按键读取，暂不需要。 |
| 异步队列 | 本地同步演示。生产长推理可改异步并配合有界队列。 |
| MCP 与业务适配器 | 使用本地白名单工具，暂无跨客户端协议需求。生产需受限产量/资源容量证据适配。 |
| 编排 | LangGraph 管理轮次和待审核状态，n8n 转发 HTTP。Dify 与额外 LangChain Agent 层会重复职责。平台未实机验证。 |
| 容器与代理 | 仅回环单进程，本例直接启动。部署时评估代理超时、TLS 与健康检查。 |
| 观测与评估 | 记录工具名称、参数、结果和轮次。失败回传已保存的工具轨迹。生产需持久指标及独立评估样本。 |
| 认证、密钥与审计 | 本地共享密钥读环境变量，生产需审核者身份绑定、密钥轮换和访问审计。 |
| 幂等、超时与重试 | 无隐式应用重试，提交重发可能产生新线程。人工审核通过同一线程恢复；完成后拒绝再次审核。 |
| 审批与备份恢复 | 只审核报告。内存态不做备份，持久化后需恢复演练。 |

## 不足与官方资料

资源容量及准备条件缺乏可信现场采集，贡献评分未校准。线性用量未含换型/批量折扣/良率/工序先后/真实时间日历，容量可行不等于实际排程可行。两SKU、各≤20为固定MVP；不声称多产品最优、生产成果或真实利润。共享密钥、自报审核者和单进程内存需生产身份、持久化与恢复演练另行迭代。

核查2026-12-12：[Google线性规划](https://developers.google.com/optimization/lp/lp_example)与[整数规划](https://developers.google.com/optimization/mip/mip_example)核对变量/约束/目标及整数限制，不复制其求解器示例，不安装OR-Tools；使用原创有限枚举。[Python product](https://docs.python.org/3.11/library/itertools.html#itertools.product)核对有限笛卡尔积与池缓存。

接口：[Ollama工具](https://docs.ollama.com/capabilities/tool-calling)、[LangGraph中断恢复](https://docs.langchain.com/oss/python/langgraph/interrupts)、[FastAPI请求体](https://fastapi.tiangolo.com/tutorial/body/)、[n8n响应](https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.httprequest/)、[Dify职责](https://docs.dify.ai/en/home)。使用仍受支持的n8n HTTP4.2导出结构，无导入/实机验证；Dify、额外LangChain Agent和RAG暂不需要。原创MIT，第三方许可保留。

实际元数据核对：Git凭据当前账号ZHF33，GitHub Actions enabled=false；四项PyPI固定版本均有未撤回分发且兼容Python3.11，不安装。七Python（含两课堂脚本）3.11 AST、三JSON、六节点禁用工作流连接与HTTP状态转发、五Markdown围栏/链接/Python和JSON片段静态检查完成。36/11及30点为人工推演，未运行测试。
