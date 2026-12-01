---
name: coolant-flow-review
description: 复核不等间隔流量累计与缺测覆盖，生成供人工审核的估计报告。
---

模型自主调用lookup_policy、lookup_flow、integrate_flow并读取结果，最多四轮，每轮最多三个白名单工具。范围line_id由服务端固定；工具失败反馈供纠正，缺必需工具或来源不允许结束。

区分流量与累计量，解释每段秒数、梯形估计、覆盖秒数和未知秒数。超长间隔不跨越累计，完整总量保持None；已覆盖段估计不能当完整窗口总量。批准只接受报告，不操作设备或台账。运行见README，合同与基建评估见CHECKS。
