# Agent 基建知识库

持续拆解工业 Agent 底层基建，以讲师式课程解释场景、原理、代码、故障与工程取舍。

[学习与实战框架](YEAR-PLAN.md)：十二个模块，按前置知识和实际项目需要递进，不绑定具体日期或完成期限。

## 已发布内容

| 主题 | 验证范围 |
| --- | --- |
| [01：幂等、事务与重试](01-idempotency.md) | 零基础讲义与进阶机制；本地合成实验通过，11 项审核测试通过 |
| [02：数据契约与输入校验](02-input-contract.md) | 零基础讲义；四组本地合成实验检查通过 |
| [03：状态、检查点与人工审批](03-state-and-human-review.md) | 零基础讲义、状态概念示例、LangGraph 与 n8n 流程拆解 |
| [04：报价、金额与计算工具](04-money-and-tool-calculation.md) | Decimal、费用口径、缺失数据与人工复核；附标准库示例 |
| [05：时间、时区与观测快照](05-time-snapshots.md) | 时间口径、带时区计算、事件证据与固定快照；附标准库示例 |
| [06：哈希与制品完整性](06-hashes-and-artifact-integrity.md) | 零基础讲义、配套标准库示例与工程取舍 |
| [07：工具权限与对象范围](07-tool-permissions.md) | 零基础讲义、配套标准库示例与工程取舍 |
| [08：数据新鲜度与质量](08-data-freshness.md) | 零基础讲义、配套标准库示例与工程取舍 |
| [09：关联键与数据连接](09-record-identity-and-joins.md) | 零基础讲义、配套标准库示例与工程取舍 |
| [10：网络地址、端口与访问边界](10-network-addresses-and-ports.md) | IP网段、端口、容器网络与策略检查；附标准库示例 |
| [11：HTTP错误与未知结果](11-http-errors-and-uncertain-outcomes.md) | 响应状态、超时、写操作核对与重试边界；附标准库示例 |
| [12：事件身份与告警分组](12-event-identity-and-grouping.md) | 重复投递、冲突事件与Counter计数；附标准库示例 |
| [13：TLS信任与续期证据](13-tls-trust-and-renewal-evidence.md) | 身份、信任链、握手、部署与观测区别；附离线示例 |
| [14：备份与恢复目标](14-backup-and-recovery-objectives.md) | RPO/RTO、恢复点、演练与业务验收；附离线元数据示例 |
| [15：消息队列与确认](15-queues-and-acknowledgements.md) | ready/unacked、两类确认、重投与速率假设；附离线例子 |
| [16：缓存与TTL及失效](16-cache-ttl-and-invalidation.md) | TTL、来源版本、失效与回填竞态；附离线比较示例 |
| [17：对象版本与保留](17-object-versions-and-retention.md) | 桶、键、版本身份、删除标记与保留证据；附离线选择实验 |
| [18：全文检索与倒排索引](18-fulltext-and-inverted-index.md) | 词项、倒排表、范围过滤、排序与证据支持；附离线检索示例 |
| [19：限流与令牌桶](19-rate-limits-and-token-buckets.md) | 速率、突发容量、理想等待与共享状态；附离线预算实验 |
| [20：乐观并发与修订版本](20-optimistic-concurrency-and-revisions.md) | 丢失更新、CAS、原子版本条件与审批边界；附顺序内存示例 |
| [21：审批有效期与单次消费](21-approval-lifetime-and-consumption.md) | 批准绑定、到期边界、撤销、重放与原子消费；附离线判定示例 |
| [22：单位与测量契约](22-units-and-measurement-contracts.md) | 温标、温差与单位校验。附离线示例 |
| [23：路径与附件边界](23-paths-and-upload-boundaries.md) | 路径规范化与上传边界。附离线示例 |
| [24：有向追溯与有限遍历](24-directed-lineage-and-bounded-traversal.md) | 证据路径与搜索截断。附离线示例 |
| [25：半开区间与覆盖](25-half-open-intervals-and-coverage.md) | 时间对齐、并集与缺口。附离线示例 |
| [26：分页与终止证据](26-pagination-and-termination-evidence.md) | 游标链、去重、快照与完整性。附离线示例 |
| [27：前置依赖与拓扑排序](27-prerequisites-and-topological-order.md) | 任务顺序、循环与当前阻塞。附离线示例 |
| [28：对账与反连接](28-reconciliation-and-anti-joins.md) | 组合键、缺项、计划外记录和冲突证据。附离线示例 |
| [29：进出数量与守恒核算](29-quantity-balances-and-conservation.md) | 逐备件核算净领用和差异。附离线示例 |
| [30：到货时点与剩余效期](30-arrival-deadlines-and-remaining-life.md) | 时间偏移与剩余秒数阈值。附离线示例 |
| [31：校验位与标签身份](31-check-digits-and-identity.md) | 加权余数与工单身份核对。附离线示例 |
| [32：多字段排序与并列处理](32-deterministic-priority-and-tie-breaks.md) | 严重度、承诺时间、并列规则与缺证处理。附离线示例 |
| [33：测量区间与判定规则](33-measurement-intervals-and-decision-rules.md) | 测量误差区间、容差边界与缺测点。附离线示例 |
| [34：最新事件与等时冲突](34-latest-events-and-equal-time-conflicts.md) | 迟到事件、同一时刻的冲突与人工复核。附离线示例 |
| [35：累计计数器与重置证据](35-cumulative-counters-and-resets.md) | 计数连续性、复位证据与寿命上限。附离线示例 |
| [36：汇总比率与分母覆盖](36-pooled-ratios-and-denominator-coverage.md) | 加权汇总、缺报与零分母。附离线示例 |
| [37：整数容量与分组取整](37-integer-capacity-and-grouping.md) | 整托、尾箱与分组约束。附离线示例 |
| [38：事件扫描与并发容量](38-event-sweep-and-capacity.md) | 事件端点、占用峰值与容量缺口。附离线示例 |
| [39：JSON 重名键与证据保全](39-duplicate-json-keys.md) | 重名解析、证据丢失与入口校验。附离线示例 |
| [40：齐套约束与限制物料](40-bottlenecks-and-complete-kits.md) | 完整件数、限制物料与未知库存。附离线示例 |
| [41：已知失败与缺证状态](41-failed-and-missing-evidence.md) | 失败、缺证与必需项聚合。附离线示例 |
| [42：有序分配与数量守恒](42-ordered-allocation-and-conservation.md) | 按既定顺序分配、循环不变量及数量守恒。附离线示例 |
| [43：序号边界与缺号区间](43-sequence-bounds-and-gap-ranges.md) | 声明窗口、不同序号与压缩缺号区间。附离线示例 |
| [44：可复现选样与冻结总体](44-reproducible-sampling-and-frozen-populations.md) | 冻结总体、确定编码与可复查抽样。附离线示例 |
| [45：滞回阈值、状态记忆与采样中断](45-hysteresis-state-and-sampling-gaps.md) | 双阈值状态记忆、缺测重置与时效。附离线示例 |
| [46：一对一匹配与增广路径](46-one-to-one-matching-and-augmenting-paths.md) | 一人一岗最大数量匹配与重新配对。附离线示例 |
| [47：搜索空间与计算预算](47-search-space-and-computation-budgets.md) | 组合数量、固定目标与计算上限。附离线示例 |
| [48：优先队列、最短路径与不可达](48-priority-queues-and-shortest-paths.md) | 有向地图、优先队列与不可达。附离线示例 |
| [49：业务日历与覆盖边界](49-business-calendars-and-coverage-boundaries.md) | 工作日计数、覆盖例外与未知日期。附离线示例 |
| [50：等待图、死锁环与一致快照](50-wait-for-graphs-and-consistent-snapshots.md) | 等待者到持有者的图、逐边环证据与一致采集。附离线示例 |
| [51：分段插值、误差映射与覆盖边界](51-piecewise-interpolation-and-coverage.md) | 原理、手算与[课堂示例](examples/tank_interpolation_lab.py) |
| [52：梯形累计、不等间隔与采样覆盖](52-trapezoidal-integration-and-sampling-coverage.md) | 原理、手算与[课堂示例](examples/flow_trapezoid_lab.py) |
| [53：加权质量守恒与混配可行条件](53-weighted-mass-balance-and-feasibility.md) | 原理、手算与[课堂示例](examples/two_lot_balance_lab.py) |
| [54：中位数、MAD与相对筛查边界](54-median-mad-and-relative-screening.md) | 原理、手算与[课堂示例](examples/cycle_mad_lab.py) |
| [55：最小最大目标、双机负载与最优性范围](55-minimax-loads-and-scheduling-bounds.md) | 原理、手算与[课堂示例](examples/two_machine_balance_lab.py) |
| [56：区间传播、最坏组合与变量相关性](56-interval-propagation-and-dependency.md) | 原理、手算与[课堂示例](examples/fit_interval_lab.py) |
| [57：复合比率、同口径抵消与损失时间分解](57-compound-ratios-and-loss-decomposition.md) | 原理、手算与[课堂示例](examples/oee_decomposition_lab.py) |
| [58：Pareto累计覆盖、分母口径与并列边界](58-pareto-cumulative-coverage-and-ties.md) | 原理、手算与[课堂示例](examples/pareto_coverage_lab.py) |
| [59：量纲分析、压力功率与测量边界](59-dimensional-analysis-and-power-boundaries.md) | 原理、手算与[课堂示例](examples/pump_power_lab.py) |
| [60：两工序递推、机器互斥与流水排程](60-flowshop-recurrence-and-resource-constraints.md) | 原理、手算与[课堂示例](examples/flowshop_recurrence_lab.py) |
| [61：样本方差、自由度与重复测量的边界](61-sample-variance-and-repeatability.md) | 原理、手算与[课堂示例](examples/repeatability_variance_lab.py) |
| [62：期望值、场景权重与决策口径](62-expectation-and-scenario-weights.md) | 原理、手算与[课堂示例](examples/scenario_expectation_lab.py) |
| [63：整数可行性、共享资源与生产组合](63-integer-feasibility-and-resource-constraints.md) | 原理、手算与[课堂示例](examples/integer_mix_lab.py) |
| [64：均方根、直流分量与有限采样窗口](64-rms-dc-and-finite-windows.md) | 原理、手算与[课堂示例](examples/velocity_rms_lab.py) |
| [65：绝压、温度与参考气量](65-absolute-pressure-and-reference-volume.md) | 原理、手算与[课堂示例](examples/receiver_decay_lab.py) |
| [66：最小二乘、拟合方向与残差](66-least-squares-and-residuals.md) | 原理、手算与[课堂示例](examples/linear_fit_lab.py) |
| [67：杆件热伸长、间隙和单位缩放](67-linear-expansion-and-scaled-units.md) | 原理、手算与[课堂示例](examples/thermal_growth_lab.py) |
| [68：时间区间的并集——重叠停机不能重复累计](68-interval-union-and-time-measure.md) | 原理、手算与[课堂示例](examples/interval_union_lab.py) |
| [69：直流馈线的回路电阻、压降与单位链](69-dc-loop-resistance-and-voltage-drop.md) | 原理、手算与[课堂示例](examples/dc_feeder_lab.py) |
| [70：累积表回卷、采样间隔与增量可辨识性](70-totalizer-rollover-and-identifiability.md) | 原理、手算与[课堂示例](examples/totalizer_lab.py) |
| [71：称重件数、质量区间与整数可行集合](71-weight-intervals-and-integer-counts.md) | 原理、手算与[课堂示例](examples/weight_count_lab.py) |
| [72：最早交期排序、最大延迟与相邻交换](72-edd-and-maximum-lateness.md) | 原理、手算与[课堂示例](examples/edd_sequence_lab.py) |
| [73：同步转速、转差与有符号比率的端点包络](73-induction-slip-and-signed-intervals.md) | 原理、手算与[课堂示例](examples/induction_slip_lab.py) |
| [74：滑动窗口平均功率、重叠积分与候选边界](74-rolling-windows-and-peak-boundaries.md) | 原理、手算与[课堂示例](examples/load_window_lab.py) |
| [75：双信号滞后搜索、共同窗口与相关性的边界](75-common-window-lag-and-correlation.md) | 原理、手算与[课堂示例](examples/sensor_lag_lab.py) |
| [76：复合齿轮传动、有符号比率与逐级证据](76-compound-gears-and-signed-speed.md) | 同轴共速、逐级负齿数比、精确分数与方向。附离线示例 |
| [79：湿基、干基与脱水中的干物质守恒](79-moisture-bases-and-dry-solids.md) | 含水率分母、干物质守恒、脱水区间及[课堂示例](examples/moisture_basis_lab.py) |

## 学习方向

服务与契约 → 数据与状态 → 模型服务 → 工具连接 → 文档与知识 → RAG → Agent 编排 → 业务工作流 → 异步与可靠性 → 运行部署 → 观测安全 → 综合工程。

每天推进一个有独立学习目标的课程内容；主题可继续深入，不按篇数凑内容。代码与 Agent/Skill 实战共用，平台、模型、离线和生产验证分别标记。

## 每篇课程

业务问题与反例 → 核心机制 → 代码逐步解释 → 可复现实验 → 故障排查 → 方案取舍 → 课堂练习与参考答案 → 官方资料。

准备条件、命令、预期和实际结果、验证限制必须明确。草稿供审阅后再发布；示例仅使用合成数据，不自动调用付费服务。原创课程及代码遵循 MIT，第三方软件和材料保留各自许可。

