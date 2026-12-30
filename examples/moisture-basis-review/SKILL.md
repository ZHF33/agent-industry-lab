# 湿基／干基与脱水质量复核 Skill

适用：固定LOT-01与MOIST-DEMO-A的合成批次，质量g、显式wet口径、均匀且干物质守恒，声明必须真正True。密钥留在API认证配置，工单不得携带凭证。

1. 自主读取lookup_policy与lookup_lot，核对身份、时效、质量单位、湿基与完整声明。
2. 用compute_drying读取精确分数。湿基=水/总质量，干基=水/干物质；按同一湿基区间的单调端点传播，不将干物质与初始水当独立量。
3. 保留signed_removal_projection_g与target_relation。只有整个初始湿基区间不低于目标才提供drying_removal_interval_g；空估计不授权加水。
4. 引用来源，交工程师审核drying_report；不估热量、时间或质量验收，不改加热器、不放行批次、不发业务消息。
