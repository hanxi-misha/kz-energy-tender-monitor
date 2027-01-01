# HPT 模板使用反馈

记录 HPT 模板在本项目实际使用中的问题和改进建议。每月复盘一次：把新的反馈追加到下表，整理出要改模板的建议，经项目负责人确认后再改 HPT 仓库。已处理的条目标明结果，不删除。

## 反馈记录

| 日期 | 模块 | 实际情况 | 建议 | 状态 |
| --- | --- | --- | --- | --- |
| 2026-12-06 | `src/`、`api/` 目录 | 本项目代码自然分成 `site/`（静态站点）和 `collector/`（采集器），没有服务端接口，硬塞进 `src/` 反而难找 | 模板允许在 `src/README.md` 写"代码目录映射表"，不强制代码放在 `src/` | 待确认 |
| 2026-12-06 | `LICENSE` 必需 | 面向客户的商业项目不一定开源，完整性检查却强制要求 LICENSE | 改为"必须写明许可状态"：开源放 LICENSE，不开源在 README 写明 | 待确认 |
| 2026-12-06 | `design/mascot.md`、`illustration.md`、`prompt/image.md` | 数据监控类项目用不到吉祥物和插画 | 标成可选模块，未使用时只需一行说明 | 待确认 |
| 2026-12-06 | AGENTS.md 与 README 的角色分工 | 只写了 ChatGPT 与 Codex；本项目实际主要用 Claude（含定时任务、预览页面、表格） | 角色写成"研究与方案助手 / 实施代理 / 人类负责人"，具体工具在项目里填 | 待确认 |
| 2026-12-06 | 研究规范 | 本项目的核心是数据来源与核实日期，模板 `research/` 只有用户和竞品 | 增加"数据来源登记"模板（来源、获取方式、核实日期、可信度） | 待确认 |
| 2026-12-06 | 自动化运行 | 定时采集、定时复盘这类长期运行的任务在模板里没有固定位置 | 增加 `docs/operations.md`：列出所有定时任务、运行地点、失败时怎么处理 | 待确认 |
| 2026-12-08 | 多行业 | 本项目从燃机扩到测井，`product/` 的愿景、路线图默认只有一条产品线 | 模板说明多行业时按行业分节，或每个行业一个子目录 | 待确认 |
| 2026-12-06 | 管理入口 | 项目同时在 Hanxi Space、项目管理表和仓库里出现，哪个为准没有约定 | README 增加"管理入口"段，写明以仓库 `product/` 为准 | 本项目已采用，待推广到模板 |
| 2027-01-01 | 文档同步（`product/`、各目录 README、`research/`） | 功能提交时只顺手更新 `backlog.md`、`CHANGELOG.md`、`decisions.md`；其余文件过期：`milestones.md` 的 v0.3 仍写"计划中"，但站点 2026-12-06 已上线（9197e4c、backlog"已完成"）；`roadmap.md`、`vision.md` 没有 2026-12-12 新增的储能与电网自动化行业（3421f73）；`deploy/README.md` 仍写"计划用 Cloudflare Pages"；`scripts/README.md`、`src/README.md` 没列 2026-12-12 新增的 `tools/`、`tenants/`（4ac2083）；`research/references.md` 仍写 tizilim"尚未接入"（2026-12-08 已接入，5420f40），Caspy、zakup.sk.kz 未登记 | 在完成定义或 PR 模板里加"同步清单"：新增来源→来源登记；新增目录或脚本→目录 README；里程碑达成→`milestones.md`；新增产品线→`roadmap.md`、`vision.md` | 待确认 |
| 2027-01-01 | 交接文档 | 2026-12-15 负责人换用 ChatGPT 维护，新建 `docs/handover.md`（现状、自动运行、待办、规范、已知坑、接手方看不到的资料，3d52f3f）；模板没有这类文件，`docs/README.md` 只能在表格外补一行 | 增加 `docs/handover.md` 模板，换人或换 AI 工具时填写 | 待确认 |
| 2027-01-01 | Issue / PR 流程 | `CONTRIBUTING.md` 要求 Issue→功能分支→PR；实际 0 个 PR，所有提交直推 `main`；唯一的 Issue #1（2026-12-12）已由 be1ac90 修复，但一直未关闭 | 为"一人 + AI"项目提供轻量流程：允许直推 `main`，但修复提交写 `Closes #N`，复盘时检查未关闭的 Issue | 待确认 |
| 2027-01-01 | 自动提交 | 2026-12-15 之后 `main` 上只有自动提交（`radar: YYYY-MM-DD`、`chore(i18n): 补译招标标题…`），`radar:` 不符合 Conventional Commits，复盘时需手动过滤 | Commit 规范里约定自动提交的固定前缀（如 `chore(data):`），并说明复盘时如何排除 | 待确认 |

## 复盘记录

### 2026-12-06（首次引入）

- 引入方式：复制 HPT 全部目录，产品、文档、研究、设计按本项目改写；用不到的文件保留原文并在开头注明。
- 结论：产品与决策部分直接可用；目录结构和角色分工需要更灵活。

### 2027-01-01（月度复盘）

- 复盘范围：本仓库 2026-12-06 至 2027-01-01 的提交、`product/`、`docs/`、`research/`、`design/`、`prompt/`、`CHANGELOG.md`。本次无法访问 HPT 仓库（会话未获授权），没有核对模板当前内容，也没有查找账号下其他使用 HPT 的仓库。
- 本月概况：12-06 至 12-15 是集中开发期（测井、储能与电网自动化行业，多客户站点，Caspy、zakup.sk.kz 来源）；12-15 交接后只有采集（`radar:`）和标题补译（`chore(i18n)`）两类自动提交，无人工开发提交。
- 持续更新的模板文件：`CHANGELOG.md`（14 次提交）、`docs/decisions.md`（9 次，ADR-006 至 ADR-012）、`product/backlog.md`（7 次）、`README.md`（7 次）、`docs/api.md`、`docs/deployment.md`（各 4 次）。决策记录和更新日志是用得最好的部分。
- 引入后再没改过的文件：`AGENTS.md`、`CONTRIBUTING.md`、`product/vision.md`、`product/milestones.md`、`product/README.md`、`research/users.md`、`research/competitors.md`（仍是"尚未调研"）、`design/` 全部、`prompt/` 全部、`docs/meeting-template.md`、`docs/task-template.md`、各目录 README（均只有 4386cc4 一次提交）。其中内容已过期的见反馈表 2027-01-01 第一行。
- 仍是模板原文：`design/mascot.md`、`design/illustration.md`、`prompt/chatgpt.md`、`prompt/codex.md`、`prompt/image.md`、`prompt/workflow.md`、`docs/meeting-template.md`、`docs/task-template.md`（开头已注明沿用原文）。12-15 起实际改用 ChatGPT 维护，但交接时用的是新写的 `docs/handover.md`，没有用 `prompt/chatgpt.md`。
- 项目自己新增、模板没有的：`docs/handover.md`、`docs/hpt-feedback.md`、`research/well-logging-sources.md`、`tenants/`（客户配置）、`tools/build_sites.py`、`.github/workflows/radar.yml`；`research/references.md` 已改写成"数据来源登记"表。
- 上次"待确认"条目复核：
  - `src/`、`api/` 目录：仍成立。`src/README.md` 的映射表在用，但没跟上新增的 `tools/`、`tenants/`。
  - LICENSE：仍成立。本项目已在 `template-check.yml` 里取消强制，引入以来 48 次检查全部通过，仓库仍无 LICENSE。
  - 吉祥物、插画、图像提示词：仍成立，本月无改动。
  - 角色分工：仍成立，且更明显：负责人 12-15 从 Claude 换到 ChatGPT，`AGENTS.md` 没改，角色变化只写在 `README.md` 和 `docs/handover.md`。
  - 数据来源登记：本项目已自行采用（`research/references.md`、`research/well-logging-sources.md`），但登记表没跟上 12-08 以后接入的来源，说明还需要"何时更新"的规则。
  - 自动化运行：仍成立。实际由 `docs/handover.md` 第 4 节的表格承担；该表写明标题翻译依赖 Claude 定时任务，可能停止，但 `chore(i18n)` 提交一直持续到 12-31，表格与实际不一致时没有固定位置更新。
  - 多行业：仍成立并扩大为"多行业 + 多客户"（ADR-009，`tenants/`）；`roadmap.md` 按行业分节，但只写了燃机和测井，缺储能。
  - 管理入口：本项目已采用。交接说明写明 ChatGPT 访问不到 Hanxi Space，进度改记仓库（`docs/handover.md` 第 9 节），进一步说明"以仓库为准"是对的。
- 顺带发现（不属于模板问题，记在这里供负责人参考）：本月采集每轮都有 `zaksk: HTTP 418` 报错，`zakup.gov.kz` 也有间歇超时（12-19、12-22、2027-01-01），v0.3 的"连续一周无采集报错"门槛本月一直未满足。

