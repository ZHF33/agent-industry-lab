# 交付检查与限制

核查日期：2026-12-31。参考读取版本：publish-20261014/examples/moisture-basis-review 当前文件；保留 LangGraph 四轮自主工具循环、反馈轨迹、来源引用、人审中断与 FastAPI 单进程模式。Codex Team稳定2.7.1 software门槛要求真实测试日志；与本次用户“仅静态”要求冲突，未运行测试，未伪造执行证据，software执行验收未满足。

## 范围与基建评估

|项|实现或评估|证据/边界|
|---|---|---|
|领域结果|整数余数与镜像折叠，声明候选内比较|agent.py；无采样样本或FFT|
|输入契约|整数不接受bool/float；数量/身份/唯一/单位/五项真True|agent.py；非法值拒绝|
|区间|整个观测闭区间合法；奇fs用2倍上界|无clamp|
|时效|两证据同review与DAQ-01，0..60秒含边界，微秒|未来证据及超1微秒拒绝|
|JSON|文件、API请求禁止重复对象键，嵌套同样拒绝|unique_object|
|模型|本地Ollama自主工具，最多四轮|无真实模型调用证据|
|反馈/轨迹|白名单工具，错误脱敏并反馈，可纠正|graph_agent.py|
|来源|精确source ID，报告保留原输入|提示文本不可信，不当作领域真值|
|人审|具名approve/reject恢复中断|只批准报告，动作恒false|
|HTTP|FastAPI严格schema、共享API密钥、单进程锁、失败状态|缺密钥503、错密钥401、忙429；异常502|
|存储/恢复|内存检查点；重启丢失|不提供持久化、租户隔离或生产恢复保证|
|编排|六节点inactive n8n模板，无凭据值，转发上游状态|未导入，禁用运行|
|依赖|四直接依赖精确锁定，未安装|未锁传递依赖/哈希，未验证供应链或兼容性|
|测试|九域组+三控制组源码交付|未执行，不能声称通过|
|许可|项目示例沿项目MIT；依赖见下表|不复制厂商图文|

## 手推预期（非测试日志）

|域组|输入/边界|预期|
|---|---|---|
|1 四候选|fs1000，100±1；100/900/1100/1900|余数100/900/100/900，fold全100；四匹配，ambiguous，selected null|
|2 单/无匹配|仅900 / 仅200|受限唯一selected900 / 无匹配selected null|
|3 DC/Nyquist|观测0或500±0；对应候选|selected0或500；endpoint true，退化警示|
|4 区间与奇fs|0±1、500±1；fs999中心500|拒绝；fs999中心499候选500折叠499可匹配；99/101均含于100±1|
|5 严格范围|bool/float/越界；fs1、fs100000、freq1000000、freq0|非法拒绝；合法上/下界保留|
|6 候选集合|0或9条、重id、重freq、空id、额外字段|拒绝；8条唯一合法|
|7 声明身份|false/1/字符串true、kHz、错DAQ或review|拒绝|
|8 时效|60秒整；60秒+1微秒；未来1微秒；等价时区|整边界与等价时区接受；其余拒绝|
|9 JSON/工具|嵌套重名键；未知工具/错参数/额外参数|拒绝|

三控制测试源码：正常工具反馈→来源引用→暂停→具名批准；错误工具→脱敏反馈→纠正；持续工具调用在四轮后拒绝。控制测试为脚本模型替身，不证明真实模型表现。API、n8n与课堂未执行。

## 实际静态检查

使用标准库 ast.parse 解析五个Python文本，json.loads配合独立重名钩子解析三个JSON文本。仅解析文本，不导入项目。检查12文件清单、九个领域测试函数、三个控制测试函数、固定依赖、六节点inactive模板及无credentials键。结果：退出码0；12文件清单一致；5个AST解析成功；3个JSON解析成功；九个领域测试函数与三个控制测试函数存在；四直接依赖锁定一致；六节点inactive模板无credentials键、两分支转发statusCode；未见旧场景标识。仅静态结构检查成功，不等价于运行、集成或真实模型测试。

## 官方资料与许可（2026-12-31核实）

- NI [Nyquist Theorem](https://www.ni.com/docs/en-US/bundle/ni-scope/page/nyquist-theorem.html)：网页标注更新2026-07-27；核实高于fs/2分量可表现为较低频率。此处不采用端点必可重建的结论。
- Analog Devices [Folded-Frequency Calculator](https://www.analog.com/en/resources/design-notes/foldedfrequency-calculator.html)：核实第一Nyquist区与镜像折叠背景；仅用于概念核对，本例公式自行实现，不复制其算法文字或图。
- [langgraph 1.2.14](https://pypi.org/project/langgraph/1.2.14/)：MIT。
- [fastapi 0.142.2](https://pypi.org/project/fastapi/0.142.2/)：MIT。
- [pydantic 2.13.5](https://pypi.org/project/pydantic/2.13.5/)：MIT。
- [uvicorn 0.54.0](https://pypi.org/project/uvicorn/0.54.0/)：BSD-3-Clause。

传递依赖许可与部署环境尚未审计；本地模型权重的许可、可用性、输出质量未核查。真实运行需后续授权，当前不能给出部署就绪或抗混叠认证结论。

## 基建逐项取舍补充

模型接入使用Ollama HTTP与显式messages/tools；API契约使用FastAPI/Pydantic；状态使用LangGraph内存检查点与单进程锁。Redis缓存/限流暂不需要：低并发合成MVP使用忙拒绝，计划多实例时再评估共享限流。数据库暂不需要：不保存真实业务或长期会话，计划持久化审批时增加状态存储及恢复验证。对象存储、向量/全文检索、RAG暂不需要：输入只有固定小型JSON，不检索文档。异步队列暂不需要：同步有界循环，长任务/取消计划另行设计。MCP暂不需要：三本地只读业务适配工具足够，未来接真实采集系统再定义只读契约。编排使用LangGraph与可选inactive n8n模板，Dify和额外LangChain层暂不需要，避免重复编排。容器/反向代理暂不需要：只给本地127.0.0.1单进程运行方式，未验证部署。观测评估采用可审计工具轨迹与测试源码，后续真实模型评估单独授权；共享密钥只来自环境，具名审阅不等于身份认证，缺租户隔离与持久审计。HTTP超时及四轮上限已有；幂等业务写操作不存在，失败不自动重试业务动作。人工审批只认可报告。备份恢复暂不需要保存业务状态，当前重启丢失，计划持久化后设计恢复演练。所有外部平台/生产接入均未实机验证，不作生产承诺。

接口核对来源（2026-12-31）：[Ollama Chat](https://docs.ollama.com/api/chat)、[Tool calling](https://docs.ollama.com/capabilities/tool-calling)、[LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/use-graph-api)、[LangGraph interrupts](https://docs.langchain.com/oss/python/langgraph/interrupts)、[n8n HTTP Request](https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.httprequest/)。这些为官方接口文档核对，不是平台执行证据。
