# 部署说明

## 环境

| 环境 | 用途 | 方式 |
| --- | --- | --- |
| 本地 | 改规则、离线测试 | `python collector/radar.py --fixtures collector/tests/fixtures` |
| GitHub Actions | 每日实时采集 | `.github/workflows/radar.yml`，也可在 Actions 页手动运行 |
| 预览 | 给自己看 | Claude 预览链接（快照，不自动更新） |
| 生产（计划） | 正式站点 | Cloudflare Pages 连接本仓库，输出目录 `site`，绑定子域名 |

## 访问限制

2026-12-06 验证：GitHub 的美国服务器可以正常访问 zakup.gov.kz、korem.kz 和 gov.kz。如果以后被拦截（radar.json 的 `errors` 出现连接失败），改在哈萨克斯坦境内的电脑或服务器上运行采集器，再推送结果。

## 发布检查

离线测试通过；Actions 运行成功；radar.json 的 `errors` 为空。回滚见 [product/release-plan.md](../product/release-plan.md)。
