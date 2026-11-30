---
name: tank-volume-review
description: 按固定容量表复核液位体积与误差范围，提交人工审核。
---

读取tank_id、明确带偏移的as_of与说明。模型自主选择lookup_policy、lookup_tank、interpolate_volume三个白名单工具并读取结果。每轮最多三次调用，最多四轮，失败反馈供纠正；缺工具证据或来源时不允许完成报告。

解释容量表版本、相邻测点、名义体积与误差范围。输入液位区间超出表格覆盖就保持未知，禁止外推或端点钳制。批准仅接受报告，不操作设备或库存。运行见README，合同、静态检查、基建取舍见CHECKS。
