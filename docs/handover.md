# 交接说明：哈萨克斯坦能源投标监控平台

- 目的：负责人回国期间改用 ChatGPT 继续开发和维护本项目。本文写明项目现状、数据来源情况、待办事项和工作规范，接手的人（或 AI）读完即可开始工作。
- 日期：2026-12-15
- 交接人：Claude（2026-12-04 起负责开发）
- 必读：仓库根目录 `AGENTS.md`（协作规则和本项目约束），本文第 6 节是摘要。

## 1. 项目是什么

负责人是中间人：帮外国投资者在哈萨克斯坦找能源项目，帮哈方业主对接投资者和 EPC 总包。平台每天自动采集哈萨克斯坦公开采购平台上的能源类招标，按行业筛选、归类，在网站上用中、俄、英三种语言展示，中文界面同时显示标题的中文翻译。

目前有三个行业：

| 行业 id | 网站代号 | 内容 | 条目数（2026-12-15） |
| --- | --- | --- | --- |
| `gas_turbine` | gas | 燃机发电：项目库、电厂、企业、撮合，加招标雷达 | 21 |
| `well_logging` | log | 石油测井：招标、客户、信息来源 | 261 |
| `storage_grid` | grid | 储能与配储项目、EMS/SCADA/调度、变电站自动化、继电保护、电能计量 | 165 |

## 2. 网站与部署

| 网址 | 给谁 | 行业 | Cloudflare Pages 项目 | 构建方式 |
| --- | --- | --- | --- | --- |
| https://tender.glintessel.com | 负责人自己（全行业） | 全部 | kz-energy-tender-monitor | 直接发布 `site/` 目录 |
| https://logging.glintessel.com | 测井测试单位 | 测井 | kz-tender-logging | `python3 tools/build_sites.py --tenant client-logging`，输出 `dist/client-logging` |
| https://grid.glintessel.com | 储能/电网自动化单位 | 储能与电网自动化 | kz-tender-grid | `python3 tools/build_sites.py --tenant client-grid`，输出 `dist/client-grid` |

- 三个 Pages 项目都连接 GitHub 仓库 `hanxi-misha/kz-energy-tender-monitor` 的 `main` 分支，每次提交自动重新构建。
- 目前**都不需要登录**（负责人决定小范围测试）。以后要加登录：Cloudflare Zero Trust → Access，按客户邮箱限制，见 `docs/deployment.md`。
- 客户站点里只放该客户的行业：数据、RSS、中文译文、页面文字都按行业拆开，构建时不复制其他行业的文件。`collector/tests/test_build.py` 检查这一点，改动后必须通过。
- 在中国大陆访问时请用 glintessel.com 的网址，`*.pages.dev` 常打不开。

## 3. 代码结构

```text
collector/
  radar.py              采集器（只用 Python 标准库）：抓取各来源 → 按行业规则打分 → 去重合并 → 输出
  config.json           公共来源配置（各平台地址、页数、开关）
  sectors/<id>.json     行业规则：检索词、关键词权重、排除词、必须出现的词、分类
  targets.json          燃机行业的项目和电厂，用来把公告关联到项目
  untranslated.py       列出还没有中文翻译的标题
  tests/                离线测试和样本数据（fixtures）
tenants/<id>.json       客户：可见行业、网址
tools/build_sites.py    按客户生成站点
site/
  index.html            网站外壳（三语界面、招标雷达、分页、筛选、排序）
  sec/<key>.js          各行业手工整理的内容（燃机项目库、信号、信息来源）和该行业的界面文字
  data/<行业>.json       采集结果，每个行业一个文件
  feeds/<行业>.xml       RSS
  i18n/titles_zh.json   标题中文翻译（原文 → 中文）
  radar.json            全部行业合并，只给全行业站点用
.github/workflows/radar.yml  每天采集并提交结果
docs/  product/  research/   文档；product/ 下的待办和路线图为准
```

**打分规则要点**（`Rules` 类）：标题和采购方命中关键词得分，命中排除词扣分，达到行业的 `min_score` 且标题含 `require` 中的词才收录；同一条公告同时符合几个行业时，归到得分最高的行业。`require_with_org` 用于“只有采购方是某类企业时才算”的词（例如蓄电池只收电网和电厂采购的）。

## 4. 自动运行

| 什么 | 在哪里 | 时间（阿拉木图） | 说明 |
| --- | --- | --- | --- |
| 采集 | GitHub Actions（`radar.yml`） | 每天 06:17 前后，另由下一行任务每天两次触发 | 先跑离线测试，再采集，提交 `site/radar.json`、`site/data`、`site/feeds` |
| 采集 + 标题翻译 | Claude 定时任务 | 每天 07:13 和 23:13 | 触发上面的采集、等结束、把新标题译成中文写入 `site/i18n/titles_zh.json` 并提交 |
| 网站发布 | Cloudflare Pages | 每次提交后几分钟 | 三个项目依次构建 |

- **注意**：标题翻译依赖 Claude 定时任务。负责人在中国大陆期间不能使用 Claude，这个任务可能无人维护或停止。网站在没有译文时会显示原文，功能不受影响。接手方式见第 5 节第 6 条。
- 采集失败时 GitHub 会给仓库主人发邮件。
- 保护机制：某个来源整轮失败时，沿用上一轮该来源的条目，并在 `errors` 里注明（防止临时断网导致条目骤减）；标记 `accumulate` 的来源每轮都保留往期条目（这类来源只能按页读取最新公告）。

## 5. 待办事项（按优先级）

### 1）境内服务器 + 启用 zakup.sk.kz（最重要）

- **背景**：Samruk-Kazyna 集团（KEGOC、Samruk-Energy、各油田公司等）的公告，统一平台 zakup.gov.kz 上**最新只到 2026-11-24**（整个平台如此，不是关键词问题；系统 2 Mitwork 停在 11-05）。集团此后只在自有平台 zakup.sk.kz 发布。测井和储能都受影响，例如勘探井 ГТИ 和气测录井、KEGOC 蓄电池、各油田 SCADA 维护。
- **现状**：采集代码已写好（`src_zaksk`，读首页的公开公告列表，POST 一个空 JSON `{}` 到 `/eprocsearch/api/external/4dv3rts/filter?size=100&page=N&sort=lastModifiedDate,desc`，不登录），离线测试已覆盖。但 GitHub 的美国服务器访问超时，哈萨克斯坦境内浏览器能正常打开，所以 `config.json` 里 `zaksk.enabled` 为 `false`。见 `docs/decisions.md` ADR-010。
- **步骤**：
  1. 负责人在哈萨克斯坦的云服务商（如 ps.kz、hoster.kz）租最小的 Ubuntu 服务器（1 核 1 GB 即可）。注册和付款由负责人完成。
  2. 在 GitHub 仓库 Settings → Actions → Runners → New self-hosted runner，按页面给的命令在服务器上安装；加标签 `kz`。
  3. 把 `radar.yml` 的 `runs-on` 改为 `[self-hosted, kz]`（整次采集都在境内跑最简单），服务器上需要 Python 3.10+ 和 git。
  4. 把 `zaksk.enabled` 改为 `true`，手动触发一次（`gh workflow run radar.yml`），看日志里 `zaksk: N raw` 不为 0，再检查三个行业是否出现 2026-11-24 之后的 Samruk 公告。
  5. 列表里没有采购方名称；同一公告在 zakup.gov.kz 也有时会自动合并并保留采购方（`dedupe`）。

### 2）仓库改为私有

负责人操作：GitHub 仓库 Settings 最底部 Danger Zone → Change visibility → Private。不影响 Actions 和 Cloudflare 发布；私有仓库每月免费 2000 分钟，目前用量约 300–400 分钟（如果改到自托管 runner，就不占这部分额度）。

### 3）补充储能板块的来源

- **KEGOC 官网采购栏目** `https://www.kegoc.kz/ru/procurement/list/`：有“功率调节服务”采购（10–240 MW），储能今后可参与，目前未采集。
- **МЭКС 国家项目平台** `meks.zakup.sk.kz`：变电站改造等（需和 zakup.sk.kz 一样在境内运行）。
- **私营电子平台** EurasianTech-Tender 等：例如华电光储项目咨询。先确认是否有不登录的公开列表。
- 原则：读原始平台，不用商业聚合网站（Smart Tender、MyTender、Tendercom、TenderPlus），不登录、不破解验证码、低频读取。

### 4）和两家测试单位确认收录范围

- 储能单位：小型太阳能电站（几十 kW，学校、林场）要不要；要不要设金额下限；直流电源/UPS、充电桩两个相邻类别要不要保留。
- 测井单位：确认改用 https://logging.glintessel.com （原来用的全行业站点能看到其他行业）。

### 5）加登录（按需要）

Cloudflare Access，覆盖自定义域名和 `*.pages.dev`，只允许客户邮箱；邮箱只存在 Cloudflare，不写进仓库。

### 6）标题翻译接手

运行 `python collector/untranslated.py --json` 得到未翻译标题列表，翻译后写入 `site/i18n/titles_zh.json`（键是俄文原标题，值是中文），只改这个文件，提交信息格式 `chore(i18n): 补译招标标题 YYYY-MM-DD（N 条）`。术语约定：РЗА 继电保护与自动装置，ПА 安全稳定控制，АСКУЭ 电能计量自动化系统，АСТУЭ 技术计量，ТМ/телемеханика 远动，СДТУ 调度与技术控制系统，АСДУ 调度自动化系统，ПС 变电站，ЗРУ/ОРУ 户内/户外配电装置，КРУ 开关柜，КТП 箱式变电站，ВЛ 架空线，ГИС 测井，ГТИ 录井，ПГИ 生产测井。缩写原样保留在括号里，方便对照。

### 7）其他候选（`product/backlog.md`）

e-qazyna 区块拍卖自动采集、地下资源法修订提醒、TCO 年度计划解析、测井中标结果和竞争对手、油气田板块、标书制作模块（需独立的带后台应用，按客户开启，先明确客户、预算和数据存放地）。

## 6. 工作规范（摘自 AGENTS.md）

- **数据必须可核实**：每条事实附来源链接；找不到来源的不写或写“未公开”；不编造金额、容量、日期、参与方。推断（撮合标签、阶段判断）要标明“需核实”。
- **采集器只用 Python 标准库。** 改 `config.json`、`sectors/*.json` 或 `targets.json` 后：先跑离线测试，再用当前的 `site/data/*.json` 预演（下面的脚本），确认现有条目没有意外换行业或被丢掉。
- **不绕过网站限制**：不登录采购平台、不破解验证码、不高频抓取。
- **不提交** `collector/radar.sqlite`、密钥、个人联系方式（客户邮箱只放在 Cloudflare）。
- **三语一致**：界面文字改动时中、俄、英一起改。行业专属文字放在 `site/sec/<key>.js` 的 `i18n` 里，不要写进 `index.html`。
- **提交规范**：Conventional Commits，中文标题，例如 `feat(collector): …`、`fix(site): …`、`docs: …`。一次提交一个意图。
- 代码或行为变化时同步更新 `CHANGELOG.md`；重要取舍记到 `docs/decisions.md`（ADR，目前到 ADR-011）。

## 7. 常用操作

```bash
# 离线测试（必须全部通过；采集前 Actions 也会跑）
python -m unittest discover -s collector/tests

# 用当前线上数据预演规则改动：看有没有条目换行业或被丢掉
cd collector && python - <<'EOF'
import json, radar
cfg = radar.load_config(); tg = json.load(open("targets.json"))
R = [radar.Rules(cfg, tg, n) for n in cfg["sectors"]]
items = [i for s in cfg["sectors"] for i in json.load(open(f"../site/data/{s}.json"))["items"]]
for it in items:
    best = None
    for r in R:
        s, _ = r.score(it)
        if r.link(it): s += 2
        if r.passes(it, s) and (best is None or s > best[1]): best = (r.sector, s)
    if not best or best[0] != it["sector"]:
        print(it["sector"], "->", best and best[0], "|", it["title"][:80])
EOF

# 本地生成客户站点并检查
python tools/build_sites.py --all

# 手动触发一次线上采集
gh workflow run radar.yml
```

- **新增行业**：加 `collector/sectors/<id>.json`（含 `site_key`、三语 `labels`、`feed`、`min_score`、`queries`、`terms`、`categories`）和 `site/sec/<key>.js`（信号、来源、界面文字），在 `site/index.html` 加一行 `<script src="sec/<key>.js"></script>`，补测试样本。
- **新增客户**：加 `tenants/<id>.json`，在 Cloudflare 新建 Pages 项目（构建命令和输出目录见第 2 节），加自定义域名。

## 8. 已知的坑

- **СЭС** 在哈萨克斯坦也是卫生防疫站的缩写：只在后接功率、数字、屋顶或成套时算太阳能电站。
- **Caspy Tender（ccx.kz）** 请求必须带 `lang=ru`，否则返回英文字段名，解析结果为 0。该列表没有单条公告页，链接指向采购方在公开列表中的公告。
- **“счетчик”** 只认电能表；流量计、水表、气表、热表要排除。
- **蓄电池** 只收电网公司、电厂采购的；汽车启动电瓶、通信电池排除。
- **tizilim** 偶尔域名解析失败，有沿用上一轮的保护；连续多轮失败再处理。
- 采集结束推送时若与其他提交冲突，工作流会自动同步后重试（2026-12-15 修复）。
- zakup.gov.kz 的 Samruk-Kazyna、Mitwork 数据停更是平台问题，见第 5 节第 1 条。

## 9. 负责人在 Claude 侧的资料（接手方看不到）

项目进度和工作日志此前记在负责人的个人平台 Hanxi Space（Claude 工件）和一张 Sheets 管理表里，ChatGPT 访问不到。交接后请把进度直接记在仓库里：`CHANGELOG.md`、`product/backlog.md`，必要时新建 `docs/worklog.md` 按日期记录。
