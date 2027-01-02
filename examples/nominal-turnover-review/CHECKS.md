# 交付检查与限制

核查日期2027-01-02。读取publish-20261014/examples/pump-affinity-review当前12文件源码，复用四轮LangGraph模型自主工具选择→执行→反馈→source→人工中断、API锁/密钥/失败以及六节点inactive n8n转发statusCode结构。只在examples/nominal-turnover-review写入12文件，不操作装修分支、Git或账本。

交付等级engineering preview。Codex Team稳定2.7.3 software要求真实unittest日志，与本次用户禁止测试、课堂、项目导入、模型、服务、平台、安装下载冲突；执行验收未满足，不改audit、不伪造gate通过、不启动账本。由原生独验后交主控统一交付。

## 可观察结果和手推

compute_turnover(snapshot, policy, as_of)返回dict；execute(name, arguments, review_id, as_of, snapshot)成功返回一元素list。result.turnover_report取最新成功compute_turnover的result[0]。各区间minimum/nominal/maximum是str(Fraction)，整数也为字符串。动作标记恒false。

|九组领域测试源码|手推预期，非执行日志|
|---|---|
|精确样例|V900/1000/1100；Q90/100/110；t90/11、10、110/9 min；crosses_budget|
|零误差|V1000、Q100，时间三端10；within_budget|
|流量反向性|V精确1000，Q100±10→100/11..100/9；Q200±20→50/11..50/9；Q误差0且V±100→9..11|
|预算等边界|upper=12为within；lower=12且upper>12为crosses；lower>12为exceeds|
|严格字段及正区间/上界|bool/float/str/None及越界拒绝；下端0、V上端1000001、Q上端100001拒绝；上限测试搭配合法中心/误差|
|声明单位|五声明须真正True，完整单位字典严格相等|
|身份|snapshot/policy source、review、vessel均固定；case固定；预算12和max_age60严格固定|
|时效微秒|0..60000000µs含端点；未来1µs及过期1µs拒绝；等价时区接受；无时区/超过6位小数拒绝|
|JSON和toolscope|嵌套重复键拒绝；未知工具、缺参、多参、错review拒绝；全部成功工具返回list|

三组控制测试源码：工具反馈→来源引用→人审暂停/恢复；工具错误脱敏→纠正；持续调用达到四轮上限拒绝。脚本模型替身不证明真实模型效果。测试仅写入，未执行。

## 全基建取舍

|层|实现和限制|
|---|---|
|领域|Fraction精确V/Q正区间单调包络；合成误差界不假设统计独立性。无实际停留时间/消毒/反应/安全保证|
|模型|本地Ollama HTTP messages/tools；模型自主选择三工具，四轮，每次120秒；模型文本不可信|
|编排|LangGraph StateGraph/InMemorySaver/interrupt/Command/thread_id；审阅节点无业务副作用；不加重复LangChain/Dify层|
|API|FastAPI/Pydantic strict与extra forbid，JSON重键检查；环境密钥及compare_digest；单进程非阻塞锁；401/503/429/422/502；不外泄异常正文|
|来源/反馈|固定source/review/vessel与微秒时效，白名单参数；错误脱敏；确定性最新报告直接保留|
|人审/权限|具名approve/reject仅报告认可；共享密钥非人员认证，无租户隔离/细粒度授权；无设备和消息动作|
|数据库/状态|内存检查点重启丢失；合成低并发例不需数据库，真实持久审批需另验恢复|
|Redis/缓存/限流|无共享缓存；忙拒绝不排队，多实例/公网限流另设计|
|队列/调度|同步有界流程，不引队列；取消和可靠重试未实现|
|存储/搜索/RAG|小固定JSON，不需对象存储、全文/向量库或RAG|
|MCP/适配|三本地只读工具足够；真实现场另需授权与只读契约|
|n8n|六节点两分支inactive，无credentials键/凭据值；HTTP fullResponse/neverError，转发statusCode；鉴权需部署方配置|
|部署|127.0.0.1:8172单worker；容器回环地址、TLS、代理和公网未验证|
|观测/恢复|保留工具轨迹/原始输入/来源；无持久审计备份恢复承诺|
|依赖/供应链|精确固定四直接版本，未安装/锁传递依赖及哈希/兼容性或供应链测试|
|许可|项目示例沿MIT；LangGraph/FastAPI/Pydantic为MIT，uvicorn为BSD-3-Clause；模型权重另核许可|

## 官方资料与版本

本轮只读核对，下列资料不构成运行或消毒建议：

- [EPA 815-R-20-003，June 2020，4.4.2](https://nepis.epa.gov/Exe/ZyPURL.cgi?Dockey=P100ZLU4.TXT)：理论时间采用体积/流量；短路流等使实际停留行为不同。本例仅借此限制V/Q解释，不计算消毒接触时间。
- [USGS WRI 96-4150，Terrace Reservoir](https://pubs.usgs.gov/wri/1996/4150/report.pdf)：主控与独验本轮无法打开原件，仅保留补充入口，不作为本次已核正文依据；V/Q与实际停留的区别以已读EPA原件为准。
- [LangGraph interrupts](https://docs.langchain.com/oss/python/langgraph/interrupts)：检查点、thread_id、interrupt及Command(resume=...)；恢复会重新进入节点。
- [Ollama Chat](https://docs.ollama.com/api/chat)：messages、tools、stream=false的本地HTTP接口。
- [n8n HTTP Request](https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.httprequest/)：完整响应与Never Error设置。滚动文档现介绍4.5节点，模板沿原例4.2；未验证导入兼容性。
- 固定依赖：[langgraph 1.2.14](https://pypi.org/project/langgraph/1.2.14/)、[fastapi 0.142.2](https://pypi.org/project/fastapi/0.142.2/)、[pydantic 2.13.5](https://pypi.org/project/pydantic/2.13.5/)、[uvicorn 0.54.0](https://pypi.org/project/uvicorn/0.54.0/)。前三MIT，uvicorn BSD-3-Clause。版本按任务锁定，公开页面及许可由主控独立网络核对；本岗不声称运行兼容。

## 实际静态范围

只允许文本、AST和JSON解析及手推；未运行测试/课堂，未导入项目代码，未调用模型、服务、n8n或安装下载。静态通过不能替代unittest、真实模型和端到端验证。

实际静态检查退出码0：12文件清单一致；5个Python文本ast.parse成功；3个JSON经独立重复键检测解析；9个领域与3个控制测试定义；四项固定依赖一致；n8n六节点inactive、无credentials键、两分支fullResponse/neverError及statusCode转发；EOF单换行且无行尾空白；未见旧场景标识。仅解析文本，未导入任何项目模块。

主控只读网络证据runtime/network-check-20270102.json：四固定PyPI版本非yanked、声明Python要求兼容3.11；未安装。第三方版本和许可来源为上述各版本PyPI页面（前三MIT、uvicorn BSD-3-Clause）。API及n8n资料为本轮滚动接口核对，不等于这些固定版本的兼容执行证据。GitHub账号、凭据归属及Actions由主控核查，本工程岗未操作Git或发布。
