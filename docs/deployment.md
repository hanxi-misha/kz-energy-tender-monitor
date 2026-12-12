# 部署说明

## 环境

| 环境 | 用途 | 方式 |
| --- | --- | --- |
| 本地 | 改规则、离线测试 | `python collector/radar.py --fixtures collector/tests/fixtures` |
| GitHub Actions | 每日实时采集 | `.github/workflows/radar.yml`，也可在 Actions 页手动运行 |
| 预览 | 给自己看 | Claude 预览链接（快照，不自动更新） |
| 生产 | 正式站点 | Cloudflare Pages 项目 `kz-energy-tender-monitor`，连接本仓库 `main`，无构建命令，输出目录 `site`；网址 https://tender.glintessel.com（备用 https://kz-energy-tender-monitor.pages.dev） |

### 客户站点（每家客户一个）

| 设置 | 值 |
| --- | --- |
| Cloudflare Pages 项目 | 连接本仓库 `main`，每家客户一个项目 |
| 构建命令 | `python3 tools/build_sites.py --tenant <客户 id>` |
| 输出目录 | `dist/<客户 id>` |
| 自定义域名 | `tenants/<客户 id>.json` 的 `site_url` |
| 登录 | Cloudflare Zero Trust → Access → 应用，覆盖自定义域名和 `*.pages.dev`，策略只允许该客户的邮箱（一次性验证码登录）；邮箱只记在 Cloudflare，不写进仓库 |

已上线（2026-12-12，暂不登录，小范围测试）：

| 客户 | Pages 项目 | 网址 |
| --- | --- | --- |
| client-logging（测井） | kz-tender-logging | https://logging.glintessel.com |
| client-grid（储能与电网自动化） | kz-tender-grid | https://grid.glintessel.com |

每次 `main` 有新提交，三个 Pages 项目各自重新构建（免费版一次只构建一个，依次完成，全部更新约需几分钟）。

新增客户：写 `tenants/<id>.json` → 本地 `python tools/build_sites.py --tenant <id>` 检查 → 推送 → 按上表建 Pages 项目和 Access 应用 → 用客户邮箱试登录。

## 自动更新链路

GitHub Actions 每天提交新的 `site/radar.json` → Cloudflare Pages 检测到 `main` 有新提交 → 自动重新部署。无需手动操作。

- Cloudflare 账户里的 GitHub 应用（Cloudflare Workers and Pages）只授权了本仓库和 hanxi-space。
- 子域名 tender.glintessel.com 是 Cloudflare 自动加的 CNAME（代理开启），指向 kz-energy-tender-monitor.pages.dev。证书由 Cloudflare 自动签发和续期。

## 访问限制

2026-12-06 验证：GitHub 的美国服务器可以正常访问 zakup.gov.kz、korem.kz 和 gov.kz。如果以后被拦截（radar.json 的 `errors` 出现连接失败），改在哈萨克斯坦境内的电脑或服务器上运行采集器，再推送结果。

## 发布检查

离线测试通过；Actions 运行成功；radar.json 的 `errors` 为空。回滚见 [product/release-plan.md](../product/release-plan.md)。
