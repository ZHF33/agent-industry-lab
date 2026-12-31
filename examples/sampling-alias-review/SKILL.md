---
name: sampling-alias-review
description: 声明的均匀采样实正弦候选频率折叠复核与人审
---

使用 `ALIAS-DEMO-A`、`ALIAS-CASE-001` 和 DAQ-01。读取 policy 与 acquisition snapshot，核对同一采集身份和时效，使用 `compute_aliases` 比较声明候选。模型自主选择工具，依据错误反馈纠正，最终引用精确来源 ID，最多四轮。

频率单位必须 Hz；严格整数采样率1..100000、候选频率0..1000000、观测中心0..50000、误差0..10。1..8条候选，id与频率均唯一。五项模型声明必须为真正布尔 True。观测整个闭区间必须位于[0,fs/2]；奇数fs用 `2*upper<=fs`，不截断区间。证据必须不晚于as_of，年龄不超过60秒，保留微秒精度；JSON重名键拒绝。

计算 `r=f%fs`、`fold=min(r,fs-r)`，逐项保留原频率、余数、折叠频率、匹配布尔、端点警示。匹配数为0/1/多分别输出 no_compatible_candidates/single_within_declared_candidates/ambiguous_candidates。只有单匹配返回原频率，否则 null，DC0有效。唯一性仅限声明列表；端点可能相位/幅度退化，不保证可观测。

在 `sampling_alias_review` 等待具名 approve/reject。不得从样本恢复频率、做FFT、改变采样率/滤波器、控制设备、发消息或认证抗混叠。所有动作字段维持 false。模型建议标为不可信文本，人审接受报告不扩展权限。

本次仅静态检查，不运行测试、课堂、模型、服务，不导入项目或n8n，不安装依赖或触发费用。
