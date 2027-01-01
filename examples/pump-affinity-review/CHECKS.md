# 交付检查与限制

核查日期2027-01-01。读取版本为publish-20261014/examples/sampling-alias-review当前源码；复用其LangGraph四轮自主工具选择、执行反馈、精确来源、人审中断、FastAPI单进程锁及六节点n8n结构。适用交付等级：engineering preview。Codex Team 2.7.1 runtime的software验收要求真实unittest日志，与本次用户明确禁止运行测试、课堂、导入项目、模型、服务、平台及安装冲突；执行验收未满足，不改成audit、不伪造日志、不启动账本。交由原生独立审核后主控统一发布。

## 可观察验收与手推预期

三个工具白名单lookup_policy/lookup_pump/project_affinity，所有execute成功返回list；最终result.affinity_report是最新成功project_affinity的[0]，为dict。精确有理数统一str(Fraction)，整数为"50"，其余如"81/10"，课堂可用Fraction(value)读取。raw_inputs保留泵快照、policy及as_of；warnings保留理想假设限制。人审不触发动作，actions_executed/pump_controlled/speed_updated恒false。

|领域测试组|手推预期（不是测试执行日志）|
|---|---|
|精确样例|ratio9/20..11/20；Q45..55；H81/10..121/10；P3645/4..6655/4，名义1/2、50、10、1250；crosses_budget|
|单点恒等|目标2000±0时ratio1，Q100，H40，P10000，三端相等|
|一次/平方/立方|目标4000±0时ratio2，Q200，H160，P80000|
|预算边界|upper=1500仍within；lower=1500且upper>1500为crosses；lower>1500为exceeds|
|严格整数及速度区间|bool/float/str/None和上下越界拒绝；区间下端0或上端100001拒绝；合法两端保留|
|声明与单位|五项声明和reference_values_exact必须真正True；完整speed:rpm,flow:L/min,head:m,shaft_power:W|
|身份|review、pump在snapshot与policy不符均拒绝；工单case固定|
|微秒时效|0..60000000µs含端点；超1µs及未来1µs拒绝；等价时区接受；无时区及超过6位小数拒绝|
|JSON与工具scope|嵌套重键拒绝；未知工具、少参、多参、错review拒绝；无控制工具|

三控制测试源码：正常工具反馈→引用→人审暂停/恢复；错误工具脱敏反馈→纠正；持续调用达到四轮上限后拒绝。脚本模型替身只描述控制行为，不证明真实模型表现。测试仅写入，未执行。

## 基建各层取舍

|层|实现及边界|
|---|---|
|领域计算|标准库Fraction精确正数单调区间；同泵、同叶轮直径、同流体、同源相似点、恒效率理想模型。非真实系统曲线交点、非电功率、非选型安全保证。1500 W仅合成筛查|
|模型接入|Ollama本地HTTP/messages/tools，自主工具选择，不硬编码工具执行顺序；最多四轮，单次120秒超时；模型文本不可信|
|编排|LangGraph StateGraph、InMemorySaver、interrupt/Command与thread_id；无需额外LangChain编排层。Dify本例不需要，避免重复状态和审批机制|
|输入/API|FastAPI/Pydantic严格schema、extra forbid；JSON重键钩子；环境PUMP_AFFINITY_API_KEY、常量时间比较；单进程锁，禁止多workers；401/503/429/422/502；异常正文不外泄|
|反馈与来源|白名单参数，错误参数脱敏，成功轨迹与精确source ID；最终报告从成功计算取值，不用模型文字覆盖确定性结果|
|人审/权限|具名approve/reject只认可报告；共享密钥不等于人员身份认证，未提供租户隔离/细粒度授权；无设备/阀/VFD/消息动作|
|状态/数据库|仅内存，重启丢失；低并发合成示例不引数据库；持久审批需状态存储与恢复验证|
|Redis/缓存/限流|无共享缓存；忙拒绝不排队。多实例和公网限流需另行设计|
|队列/调度|同步有界流程，不引异步队列；取消、长任务和可靠重试需后续设计|
|对象存储/搜索/RAG|固定小JSON，无大文件、文档检索或知识库，不需对象存储、全文/向量库与RAG|
|MCP/业务适配|三个本地只读工具足够；真实现场接入需独立授权及只读接口契约|
|平台/n8n|6节点inactive、两分支、无credentials键或凭据值，HTTP fullResponse/neverError，转发statusCode；Webhook与API各自需部署方配置头鉴权|
|部署|仅127.0.0.1:8171单进程说明；容器、反向代理、TLS、公网暴露未验证；跨容器回环地址需调整|
|观测/恢复|轨迹与来源可供审阅，失败不执行动作；无持久审计、备份或恢复承诺。后续真实会话需另定保留与恢复策略|
|依赖/供应链|四直接依赖精确版本；未安装、未锁传递依赖/哈希、未作兼容或供应链验证|
|许可|示例沿项目MIT；第三方许可见下表。无复制厂商图文；模型权重需部署方单独核对|

## 官方资料与版本

以下链接于2027-01-01只读核对。它们是接口与领域来源，不是运行证据。

- [KSB Pump affinity laws](https://www.ksb.com/en-global/centrifugal-pump-lexicon/article/pump-affinity-laws-1117584)：速度变化的流量/扬程曲线关系，功率关系依赖流体密度及泵效率恒定；理想适用条件和实际工作点迁移限制。实现使用同叶轮直径的速度变换，未采用叶轮切削近似。
- [LangGraph interrupts](https://docs.langchain.com/oss/python/langgraph/interrupts)：检查点、thread_id、interrupt及Command(resume=...)，恢复会重新进入节点，故审阅节点无业务副作用。
- [Ollama Chat](https://docs.ollama.com/api/chat)：messages、tools、stream=false及本地HTTP契约。
- [n8n HTTP Request](https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.httprequest/)：完整响应状态及Never Error设置；模板转发原HTTP状态。
- [langgraph 1.2.14](https://pypi.org/project/langgraph/1.2.14/)：MIT。
- [fastapi 0.142.2](https://pypi.org/project/fastapi/0.142.2/)：MIT。
- [pydantic 2.13.5](https://pypi.org/project/pydantic/2.13.5/)：MIT。
- [uvicorn 0.54.0](https://pypi.org/project/uvicorn/0.54.0/)：BSD-3-Clause。

LangGraph/FastAPI/Pydantic采用MIT，uvicorn采用BSD-3-Clause，不笼统将第三方全部称MIT。文档为滚动接口页，依赖按上述精确版本锁定；仅核实公开接口存在，不声称已验证这些版本的运行兼容性。

## 实际检查

本轮只允许静态文本解析及结构核查。未运行unittest/课堂，未导入项目，未调用模型、启动服务、导入n8n、安装依赖或写Git/账本。静态检查结果待本文件末尾记录。

静态检查实际结果：退出码0。12文件清单一致；5个Python文本ast.parse成功；3个JSON文本通过独立重复键检测解析；9个领域与3个控制测试定义存在；四项依赖锁定一致；n8n六节点、inactive、无credentials键，两分支均转发statusCode；未见旧场景标识。只解析文本，未导入任何项目模块。这不能替代unittest、真实模型或端到端验证。

主控提供的独立网络证据为runtime/network-check-20270101.json：四个指定PyPI版本存在、未yanked，声明的Python要求兼容3.11；只读核对，不是安装或兼容性测试。我未操作Git、Actions或发布，统一交由主控处理。
