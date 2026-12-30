# 从零到一学大模型

**零基础中文课程 · 365个学习单元 · 从理解模型到交付应用。**

[开始第一期](lessons/day-001.md) · [365天教学计划](PLAN-365.md) · [资料拆解与来源](SOURCES.md) · [课程数据](curriculum.json) · [原理主线与来源映射](PRINCIPLES-AND-SOURCE-MAP.md)

不预设Python、数学、HTTP或数据库基础。先用生活例子建立概念，再用小练习理解输入、动作和结果，逐步连接本仓库工业Agent案例。每天更新一单元；Day为顺序编号，可复习顺延，不绑定具体日历日期。计划不等于正文已全部完成。

## 课程路线

| 单元 | 阶段 | 阶段成果 |
| --- | --- | --- |
| 001–030 | 模型与数字工具入门 | 任务卡和模型应用关系图 |
| 031–060 | Python与资料处理 | 脱敏资料整理脚本 |
| 061–090 | 模型接口与提示 | 有输出校验的助手设计 |
| 091–120 | 数学直觉与模型机制 | 可解释的模型工作链 |
| 121–150 | 资料与检索 | 有来源的小型文档库 |
| 151–180 | RAG问答与迭代 | 有证据、会说不知道的知识助手 |
| 181–210 | 界面与业务服务 | 界面/API/模型分工明确的应用 |
| 211–240 | Agent与业务工作流 | 受控工具调用与人工审批 |
| 241–270 | 数据与轻量微调 | 数据集、训练配置与可选实验方案 |
| 271–300 | 偏好优化与推理效率 | 质量、成本、延迟取舍报告 |
| 301–330 | 可靠性、评估与安全 | 可追踪且权限明确的服务设计 |
| 331–360 | 多模态与综合项目 | 行业场景作品 |
| 361–365 | 毕业交付 | 评估、运行手册、许可与复盘 |

## 已发布

| 期数 | 主题 | 学完交付 |
| --- | --- | --- |
| [Day 001](lessons/day-001.md) | 大模型到底是什么？从“会接话”到“能交付” | 生成机制、概率与训练损失推演、应用图与任务卡 |
| [Day 002](lessons/day-002.md) | 模型与聊天产品：同一颗“大脑”，为什么会有不同表现？ | 消息与历史机制、四组输入对照、故障定位 |
| [Day 003](lessons/day-003.md) | 训练与使用：模型到底什么时候“学进去”了？ | 参数更新、单步梯度推演、输入变化对照 |
| [Day 004](lessons/day-004.md) | 参数为什么不是资料库目录？ | 共享权重、资料查表、来源与检索路径 |
| [Day 005](lessons/day-005.md) | Token是什么：同一句中文，为什么不只有一个“长度”？ | 字符/字节/词元、BPE推演与两套词表对照 |
| [Day 006](lessons/day-006.md) | 上下文像工作台：保存过的聊天，为什么模型未必看得到？ | 消息到词元、上下文与参数区别、预算手算与选择策略 |
| [Day 007](lessons/day-007.md) | 生成不等于查证：一句很顺的答案，怎么知道它对不对？ | 生成概率、温度推演、Decimal核算与证据支持 |
| [Day 008](lessons/day-008.md) | 模型不会凭空上网 | 模型与应用、工具调用意图、执行轨迹与来源证据 |
| [Day 009](lessons/day-009.md) | 为什么需要工具？ | 输入契约、严格校验、结果反馈与权限边界 |
| [Day 010](lessons/day-010.md) | 什么时候应该拒绝自动化？ | 证据、可信授权、后果与人工规则；有界路由实验 |
| [Day 011](lessons/day-011.md) | 把业务问题写成任务 | 任务卡与验收边界 |
| [Day 012](lessons/day-012.md) | 输入资料与任务指令 | 消息结构、权限与工具白名单 |
| [Day 013](lessons/day-013.md) | 输出格式与验收 | 语法、证据与业务许可 |
| [Day 014](lessons/day-014.md) | 合成资料与隐私 | 合成数据与字段白名单 |
| [Day 015](lessons/day-015.md) | 文件与文件夹 | 目录结构、编码与文件读取 |
| [Day 016](lessons/day-016.md) | 绝对路径与相对路径 | 起点、工作目录与路径组合 |
| [Day 017](lessons/day-017.md) | 文本编码与换行 | UTF-8 字节、LF 与 CRLF、文本读取对照 |
| [Day 018](lessons/day-018.md) | 命令行与工作目录 | 解释器、参数与当前目录 |
| [Day 019](lessons/day-019.md) | Python 脚本是什么 | 函数调用、返回值与脚本入口 |
| [Day 020](lessons/day-020.md) | 变量与字符串 | 名称绑定、前导零与格式校验 |
| [Day 021](lessons/day-021.md) | 数字与布尔值 | 类型校验、缺失值与浮点对照 |
| [Day 022](lessons/day-022.md) | 列表装多条资料 | 列表顺序、索引与追加方式 |
| [Day 023](lessons/day-023.md) | 字典表示业务对象 | 键值查找、缺失与同键覆盖 |
| [Day 024](lessons/day-024.md) | 条件判断 | 比较条件、分支顺序与边界值 |
| [Day 025](lessons/day-025.md) | 循环处理记录 | 逐条遍历、分支计数与待核记录 |
| [Day 026](lessons/day-026.md) | 函数的输入输出 | 参数绑定、返回值与显示 |
| [Day 027](lessons/day-027.md) | 异常与错误阅读 | 错误位置、异常类型与匹配捕获 |
| [Day 028](lessons/day-028.md) | JSON 交换格式 | 文本解析、字段契约与重新编码 |
| [Day 029](lessons/day-029.md) | 记录依赖与版本 | 直接依赖声明与安装版本观察 |
| [Day 030](lessons/day-030.md) | 入门任务卡验收 | 字段验收、内容基准与人工责任 |
| [Day 031](lessons/day-031.md) | 读取文本文件 | 文件定位、UTF-8解码及缺失错误 |
| [Day 032](lessons/day-032.md) | 写入新文件避免覆盖 | 排他创建、已存在错误与半成品边界 |
| [Day 033](lessons/day-033.md) | 路径存在性检查 | 存在观察、文件类型与查询间隙 |
| [Day 034](lessons/day-034.md) | CSV表格读取 | CSV引号、表头及字段契约 |
| [Day 035](lessons/day-035.md) | JSON对象校验 | JSON语法、结构、严格类型及范围 |
| [Day 036](lessons/day-036.md) | 缺值与空字符串 | 缺字段、null、空白与零值区分 |
| [Day 037](lessons/day-037.md) | 类型转换的风险 | 信息丢失、真值及显式整数合同 |
| [Day 038](lessons/day-038.md) | 字段白名单 | 输入允许字段、必填校验与输出投影 |
| [Day 039](lessons/day-039.md) | 日期字符串解析——先看写法，再看日历 | 规范日期、日历有效性与时刻边界 |
| [Day 040](lessons/day-040.md) | 统一时间口径 | 机制、反例与[课堂示例](examples/day040_utc_normalization_lab.py) |
| [Day 041](lessons/day-041.md) | 正则表达式入门 | 机制、反例与[课堂示例](examples/day041_regex_lab.py) |
| [Day 042](lessons/day-042.md) | 字符串清理 | 机制、反例与[课堂示例](examples/day042_string_cleaning_lab.py) |
| [Day 043](lessons/day-043.md) | Unicode姓名比较 | 机制、反例与[课堂示例](examples/day043_unicode_name_lab.py) |
| [Day 044](lessons/day-044.md) | 单位与数量 | 机制、反例与[课堂示例](examples/day044_quantity_units_lab.py) |
| [Day 045](lessons/day-045.md) | 金额Decimal | 机制、反例与[课堂示例](examples/day045_decimal_money_lab.py) |
| [Day 046](lessons/day-046.md) | 记录唯一编号 | 机制、反例与[课堂示例](examples/day046_record_identity_lab.py) |
| [Day 047](lessons/day-047.md) | 重复事件识别 | 机制、反例与[课堂示例](examples/day047_event_replay_lab.py) |
| [Day 048](lessons/day-048.md) | 列表排序与筛选 | 机制、反例与[课堂示例](examples/day048_sort_filter_lab.py) |
| [Day 049](lessons/day-049.md) | 按键关联资料 | 机制、反例与[课堂示例](examples/day049_key_join_lab.py) |
| [Day 050](lessons/day-050.md) | 一对多关系 | 机制、反例与[课堂示例](examples/day050_one_to_many_lab.py) |
| [Day 051](lessons/day-051.md) | 汇总与分组 | 机制、反例与[课堂示例](examples/day051_group_summary_lab.py) |
| [Day 052](lessons/day-052.md) | 函数拆分 | 机制、反例与[课堂示例](examples/day052_function_split_lab.py) |
| [Day 053](lessons/day-053.md) | 模块与导入 | 机制、反例与[课堂示例](examples/day053_module_import_lab.py) |
| [Day 054](lessons/day-054.md) | 虚拟环境原理 | 机制、反例与[课堂示例](examples/day054_env_probe_lab.py) |
| [Day 055](lessons/day-055.md) | 安装与锁定依赖 | 机制、反例与[课堂示例](examples/day055_pin_contract_lab.py) |
| [Day 056](lessons/day-056.md) | 配置与环境变量 | 机制、反例与[课堂示例](examples/day056_config_lab.py) |
| [Day 057](lessons/day-057.md) | 日志脱敏 | 机制、反例与[课堂示例](examples/day057_redaction_lab.py) |
| [Day 058](lessons/day-058.md) | 编写一个断言 | 机制、反例与[课堂示例](examples/day058_assert_lab.py) |
| [Day 059](lessons/day-059.md) | 测试正常与异常输入 | 机制、反例与[课堂示例](examples/day059_input_tests_lab.py) |
| [Day 060](lessons/day-060.md) | 资料清洗小项目验收 | 机制、反例与[课堂示例](examples/day060_cleaning_project.py) |
| [Day 061](lessons/day-061.md) | API像服务窗口 | 机制、反例与[课堂示例](examples/day061_api_window_lab.py) |
| [Day 062](lessons/day-062.md) | HTTP请求与响应 | 机制、反例与[课堂示例](examples/day062_http_bytes_lab.py) |
| [Day 063](lessons/day-063.md) | 方法路径请求头 | 机制、反例与[课堂示例](examples/day063_route_headers_lab.py) |
| [Day 064](lessons/day-064.md) | 状态码与业务结果 | 机制、反例与[课堂示例](examples/day064_business_state_lab.py) |
| [Day 065](lessons/day-065.md) | 密钥存放边界 | 配置与认证请求头、模型上下文边界及合成分支实验 |
| [Day 068](lessons/day-068.md) | 角色消息结构 | 服务端组装、历史来源与[课堂示例](examples/day068_role_assembly_lab.py) |

其余单元见计划，发布后才加入此表。不创建空正文或把规划链接伪装成已发布课程。

## 每天怎么学

建议30–60分钟，难度较高时可拆开复习：读场景与原理、手工推演、完成练习、对照解释性答案，再记录不理解的地方。每一期包含前置条件、术语、反例、最小实验或可推演案例、预期输出、常见错误和来源。无GPU路线优先；不默认下载模型、启动服务或购买算力。

## 与现有栏目关系

本系列是从零递进的教学主线；[基建知识库](../knowledge-base/README.md)用于按问题深入查阅；[工业Agent系列](../README.md)提供项目载体。已有文章可作延伸阅读，但不以重复链接代替新一期教学。原基建框架保持不绑定日期，新365单元计划仅属于本栏目。

本系列由JOJO独立编写，参考上游主题并补充工程教学，不是Datawhale或Maxime Labonne官方课程。原创文字和示例按仓库MIT许可；上游内容及品牌保留各自权利，参见[SOURCES.md](SOURCES.md)。
