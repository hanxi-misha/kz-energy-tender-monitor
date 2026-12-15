# 哈萨克斯坦能源投标监控平台（Kazakhstan Energy Tender Monitor）

帮助来哈萨克斯坦投资的企业和哈方项目业主发现能源项目机会、对接投资方与总包商。先做燃气发电板块，之后扩展到油气田开发、传统发电和新能源。

目前有三个行业：**燃机发电**（项目跟踪与撮合）、**石油测井**（2026-12-08 起）和**储能与电网自动化**（2026-12-12 起）。全行业站点顶部可切换；给客户的站点只含该客户的行业（见下文“行业与客户”）。

本仓库按 [HPT 项目模板](https://github.com/hanxi-misha/HPT) 管理：产品方向见 [product/](product/README.md)，决策与架构见 [docs/](docs/README.md)，AI 协作规则见 [AGENTS.md](AGENTS.md)。项目卡片和待办同步在个人平台 Hanxi Space。

在线地址：**https://tender.glintessel.com**（每天自动更新）

## 代码与数据

```
product/  docs/  research/  design/  prompt/   HPT 管理文档
site/                 静态站点（部署这个文件夹）
  index.html          三语界面：概览 / 项目库 / 撮合机会 / 存量电厂 / 企业库 / 招标雷达
  radar.json          采集器输出，站点启动时读取
collector/
  radar.py            采集器（只用 Python 标准库，3.9+）
  config.json         关键词、打分规则、数据源开关
  targets.json        项目/电厂别名 → 自动关联
  tests/              离线测试与真实样本（2026-12-05 采集）
.github/workflows/radar.yml   每日定时运行并提交 radar.json
```

## 交接

负责人回国期间改用 ChatGPT 维护，接手前先读 [docs/handover.md](docs/handover.md)（现状、数据来源、待办、规范）。

## 行业与客户

- **新增行业**：加 `collector/sectors/<id>.json`（采集规则、分类、RSS、三语名称）和 `site/sec/<key>.js`（手工整理的信号、来源、界面文字），再加测试样本。不改采集器和页面代码。
- **新增客户**：加 `tenants/<id>.json`（可见行业、子域名），按 [docs/deployment.md](docs/deployment.md) 建 Pages 项目和登录。
- **本地生成客户站点**：`python tools/build_sites.py --tenant client-grid`，结果在 `dist/client-grid/`。

## 数据源

| 平台 | 方式 | 覆盖 |
|---|---|---|
| zakup.gov.kz | 公开 JSON 接口 `/api/core/api/public/announcements/?q=…`，无需登录 | 国家采购（ЭГЗ）、萨姆鲁克-卡泽纳集团、Mitwork、准国企（ЕПЗ） |
| korem.kz | 新闻列表页 | 灵活电源 / 可再生能源拍卖公告与结果 |
| gov.kz | 新闻列表页（服务端渲染） | 能源部及各州政府新闻，州列表在 config.json |

旧的 goszakup.gov.kz 已跳转到 zakup.gov.kz（统一采购平台），所以不再需要单独的 goszakup Token 或 zakup.sk.kz 采集。

## 运行

```bash
python collector/radar.py                         # 实时采集，写 site/radar.json
python collector/radar.py --days 30               # 只看最近 30 天
python collector/radar.py --only zakup            # 只跑一个源
python collector/radar.py --fixtures collector/tests/fixtures   # 离线样本
python -m unittest discover -s collector/tests    # 测试
```

## 怎么判断"相关"

1. 关键词打分（config.json → `terms.strong`），例如 парогазов +4、ГТЭС +4、маневренн… генерац +5。
2. ПГУ/ГТУ 有歧义（也是卡车零件缩写），必须和"电站 / MW / ТЭЦ / 能源企业"一起出现才计分。
3. 负面词直接扣分：Камаз、пиломатериал、бензиновый генератор 等。
4. 招标方是能源企业 +2；金额 ≥ 10 亿坚戈 +2。
5. 命中 targets.json 的别名 → 关联到项目/电厂，+2。
6. 总分 ≥ `min_score`（默认 3）或已关联项目，才写入 radar.json。

新增项目时，在 targets.json 里加一行别名（俄文为主），以后的公告就会自动挂上。

## 部署

**静态站点**：Cloudflare Pages 或 Vercel，构建命令留空，输出目录 `site`，绑定子域名（在域名后台加一条 CNAME 指向平台给的地址）。

**定时采集，两种方式任选：**

- **GitHub Actions**（仓库里已配好）：每天 06:17（哈萨克斯坦时间）运行，更新 `site/radar.json` 并推送，Pages 自动重新部署。
  ⚠️ 哈萨克斯坦政府网站可能限制境外 IP。先在 Actions 页面手动触发一次（Run workflow），看 radar.json 的 `errors` 字段是否为空。
- **哈萨克斯坦境内的服务器或你自己的电脑**：cron（Linux/Mac）或"任务计划程序"（Windows）每天运行一次 `python collector/radar.py`，再 `git push`。若 GitHub Actions 被拦，就用这个。

## 下一步可以加的

- AI 二次判断：对得分接近阈值的条目，调用大模型判断是否与燃机发电相关，并生成中文摘要。
- 推送：新出现的"建设/EPC"类条目通过邮件或 Telegram 通知。
- 公告详情：抓取标书文件清单与截止时间更新。
