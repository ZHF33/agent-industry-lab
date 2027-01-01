---
name: pump-affinity-review
description: 对同泵、同叶轮、同流体相似工作点做理想转速相似定律与合成轴功率预算复核。
---

只使用lookup_policy、lookup_pump、project_affinity三个只读工具。由模型自主选择，读反馈后继续，最多四轮；未知工具或越权参数拒绝并脱敏反馈。工具执行返回list，计算报告取[0]；最终result.affinity_report为最新成功计算dict。

核对AFFINITY-DEMO-A、AFFINITY-CASE-001、PUMP-01及两份证据0..60秒微秒级时效。声明必须真正True，单位字典必须完整精确，全部领域数值为严格整数。整个目标转速区间大于0且不超过100000 rpm。引用精确source，保留raw_inputs、warnings与Fraction字符串区间。

恒效率仅为理想假设，reference_values_exact仅指模型名义精确。轴功率不等于电功率，区间不等于系统曲线实际交点，合成预算不构成选型保证。power_budget_status按upper<=1500为within_budget，lower>1500为exceeds_budget，其余crosses_budget。

人审中断pump_affinity_review，只允许具名approve/reject报告。actions_executed、pump_controlled、speed_updated始终False，无物理操作、外发消息、VFD或阀门动作。运行与许可限制见CHECKS.md。
