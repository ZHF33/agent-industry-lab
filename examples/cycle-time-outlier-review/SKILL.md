---
name: cycle-time-outlier-review
description: 同机同品节拍的中位数/MAD相对偏离复核，保留原记录并提交人审。
---

模型自主选择lookup_policy、lookup_cycles、screen_cycles，读取结果并引用来源。最多四轮、每轮三个白名单调用；错误反馈供纠正，必需工具和来源缺失时不准结束。

解释原始MAD、每条绝对偏差/比值和严格大于阈值的候选。该启发式不是改进Z分数、故障概率或产品规格。MAD零时保留未知，不加epsilon、不强判正常。批准只接受报告，不删记录、改设备或判废。运行见README，合同及基建见CHECKS。
