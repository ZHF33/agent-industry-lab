# 第45讲：滞回阈值、状态记忆与采样中断

目标：同一个压力读数为什么会对应不同状态？什么时候必须放弃旧状态？学完能逐行复盘双阈值规则，并区分状态恢复、缺测重置与设备安全。本讲属于十二模块“观测与评估”，连接状态管理、数据契约。无需模型、数据库或控制设备。

关联[压缩空气压力告警复核 Agent](../examples/pressure-hysteresis-review/README.md)与[课堂脚本](examples/pressure_hysteresis_lab.py)。已有第12讲解释事件身份与分组，第8讲解释时效，第41讲解释失败与缺证。本讲新增的是：状态取决于历史，而采样中断会让这份历史失效。

## 1. 从“反复响铃”说起

假设教学工厂低于600 kPa就告警，达到600就立刻取消。读数599、601、599、601会不断触发与恢复。**kPa**是千帕，压力单位；这些数值只用于合成实验，不能照搬为实际设备限值。

像空调温控器，开机与停机采用不同温度，避免边界一抖就切换；这叫**滞回**，输出与输入历史有关。类比边界：这里只复盘软件状态，不接电气输出，不证明设备安全，也没有实现所有温控器的计时与联锁功能。

本例设低于600进入low，达到650才成为normal，600到650之间保留旧状态。恢复阈值与触发阈值相差50 kPa，构成幅度上的滞回带。

小问题：625一定正常吗？
答案：不一定。旧状态normal则保留normal，旧状态low则仍low；历史未知时只能保留unknown。

## 2. 为什么不能只写“压力对应状态”的表

设当前读数`x_t`，上次状态`s_(t-1)`，本次状态`s_t`。t只是第几次采样，不要求间隔相等。本例转换：

- x_t < 600：s_t = low。
- x_t >= 650：s_t = normal。
- 600 <= x_t < 650：s_t = s_(t-1)。

同一个x会因历史不同而输出不同s。**状态机**就是用“已有状态加新输入”决定“下一状态”的机制。它不要求模型猜测历史，应由明确代码保存和转换。

这里的等号是本项目规则：恰600不触发新的low，恰650建立normal。厂商示例可能用不同不等号，不能从“滞回”一词推断边界。本例采用整数kPa，减少浮点边界误解；它没有做小数测量量化。

问题：在600处已知low会恢复吗？
答案：不会，600仍处于记忆带；恢复需达到650。

## 3. 初始状态是输入，不能伪造

截取某一段历史时，第一条若是640，仅凭它无法知道之前是否low。因此策略声明：12:30:50Z的初始状态normal。这个时点是窗口起点状态的证据锚点，Z表示UTC时间；不是“策略签发时就永远正常”。

初始状态时点<=策略证据签发时点<=快照签发时点<=复核时点。首条读数必须晚于初始锚点，全部读数严格递增且不晚于快照签发。代码拒绝重复时间与乱序，不暗自重新排序后掩盖上游矛盾。

初始状态可以unknown。第一次读数若仍在中间带，就应继续unknown，不能因为图表需要起点就填正常。

小问题：工具只有最后三条记录，模型能补一个normal起点吗？
答案：不能；需要外部状态证据，或显式使用unknown并保留不确定性。

## 4. 采样断了，记忆还能用吗

本例最多允许相邻采样间隔30秒，严格“大于30”才重置unknown，恰30继续使用历史。先做间隔检查，再做压力阈值判断。

若间隔80秒后读到625，结果unknown；缺测期间可能跨越过触发或恢复阈值，不能延用旧normal。若同样断档后读到590，当前点可建立low，但不能推断低压从何时开始。

这与复核时效是两步：历史扫描按相邻采样检查；扫描结束后，再比较复核时点与最后读数。最后读数太旧时，`state_at_review`为unknown，但`last_observed_state`保留最后一次记录的状态，避免改写历史。

问题：断档后660能计为“已知低压恢复”吗？
答案：不能。先重置unknown，再建立normal，是从未知建立状态；只有直接low到normal才计入已知恢复。

## 5. 八条读数逐步推演

初始12:30:50为normal；全部日期为合成2026-11-24。

| 时刻UTC | kPa | 处理依据 | 本次状态 |
| --- | --- | --- | --- |
| 12:31:00 | 640 | 初始normal，中间带 | normal |
| 12:31:10 | 599 | 低于600 | low |
| 12:31:20 | 610 | 中间带保留low | low |
| 12:31:30 | 649 | 仍未达到650 | low |
| 12:31:40 | 650 | 达到恢复边界 | normal |
| 12:33:00 | 625 | 间隔80秒，先重置未知 | unknown |
| 12:33:10 | 590 | 从未知建立low | low |
| 12:33:20 | 660 | 从low恢复 | normal |

计数：low进入2次、已知恢复2次、间隔重置1次。第二次low进入是观察状态建立，不证明物理故障刚刚发生。复核在12:33:25，末点年龄5秒，仍normal；改到13:00，当前复核状态unknown。

这没有计算连续低压持续时间。离散采样之间可能发生未观测变化，不能把两条记录间隔直接当成全程低压证明。

## 6. 从原理读代码

[agent.py](../examples/pressure-hysteresis-review/agent.py)的`next_state()`只做幅度转换：

```python
# 示意调用：需先从工程导入next_state，不能独立运行
state = next_state(previous, pressure, low, recovery)
```

输入previous为字符串状态、pressure为整数、low与recovery为阈值；输出新字符串状态。没有读取文件或调用模型，因此容易逐项核对。

`assess()`先检查字段、单位、时刻与数量，再按顺序扫描。时间差使用datetime的总秒数：

```python
# 摘录理解用：变量需来自assess，不能独立运行
gap_seconds = (at - previous_at).total_seconds()
if gap_seconds > gap_limit:
    state = "unknown"
state = next_state(state, pressure, low, recovery)
```

输入当前和上一时刻；动作先清理不可靠记忆，再接纳当前读数。每行轨迹保存before、gap_reset、after_gap、state，可看见两个步骤。轨迹最多1000行，扫描时间约O(n)，即记录数翻倍，处理量大致翻倍。

Agent另外负责模型自主选工具、执行、读反馈和最多四轮停止。规则阈值不由模型修改；人审前必须完成三个只读工具并引用来源。文本建议存为不可信字段，不能替代结构化轨迹。

## 7. 最小实验与预期

环境Python3.11+、完整仓库，只有标准库，不安装服务依赖，不启动模型。PowerShell从仓库根目录执行：

```powershell
python knowledge-base/examples/pressure_hysteresis_lab.py
```

脚本复用工程纯工具，读合成JSON，不调用chat。预期：

```text
states: normal,low,low,low,normal,unknown,low,normal
entries=2 recoveries=2 gaps=1
late_review: unknown
same_value: normal low
```

末行固定同一625读数，只改变previous，演示历史依赖。这里是手推的预期，本次没有执行课堂脚本、测试或模型；完成的检查为语法、结构、链接及逐行逻辑审查。

需要进一步验收时可手动运行项目README中的unittest命令；脚本模型验证控制流程，不代表真实模型或PLC实机验证。

## 8. 常见失败与工程取舍

出现ValueError先检查：单位是否写成bar、压力是否布尔或小数、重复时间、乱序、读数晚于签发、初始锚点是否矛盾。不要用默认0代替坏读数，那会制造低压证据。当前代码遇到坏点整份拒绝，尚无质量位与坏点隔离。

没有初始证据：用unknown，不伪造normal。中断后中间带unknown：是设计输出，不该为了“看起来正常”改掉。复核太晚：获取新证据或承认未知，不重写最后观察状态。

幅度滞回与**持续时间门槛**不同。Prometheus的for可要求条件持续一段时间，keep_firing_for可在条件不再满足后保持一段时间；本例只用两条压力阈值与间隔上限，没有持续触发计时，也没有导入Prometheus规则。缺测重置不是无条件自动解除告警。

完整基础设施评估见[工程记录](../examples/pressure-hysteresis-review/CHECKS.md)。MVP使用内存人审、固定JSON和受限工具；生产需评估传感器质量、持久状态、独立起点证据和鉴权身份，本例不操纵设备。不能把复盘建议接成安全联锁。

## 9. 练习与答案

1. 初始low，读640、650、649，会怎样？答：low、normal、normal；恢复后649在记忆带保留normal。
2. 初始unknown，读600、650？答：unknown、normal；600不低于触发阈值。
3. 间隔恰30秒与31秒读625？答：30保留先前状态；31先重置unknown。
4. 读数从low经过80秒到660，算恢复吗？答：不算已知low到normal，间隔打断记忆；当前点只能重新建立normal。
5. 两条low相隔10秒，能保证这10秒始终低压？答：不能，采样间状态未观测。

当日交付：手写八行状态表，保存自己运行时的四行输出，解释一个未知分支。未运行只登记预期，不填实测通过。

## 10. 官方资料、映射与许可

核查2026-11-24。实际阅读Schneider FAQ《How to define and set up Hysteresis (Deadband) in Setpoint Module?》中高低限相同导致反复事件、分开高低限形成死区及延迟设置说明，对应第1–2、8节；本项目边界等号与unknown策略自行声明，不声称复刻厂商功能块。Machine Expert功能块链接本次重定向后无法打开，未计入正文研读。实际阅读Prometheus告警for/keep_firing_for解释，对应第8节时间门槛差异；阅读Python timedelta.total_seconds对应第6节间隔计算。

- [Schneider滞回与死区说明](https://www.se.com/be/en/faqs/FA401215/)
- [Prometheus告警规则](https://prometheus.io/docs/prometheus/latest/configuration/alerting_rules/)
- [Python时间差](https://docs.python.org/3.11/library/datetime.html#datetime.timedelta.total_seconds)

讲义、业务规则、示例原创MIT；第三方资料保留原许可。
