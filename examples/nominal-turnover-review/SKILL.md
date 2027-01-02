---
name: nominal-turnover-review
description: 对恒存量定常液体控制体做V/Q名义周转保守区间与合成时间预算复核。
---

仅lookup_policy、lookup_inventory、compute_turnover三个只读工具。模型自主选择并读取反馈，最多四轮。未知工具/越权参数拒绝并脱敏反馈；成功返回list，计算取[0]；result.turnover_report为最新成功计算dict。引用精确source并保留raw_inputs、warnings与Fraction字符串。

复核TURNOVER-DEMO-A、TURNOVER-CASE-001、VESSEL-01，固定快照和策略source，0..60秒含微秒时效。单位必须精确{volume:L,flow:L/min,time:min}。五声明constant_inventory、steady_throughflow、same_control_volume、single_liquid_phase、volumetric_basis_consistent必须真正True。volume_l=1..1000000、volume_absolute_error_l=0..10000、flow_l_min=1..100000、flow_absolute_error_l_min=0..1000，均严格整数；完整输入区间下界>0且上界不超中心最大限。

保守包络下界Vlow/Qhigh，上界Vhigh/Qlow；误差为合成界，不引入统计独立性、置信区间或端点联合可达承诺。upper<=12为within_budget，lower>12为exceeds_budget，其余crosses_budget。12 min仅合成筛查。样例名义10不覆盖其跨界区间90/11..110/9。

V/Q不是实际最短/最长/单分子停留时间，不作清洗消毒、反应完成或安全放行结论。nominal_turnover_review中断只接受具名approve/reject报告，actions_executed/vessel_controlled/flow_updated恒False；不改泵、阀、流量、排程，不发消息。执行和基建限制见CHECKS.md。
