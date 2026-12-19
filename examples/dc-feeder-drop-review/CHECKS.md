# 工程记录

2026-12-19。新场景是双线直流回路R=2ρL/A、IR压降和I²R线损，区别于泵液压功率与热伸长。单馈线/材料、固定参考温度、严格True的等双线/恒温/完整声明、精确单位、dc_constant_current模式。长度1..100000mm、截面100000..100000000um2、电流0..200000mA、电源1..60000mV严格整数拒绝布尔；同review、证据不晚于复核、快照年龄≤60秒。JSON重名拒绝。电阻率与最低负载电压为合成规则。

微欧R=2×rho_pohm_m×L_mm×1000/A_um2；mV压降=I_ma×R_uohm/10^6；mW线损=I_ma²×R_uohm/10^9。Fraction精确，时间/空间O(1)。样例R140000uohm、压降1400mV、负载22600mV、线损14000mW。200A假定电流得到负载−4000mV，仅标infeasible_assumed_current，不能当真实负载或有效供电解。零电流零压降/线损，截面倍增电阻/压降减半。阈值含等号。

九域测试预期覆盖样例/零流/截面缩放/分数/不可行电流/阈值等号/错误类型模型单位范围/时效/JSON重名；三脚本控制测试覆盖工具回读后人审、失败参数脱敏纠正、轮限。仅静态AST/JSON/链接/片段/工作流/Git差异和人工推演，未执行测试、课堂、项目模块导入、模型或平台。

## 完整基建评估

| 基建 | 使用及范围 |
| --- | --- |
| 模型接入与推理 | 回环 Ollama Chat 工具调用，每请求网络超时参数为 120 秒。实机未验证。 |
| API 契约 | FastAPI/Pydantic 输入限长、拒绝额外字段及不支持的复核或晚于复核时点的证据。 |
| 数据库与状态 | 单进程内存检查点，重启需重交。上线前需租户隔离和持久状态。 |
| Redis、缓存与限流 | 合成数据直接读，缓存暂不需要。使用单进程忙时拒绝。 |
| 对象存储 | 无附件，暂不需要。 |
| 向量、全文检索与 RAG | 固定范围的馈线参数快照按键读取，暂不需要。 |
| 异步队列 | 本地同步演示。生产长推理可改异步并配合有界队列。 |
| MCP 与业务适配器 | 使用本地白名单工具，暂无跨客户端协议需求。生产需受限材料电阻率、导体尺寸、电流与模型声明适配。 |
| 编排 | LangGraph 管理轮次和待审核状态，n8n 转发 HTTP。Dify 与额外 LangChain Agent 层会重复职责。平台未实机验证。 |
| 容器与代理 | 仅回环单进程，本例直接启动。部署时评估代理超时、TLS 与健康检查。 |
| 观测与评估 | 记录工具名称、参数、结果和轮次。失败回传已保存的工具轨迹。生产需持久指标及独立评估样本。 |
| 认证、密钥与审计 | 本地共享密钥读环境变量，生产需审核者身份绑定、密钥轮换和访问审计。 |
| 幂等、超时与重试 | 无隐式应用重试，提交重发可能产生新线程。人工审核通过同一线程恢复；完成后拒绝再次审核。 |
| 审批与备份恢复 | 只审核报告。内存态不做备份，持久化后需恢复演练。 |


## 来源与限制

2026-12-19核查：[OpenStax电阻率与电阻](https://openstax.org/books/university-physics-volume-2/pages/9-3-resistivity-and-resistance)、[电能与功率](https://openstax.org/books/university-physics-volume-2/pages/9-5-electrical-energy-and-power)，用于R=ρL/A、IR、I²R及温度依赖边界；合成系数不是材料表或安装设计依据。未计算温升、接触电阻、源内阻、恒功率负载、交流阻抗、保护器件和载流量。

接口核查：[Ollama Chat](https://docs.ollama.com/api/chat)、[LangGraph interrupts](https://docs.langchain.com/oss/python/langgraph/interrupts)、[n8n HTTP Request](https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.httprequest/)。三工具自主选择/反馈，四轮/每轮三调用，至少一来源引用；不保证模型每个数值正确，审核以feeder_report为准。失败参数公开轨迹已替换redacted，合成工具结果仍完整保留；内存轨迹不是耐久审计。共享密钥/reviewer文本不能证明审核者身份。四直接依赖固定，传递未完整锁定。MIT和第三方许可保留，无真实业务数据/控制/消息。

只读发布核查：实际Git凭证对应GitHub /user=ZHF33，origin与credential.username一致，Actions enabled=false；当前CLI gh缺失，使用已确认的Git凭证发布。四固定直接版本PyPI元数据存在非yanked发行且兼容3.11，未安装；凭证未输出。
