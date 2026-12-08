# 测井市场信息来源登记

目的：记录石油测井板块用到的每个信息来源、获取方式和核实日期，供站点「信息来源」页和后续扩展使用。

## 当前结论

- 测井招标的两大公开来源是 zakup.gov.kz（国家采购 + Samruk-Kazyna 集团，含 KMG 子公司和 QazaqGaz）和 tizilim.gov.kz（私营地下资源使用者）。两者都已自动采集。
- 2026-12-08 首次实时采集：近 400 天测井相关公告 270 条（合并重复后），其中 tizilim 228 条、zakup 42 条，涉及 90 家采购方。
- TCO、NCOC、KPO 三大作业者不在公开平台发标，需要在各自供应商系统注册。
- 已排除：铀矿（Казатомпром 系、Волковгеология）、固体矿产（Казахмыс、Алтыналмас 等）、找水和地震解释类采购。用户如果也做铀矿测井，可单独加一个行业。

## 来源表

| 来源 | 内容 | 获取方式 | 核实日期 |
| --- | --- | --- | --- |
| [zakup.gov.kz](https://zakup.gov.kz/) | 国家采购、Samruk-Kazyna 集团招标 | 公开接口，自动采集 | 2026-12-08 |
| [tizilim.gov.kz](https://public.tizilim.gov.kz/) | 私营地下资源使用者招标（2025-07-01 起） | 公开接口 `api.tizilim.gov.kz/api/public/tenders?search=`，自动采集；投标需电子签名注册 | 2026-12-08 |
| [能源部](https://www.gov.kz/memleket/entities/energo?lang=ru) | 政策、区块拍卖、本国含量 | gov.kz 新闻，自动采集 | 2026-12-08 |
| [地下资源法典](https://adilet.zan.kz/rus/docs/K1700000125) | 采购与本国含量的法律依据 | 人工跟踪 | 2026-12-08 |
| [tizilim 法规页](https://public.tizilim.gov.kz/pages/laws) | 地下资源使用者采购规则 | 人工跟踪 | 2026-12-08 |
| [e-qazyna.kz](https://e-qazyna.kz) | 区块电子拍卖（未来勘探需求） | 人工跟踪 | 2026-12-08 |
| [TCO SEOI](https://seoi.tengizchevroil.com/) 与[2026 采购计划](https://www.tengizchevroil.com/docs/default-source/tcodocuments/kazakhstani-content-page/tco-contracting-and-procurement-plan-2026.xlsx?sfvrsn=f649cd5c_1) | TCO 供应商登记与年度计划 | 需注册 | 2026-12-08 |
| [KPO 供应商注册](https://www.kpo.kz/en/suppliers/registration-in-the-kpo-database-for-potential-suppliers) | KPO 供应商数据库 | 需注册 | 2026-12-08 |
| [NCOC](https://www.ncoc.kz/) | 卡沙甘作业者 | 供应商入口页面待核实 | 2026-12-08 |
| [KIOGE](https://kioge.kz/)、[Atyrau Oil & Gas](https://oil-gas.kz/)、[KAZENERGY](https://kazenergy.com/) | 展会与协会 | 人工跟踪 | 2026-12-08 |

## 未接入、待评估

- tizilim 中标结果和报价家数（`offers_count` 字段存在，结果是否公开待确认）。
- 各作业者的年度采购计划（tizilim 首页显示「计划条目」数，公开接口未找到）。
