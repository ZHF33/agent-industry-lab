# Agent Industry Lab

**JOJO's practical Agents, reusable Skills, and business workflows.**

一个持续实现的工程系列：场景 → 工作流 → 可运行代码 → 验收证据。

| Case | Stack | Verified scope |
| --- | --- | --- |
| [Bakery Agent source](examples/bakery-agent/README.md) | Dify, n8n, Python API, SQLite | Portable core source + synthetic fixtures; local demo verified |
| [Agentic-VSDR](docs/existing-agents.md#agentic-vsdr) | Vision-language diagnosis, restoration tools | Existing research simulation; real-model evaluation separate |
| [Bakery Content Review Skill](examples/bakery-review/README.md) | FastAPI, SQLite, structured evidence, n8n adapter | Local API implementation; see verification report |
| [Nominal Turnover Review](examples/nominal-turnover-review/README.md) | LangGraph, n8n, FastAPI | Exact V/Q interval screening, reciprocal flow bounds and engineer review |
| [Pump Affinity Review](examples/pump-affinity-review/README.md) | LangGraph, n8n, FastAPI | Ideal same-pump speed projections, exact flow/head/shaft-power intervals and engineer review |
| [Sampling Alias Review](examples/sampling-alias-review/README.md) | LangGraph, n8n, FastAPI | Declared real-sinusoid folding candidates, ambiguity evidence and engineer review |
| [Moisture Basis Review](examples/moisture-basis-review/README.md) | LangGraph, n8n, FastAPI | Wet/dry moisture bases, conserved dry solids and signed water-removal evidence |
| [Cylinder Force Review](examples/cylinder-force-review/README.md) | LangGraph, n8n, FastAPI | Opposed chamber pressures, signed ideal force enclosure and engineer review |
| [Current Loop Range Review](examples/current-loop-range-review/README.md) | LangGraph, n8n, FastAPI | Exact 4-20mA interval scaling, out-of-range evidence and instrumentation review |
| [Gear Train Review](examples/gear-train-review/README.md) | LangGraph, n8n, FastAPI | Signed compound-gear shaft speeds, exact tooth ratios and mechanical review |
| [Sensor Lag Review](examples/sensor-lag-review/README.md) | LangGraph, n8n, FastAPI | Common-window lag candidates, sign-aware exact correlation and engineer review |
| [Load Window Peak Review](examples/load-window-peak-review/README.md) | LangGraph, n8n, FastAPI | Exact rolling-window average peak, overlap energy evidence and engineer review |
| [Induction Slip Review](examples/induction-slip-review/README.md) | LangGraph, n8n, FastAPI | Synchronous-speed and signed-slip intervals, direction evidence and engineer review |
| [Single Machine Due Review](examples/single-machine-due-review/README.md) | LangGraph, n8n, FastAPI | Earliest-due-date sequence, signed maximum lateness and planner review |
| [Count By Weight Review](examples/count-by-weight-review/README.md) | LangGraph, n8n, FastAPI | Gross/tare mass intervals, feasible integer part counts and human review |
| [Water Totalizer Review](examples/water-totalizer-review/README.md) | LangGraph, n8n, FastAPI | Bounded rollover candidates, ambiguous consumption evidence and human review |
| [DC Feeder Drop Review](examples/dc-feeder-drop-review/README.md) | LangGraph, n8n, FastAPI | Exact two-wire DC resistance, voltage drop, line loss and engineer review |
| [Downtime Union Review](examples/downtime-union-review/README.md) | LangGraph, n8n, FastAPI | Window-clipped downtime interval union, duplicate duration evidence and human review |
| [Thermal Growth Review](examples/thermal-growth-review/README.md) | LangGraph, n8n, FastAPI | Free rod thermal growth, exact remaining gap and engineer review |
| [Sensor Linear Fit Review](examples/sensor-linear-fit-review/README.md) | LangGraph, n8n, FastAPI | Exact reference-to-reading OLS, residual evidence and human review |
| [Air Receiver Decay Review](examples/air-receiver-decay-review/README.md) | LangGraph, n8n, FastAPI | Absolute-pressure and temperature-corrected receiver inventory, human review |
| [Vibration Window Review](examples/vibration-window-review/README.md) | LangGraph, n8n, FastAPI | Signed velocity-window checks, total/centered RMS, DC distinction and human review |
| [Two Product Mix Review](examples/two-product-mix-review/README.md) | LangGraph, n8n, FastAPI | Integer product mix under shared capacities, contribution score and human review |
| [Spare Order Quantity Review](examples/spare-order-quantity-review/README.md) | LangGraph, n8n, FastAPI | Whole-pack single-period scenarios, exact expected cost, shortage risk and human review |
| [Gauge Repeatability Review](examples/gauge-repeatability-review/README.md) | LangGraph, n8n, FastAPI | Same-condition reading checks, exact sample variance, spread screening and human review |
| [Two Stage Flowshop Review](examples/two-stage-flowshop-review/README.md) | LangGraph, n8n, FastAPI | Bounded common-order flowshop search, precedence/resource timeline and planner review |
| [Pump Pressure Power Review](examples/pump-pressure-power-review/README.md) | LangGraph, n8n, FastAPI | Exact pressure-power conversion, measured electrical boundary and human review |
| [Defect Pareto Review](examples/defect-pareto-review/README.md) | LangGraph, n8n, FastAPI | Reconciled defect frequencies, cumulative coverage with whole tie groups and human review |
| [OEE Loss Review](examples/oee-loss-review/README.md) | LangGraph, n8n, FastAPI | Exact OEE factors, equivalent loss-time conservation and human review |
| [Shaft Fit Review](examples/shaft-fit-review/README.md) | LangGraph, n8n, FastAPI | Worst-case shaft/hole clearance intervals, drawing revision scope and human review |
| [Two Machine Balance Review](examples/two-machine-balance-review/README.md) | LangGraph, n8n, FastAPI | Exact two-machine load balancing, bounded search and planner review |
| [Cycle Time Outlier Review](examples/cycle-time-outlier-review/README.md) | LangGraph, n8n, FastAPI | Relative median/MAD screening, zero-scale handling and human review |
| [Two Lot Blend Review](examples/two-lot-blend-review/README.md) | LangGraph, n8n, FastAPI | Nominal solids mass balance, stock and weighing-step blockers, human review |
| [Coolant Flow Review](examples/coolant-flow-review/README.md) | LangGraph, n8n, FastAPI | Irregular flow integration, sampling gaps and human review |
| [Tank Volume Review](examples/tank-volume-review/README.md) | LangGraph, n8n, FastAPI | Capacity-table interpolation, height-error bounds and human review |
| [Resource Deadlock Review](examples/resource-deadlock-review/README.md) | LangGraph, n8n, FastAPI | 工装占用与等待快照 → 逐边等待环证据 → 调度审核 |
| [Supplier Workday Review](examples/supplier-workday-review/README.md) | LangGraph, n8n, FastAPI | Supplier lead-time dates using explicit plant workdays, overrides and coverage boundaries |
| [Warehouse Route Review](examples/warehouse-route-review/README.md) | LangGraph, n8n, FastAPI | Directed minimum-distance warehouse routes excluding closed aisles |
| [Single Bar Cut Review](examples/single-bar-cut-review/README.md) | LangGraph, n8n, FastAPI | Bounded single-bar cut selection with kerf, objective ties and remaining stock |
| [Operator Qualification Review](examples/operator-qualification-review/README.md) | LangGraph, n8n, FastAPI | Maximum-count one-to-one job/operator eligibility proposals and unmatched jobs |
| [Pressure Hysteresis Review](examples/pressure-hysteresis-review/README.md) | LangGraph, n8n, FastAPI | Pressure state replay with separate trigger/recovery thresholds and sampling-gap resets |
| [Inspection Sample Review](examples/inspection-sample-review/README.md) | LangGraph, n8n, FastAPI | Reproducible per-stratum inspection lists and quota shortages |
| [Event Sequence Review](examples/event-sequence-review/README.md) | LangGraph, n8n, FastAPI | Review declared sequence coverage, repeats and conflicting payloads |
| [FEFO Pick Review](examples/fefo-pick-review/README.md) | LangGraph, n8n, FastAPI | Propose eligible lot picks by expiry and report unfilled demand |
| [Maintenance Closure Review](examples/maintenance-closure-review/README.md) | LangGraph, n8n, FastAPI | Review mandatory close-out evidence, failed checks and missing records |
| [Material Kitting Review](examples/material-kitting-review/README.md) | LangGraph, n8n, FastAPI | Review complete assembly units, material bottlenecks and shortages |
| [Energy Charge Review](examples/energy-charge-review/README.md) | LangGraph, n8n, FastAPI | Review synthetic metered usage charges by tariff slot |
| [Dock Capacity Review](examples/dock-capacity-review/README.md) | LangGraph, n8n, FastAPI | Detect concurrent dock booking shortages and list their booking IDs |
| [Pallet Capacity Review](examples/pallet-capacity-review/README.md) | LangGraph, n8n, FastAPI | Estimate pallet demand by dispatch group and flag missing capacity |
| [First-Pass Yield Review](examples/first-pass-yield-review/README.md) | LangGraph, n8n, FastAPI | Audit pooled first-pass yield and missing line evidence |
| [Tool Life Review](examples/tool-life-review/README.md) | LangGraph, n8n, FastAPI | Review cycle counters and planned tool usage |
| [Changeover Clearance Review](examples/changeover-clearance-review/README.md) | LangGraph, n8n, FastAPI | Review material clearance and conflicting checkpoint evidence |
| [Gauge Calibration Review](examples/gauge-calibration-review/README.md) | LangGraph, n8n, FastAPI | Review gauge measurement intervals and missing points |
| [Rework Priority Review](examples/rework-priority-review/README.md) | LangGraph, n8n, FastAPI | Rank pending rework and surface missing evidence |
| [Package Label Review](examples/package-label-review/README.md) | LangGraph, n8n, FastAPI | Review scanned labels against packaging jobs |
| [Dispatch Shelf Life Review](examples/dispatch-shelf-life-review/README.md) | LangGraph, n8n, FastAPI | Review lot expiry at planned arrival |
| [Spare Issue Review](examples/spare-issue-review/README.md) | LangGraph, n8n, FastAPI | Review requested, issued and returned spare quantities with evidence |
| [Inspection Reconciliation Review](examples/inspection-reconciliation-review/README.md) | LangGraph, n8n, FastAPI | Compare planned and observed checks, preserve conflicts for human review |
| [Task Dependency Review](examples/task-dependency-review/README.md) | LangGraph, n8n, FastAPI, graphlib | Prerequisites, cycles, current blockers and human review |
| [Export Page Review](examples/export-page-review/README.md) | LangGraph, n8n, FastAPI | Cursor chains, duplicate records, terminal markers and human review |
| [Shift Coverage Review](examples/shift-coverage-review/README.md) | LangGraph, n8n, FastAPI | Merge handover evidence, flag gaps and review sources |
| [Lot Impact Review](examples/lot-impact-review/README.md) | LangGraph, n8n, FastAPI, bounded BFS | Directed lot lineage, candidate evidence paths, frontier limits and human review |
| [Attachment Intake Review](examples/attachment-intake-review/README.md) | LangGraph, n8n, FastAPI, PurePath | Attachment path/size/type declarations, scoped evidence and human review |
| [Cold Chain Excursion Review](examples/cold-chain-excursion-review/README.md) | LangGraph, n8n, FastAPI, Fraction | Temperature units, sampled exceptions, interval estimates and unknown gaps, human review |
| [Approval Expiry Review](examples/approval-expiry-review/README.md) | LangGraph, n8n, FastAPI | Approval scope, expiry, revocation and consumption evidence, human review |
| [Revision Conflict Review](examples/revision-conflict-review/README.md) | LangGraph, n8n, FastAPI | Proposal base revisions, stale changes, human review |
| [API Quota Review](examples/api-quota-review/README.md) | LangGraph, n8n, FastAPI, Fraction | Burst budget, configuration versions, bounded projection, human review |
| [Support Knowledge Review](examples/support-knowledge-review/README.md) | LangGraph, n8n, FastAPI, lexical retrieval | Scoped published passages, candidate citations, human review |
| [Object Retention Review](examples/object-retention-review/README.md) | LangGraph, n8n, FastAPI | Version identity, delete markers, retention evidence, human review |
| [Product Cache Review](examples/product-cache-review/README.md) | LangGraph, n8n, FastAPI | TTL, authoritative version and price evidence, human review |
| [Queue Backlog Review](examples/queue-backlog-review/README.md) | LangGraph, n8n, FastAPI | Ready/unacked balance, throughput evidence, human review |
| [Backup Recovery Review](examples/backup-recovery-review/README.md) | LangGraph, n8n, FastAPI | Recovery point, restore-drill evidence, human review |
| [Certificate Renewal Review](examples/certificate-renewal-review/README.md) | LangGraph, n8n, FastAPI, datetime | Certificate inventory expiry, deployment evidence, human review |
| [Alert Noise Review](examples/alert-noise-review/README.md) | LangGraph, n8n, FastAPI, Counter | Duplicate deliveries, conflict evidence, human review |
| [API Failure Triage](examples/api-failure-triage/README.md) | LangGraph, n8n, FastAPI | Failure evidence, uncertain outcomes, human review |
| [Network Access Review](examples/network-access-review/README.md) | LangGraph, n8n, FastAPI, ipaddress | Synthetic access policy checks, human review |
| [Invoice Three-Way Match](examples/invoice-three-way-match/README.md) | LangGraph, n8n, FastAPI, Decimal | Order/receipt/invoice reconciliation, human review |
| [Sensor Data Quality](examples/sensor-data-quality/README.md) | LangGraph, n8n, FastAPI | Freshness, range and unit checks, human review |
| [Return Evidence Review](examples/return-evidence-review/README.md) | LangGraph, n8n, FastAPI | Return evidence, quantity and date checks, human review |
| [Release Artifact Review](examples/release-artifact-review/README.md) | LangGraph, n8n, FastAPI, SHA-256 | Manifest/artifact comparison, integrity evidence, human review |
| [Shipment Delay Investigation](examples/shipment-delay/README.md) | LangGraph, n8n, FastAPI, datetime | Timezone-aware delay assessment, evidence review, human approval |
| [Supplier Quote Review Agent](examples/supplier-quote-review/README.md) | LangGraph, n8n, FastAPI, Decimal | Quote cost comparison, delivery checks, human review |
| [Inventory Discrepancy Agent](examples/inventory-discrepancy/README.md) | LangGraph, n8n, FastAPI, Ollama | Stock/count investigation, exact difference tool, human review |
| [Maintenance Ticket Triage](examples/maintenance-triage/README.md) | LangGraph, n8n HTTP workflow, local Ollama Qwen3 | Real model: 3 tools, 3 rounds; 8 control tests; human review |
| [Travel Document Triage](examples/travel-triage/README.md) | Python, optional local Ollama tools | Rule prototype: 16 tests + 12 synthetic cases; real model unverified |

## 从零到一学大模型

**零基础中文教学 · 365个学习单元 · 从认识模型到交付行业应用。**

[课程发布页](llm-zero-to-one/README.md) · [365个单元计划](llm-zero-to-one/PLAN-365.md) · [资料与许可](llm-zero-to-one/SOURCES.md) · [角色消息结构](llm-zero-to-one/lessons/day-068.md)

从Python与接口基础进入RAG、Agent、微调、推理优化和可靠性；每天配讲解、练习与交付要求。参考Datawhale与Maxime Labonne开源课程，独立编排原创案例。计划与已发布正文分别列出；正文已发布Day001–065及Day068，共66单元。

## 基建知识库

[每日基建拆解](knowledge-base/README.md)（已发布77篇：01–76及79讲）：业务问题、原理、最小示例、验证与选型。首篇：[幂等、事务与重试](knowledge-base/01-idempotency.md)。

项目基建评估使用[选型清单](docs/infrastructure-checklist.md)，覆盖模型、数据、检索、队列、工具、部署、观测、安全与恢复；按需采用。

基建延伸 · [含水率口径与干物质守恒](knowledge-base/79-moisture-bases-and-dry-solids.md) · [业务日历与覆盖边界](knowledge-base/49-business-calendars-and-coverage-boundaries.md)

## Run the first Skill

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.lock
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m uvicorn industry_lab.api:app_factory --factory --host 127.0.0.1 --port 8091
```

API docs: http://127.0.0.1:8091/docs. Local demonstration only: authentication and network hardening must precede exposure to other users. Approval records never publish business content.

## Engineering approach

n8n handles business triggers and integration. Dify handles editable workflows and knowledge. LangChain/LangGraph handles model tools and durable Agent state where needed. RAG requires source attribution, retrieval evaluation and insufficient-evidence handling. Each case chooses its orchestration owner; all technologies are not forced into every example.

Daily work finishes a runnable increment and continues unfinished integrations before opening another case. Status levels: implemented → offline verified → model verified → platform verified → production operated. Templates alone do not count as platform verification.

Next: real n8n execution, Dify knowledge integration, then real-model verification of the travel-document triage prototype. No real customer records or credentials are included.

[Architecture](docs/architecture.md) · [Verification](docs/verification.md) · [JOJO](https://github.com/ZHF33)

## License and policies

Original repository code and documentation are available under [MIT](LICENSE). External dependencies, model weights and service terms retain their own licenses; MIT does not grant rights to third-party trademarks or private data.

[Contributing](CONTRIBUTING.md) · [Security policy](SECURITY.md)
