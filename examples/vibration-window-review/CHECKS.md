# 工程记录

2026-12-13。独立场景：固定单轴速度采样窗口的RMS与直流分量复核，与sensor-data-quality的通用质量检查、gauge-repeatability的重复测量样本方差不同。本例关心有符号信号有限记录的总/去均值RMS，采样顺序、节拍、观测时效和削顶是计算前提。复用受控工具循环、LangGraph报告人审、FastAPI、n8n转发。

## 合同、计算及范围

固定MC-01/VEL-01/X/WIN-01与um/s，4..64点。序号必须严格整数、唯一且覆盖0..n−1，先按序号复原；每条精确字段sequence/observed_at/velocity_um_s。signed velocity严格整数且−20000<x<20000，允许负数/零，触轨或超轨拒绝；clipping_detected必须严格False，完整必须严格True。声明未削顶不能证明真实传感器质量，但触轨拒绝可阻止已知明显风险。

时间文本限定带偏移的T分隔ISO格式，秒的小数最多6位，避免纳秒时间被datetime静默截断。节拍10000微秒，使用datetime+timedelta逐点按微秒精确比较；窗口结束必须等于最后采样时点，不晚于快照发布时间。发布时效及观测结束时效各≤60秒含边界，同review且证据不晚于复核；新发布旧记录不能绕过观测时效。JSON重名键拒绝。精确节拍合同不容忍时间戳抖动，也不证明采样钟准确、抗混叠或频带覆盖。

有限值x_i以整数微米/秒保存。均值m=Σx/n，总均方T=Σx²/n，去均值均方A=T−m²。Fraction保留精确有理数；身份T=A+m²成立，A非负。分母是n，不是无偏总体方差估计的n−1；不自动认为序列独立同分布。显示时局部Decimal精度40开平方、再除1000转mm/s，三位ROUND_HALF_UP；均值直接除1000。阈值A≤2000²用精确分数，含等号，不比较舍入后的RMS。总峰值max|x_i|是观测峰值，不是连续真实波形峰值。

样例8点[3000,−1000]重复4次，m=1000，T=5000000，A=4000000。DC1.000、总RMS√5≈2.236、去均值RMS2.000、原始绝对峰值3.000mm/s。加1000偏置后m=2000，总RMS√8≈2.828，AC仍2.000。全为1000时总1.000、AC0.000，zero_ac_observed=True，不代表无故障。改[4000,−2000]重复时AC3.000，超过演示2.000阈值。

O(n)时间/额外空间，保存按序号映射和数值。仅分析这份有限等间隔记录，不积分加速度、不FFT、不作ISO判级或频带/故障结论。短记录减均值不是物理高通滤波，也不等价于NI有历史状态的running RMS算法。

## 流程、预期测试与实际范围

模型自主选择lookup_policy/lookup_window/compute_window_rms，读role=tool反馈，最多四轮、每轮三调用，三工具成功且至少一个来源引用后形成advice_untrusted及vibration_report。引用不验证解释真实性。未知工具/错参数可纠正，模型或轮限失败502回已保存轨迹，忙时429；人审同thread恢复，完成后409拒绝重复审核。无传感器调整、控制设备或维修消息工具。

测试源码预期覆盖均方恒等式/8点/精确均方/显示值/阈值含等号；反序复原、偏置平移、常量/全零、显示篡改不影响筛查；值类型/触轨/数量/重复序号/节拍/窗口终点/旧观测重发布、范围/单位/声明/时效及JSON重名；脚本模型反馈、人审、纠错与轮限。手动命令见README。

本次仅静态Python3.11 AST、JSON/工作流结构、Markdown链接/片段/围栏、Git差异及人工公式推演；测试、课堂、模型和平台不执行，不安装软件或启动服务。四直接依赖精确固定，传递依赖未完整锁定。

## 完整基建评估

| 基建 | 使用及范围 |
| --- | --- |
| 模型接入与推理 | 回环 Ollama Chat 工具调用，每请求网络超时参数为 120 秒。实机未验证。 |
| API 契约 | FastAPI/Pydantic 输入限长、拒绝额外字段及不支持的复核或晚于复核时点的证据。 |
| 数据库与状态 | 单进程内存检查点，重启需重交。上线前需租户隔离和持久状态。 |
| Redis、缓存与限流 | 合成数据直接读，缓存暂不需要。使用单进程忙时拒绝。 |
| 对象存储 | 无附件，暂不需要。 |
| 向量、全文检索与 RAG | 固定范围的固定速度窗口按键读取，暂不需要。 |
| 异步队列 | 本地同步演示。生产长推理可改异步并配合有界队列。 |
| MCP 与业务适配器 | 使用本地白名单工具，暂无跨客户端协议需求。生产需受限传感器窗口证据适配。 |
| 编排 | LangGraph 管理轮次和待审核状态，n8n 转发 HTTP。Dify 与额外 LangChain Agent 层会重复职责。平台未实机验证。 |
| 容器与代理 | 仅回环单进程，本例直接启动。部署时评估代理超时、TLS 与健康检查。 |
| 观测与评估 | 记录工具名称、参数、结果和轮次。失败回传已保存的工具轨迹。生产需持久指标及独立评估样本。 |
| 认证、密钥与审计 | 本地共享密钥读环境变量，生产需审核者身份绑定、密钥轮换和访问审计。 |
| 幂等、超时与重试 | 无隐式应用重试，提交重发可能产生新线程。人工审核通过同一线程恢复；完成后拒绝再次审核。 |
| 审批与备份恢复 | 只审核报告。内存态不做备份，持久化后需恢复演练。 |

## 不足与官方资料

无真实传感器采集/标定、工况/转速、频带、滤波、抗混叠和长时统计。阈值只是合成演示；均值和RMS不能单独判断轴承/不平衡等故障，短窗口也不能证明长期设备状态。共享密钥、自报审核者、内存检查点仍属本地单进程MVP；生产需可信采集/身份、持久审计和恢复演练。

核查2026-12-13：[Microchip RMS](https://onlinedocs.microchip.com/oxy/GUID-950AEED1-ED46-4F98-8D41-4E10ADCC1E86-en-US-2/GUID-2E1E8FF8-6AC5-4CEB-905D-29F6B354F93A.html)核对均方根定义，不采用其电压ADC比例；[ADI均值与RMS](https://www.analog.com/en/resources/analog-dialogue/raqs/raq-issue-54.html)核对均值不能代替RMS；[NI Running RMS](https://www.ni.com/docs/en-US/bundle/labview-sound-and-vibration-toolkit-api-ref/page/svl-running-rms-level-vi.html)的去DC前提/历史状态用于界定区别，不调用NI软件、不宣称等价实现。微米速度样例、公式变换与校验原创。

接口：[Ollama](https://docs.ollama.com/capabilities/tool-calling)、[LangGraph](https://docs.langchain.com/oss/python/langgraph/interrupts)、[FastAPI](https://fastapi.tiangolo.com/tutorial/body/)、[n8n](https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.httprequest/)、[Dify](https://docs.dify.ai/en/home)。n8n仍受支持的HTTP4.2导出结构只作转发，平台未实机验证；Dify/额外LangChain Agent/RAG暂不需要。原创MIT，第三方许可保留。

实际元数据核对：Git凭据账号ZHF33、Actions enabled=false；四PyPI固定版本均有未撤回分发且兼容Python3.11，不安装。八Python3.11 AST（七份新增关联源码，另复核Day052导入依赖）、三JSON、六节点禁用工作流连接/HTTP状态转发、五Markdown链接/围栏/Python与JSON片段及Day053相邻模块依赖检查完成。均方恒等式、阈值及时间跨度为人工推演，未执行测试、课堂或导入项目模块。
