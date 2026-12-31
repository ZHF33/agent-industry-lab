# 均匀采样频率折叠候选复核

面向设备与仪表工程师：现场看到低频峰值时，先检查多个声明源频率是否可能折叠到同一观测区间，形成可供人工复核的证据。输入为合成采集声明、候选频率列表与审阅时刻；输出为逐候选兼容性报告、模型解释、工具轨迹和人审状态。

只比较声明候选的频率兼容性，不处理样本、不做 FFT，也不恢复真实频率。DAQ-01 的采样率 1000 Hz、观测 100±1 Hz 下，声明的 100/900/1100/1900 Hz 全折叠至 100 Hz，因此保留四候选，`status=ambiguous_candidates`、`selected_frequency_hz=null`。

流程：提交 ALIAS-CASE-001 → 模型自主选择 `lookup_policy`、`lookup_acquisition`、`compute_aliases` → 确定性工具执行与反馈 → 模型引用来源 → `sampling_alias_review` 中断 → 具名人审 approve/reject。最多四轮模型调用，错误工具反馈可供纠正。报告含原频率、余数、折叠频率、闭区间匹配、DC/Nyquist 警示与原始输入。人审只确认报告，不改变采样率、滤波器或设备，不发送消息，也不认证抗混叠措施。

单匹配状态 `single_within_declared_candidates` 只表示声明列表内唯一；无匹配 `no_compatible_candidates`；多匹配 `ambiguous_candidates`。仅单匹配返回原始 `selected_frequency_hz`，其余为 null；DC 的 0 是有效频率。DC/Nyquist 端点可能发生相位或幅度退化，兼容性不保证波形可观测。

## 运行方式

Python 3.11+，在本目录使用隔离环境并安装 requirements.txt。启动前在当前会话配置 `SAMPLING_ALIAS_API_KEY` 与可用本地 Ollama 模型 `OLLAMA_MODEL`。模型地址固定 `http://127.0.0.1:11434/api/chat`，默认 qwen3:4b。不要把密钥写入文件。

```powershell
python -m pip install -r requirements.txt
python -m uvicorn api:app --host 127.0.0.1 --port 8170 --workers 1
```

`POST /triage`：请求体见 sample.json，请求头 `X-API-Key`。响应包含 thread_id、pending_review 与 result。使用该 thread_id 向 `POST /threads/{thread_id}/review` 提交 `{"decision":"approve","reviewer":"工程师姓名"}` 或 reject。检查点仅进程内存保存，重启丢失；单进程锁忙返回 429。人审后不会产生控制动作。

n8n-workflow.json 是 inactive 六节点配套模板，包含提交复核与人工审核两条分支。凭据值不在模板内；两条请求分支转发 HTTP 状态。正式使用需先配置独立 webhook 凭据及 API Header 凭据。

配套操作说明见 SKILL.md；合成输入见 sample.json 与 acquisition_snapshot.json。九组领域测试及三组脚本控制测试源码位于 test_tools.py、test_graph.py，预期结果见 CHECKS.md；需要运行时可在本目录执行 `python -m unittest test_tools test_graph`。

源码许可证沿项目 MIT；四直接依赖与许可来源、静态结果和未验证项见 CHECKS.md。
