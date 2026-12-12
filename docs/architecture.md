# 架构说明

## 组成

```text
zakup.gov.kz、tizilim.gov.kz 公开接口 ─┐
korem.kz、gov.kz 新闻列表            ─┴─→ collector/radar.py（按 collector/sectors/*.json 打分，每天由 GitHub Actions 运行）
      ├─→ site/data/<行业>.json、site/feeds/<行业>.xml、site/radar.json ─→ site/（全行业站点）
      └─→ tools/build_sites.py（按 tenants/*.json）─→ dist/<客户>/（只含该客户的行业）
```

三层：

| 层 | 文件 | 新增时做什么 |
| --- | --- | --- |
| 核心 | `collector/radar.py`、`site/index.html`、`tools/build_sites.py` | 所有客户共用，只维护一份 |
| 行业 | `collector/sectors/<id>.json`（关键词、分类、RSS、名称）+ `site/sec/<key>.js`（手工信号、来源、界面文字） | 加两个文件和测试样本 |
| 客户 | `tenants/<id>.json`（可见行业、子域名、模块） | 加一个文件，在 Cloudflare 建 Pages 项目并设登录 |

- `site/index.html`：静态站点外壳。只显示已加载 `sec/<key>.js` 的行业；燃机专用页面用 `<!--sec:gas-->` 标记，客户构建时去掉。
- `collector/radar.py`：只用 Python 标准库。每条结果用所有行业的规则打分，归到得分最高且通过该行业 `require` 的行业；燃机条目按 `targets.json` 关联到项目或电厂。
- `tools/build_sites.py`：生成客户站点，只复制该客户行业的数据、RSS、`sec` 文件和译文，不复制 `radar.json`。
- `collector/radar.sqlite`：只在运行环境里保存"首次发现时间"，不提交（Actions 用缓存保留）。
- `.github/workflows/radar.yml`：每天定时运行，改动采集器时也会运行。

## 质量要求

- 每条数据可追溯到来源链接；推断类内容（撮合标签）必须标明是推断。
- 一个来源失败不影响其他来源，错误写入 radar.json 的 `errors`。
- 页面里来自外部的文字一律转义后显示。

## 更新规则

架构变化时同步更新本文件，并在 [decisions.md](decisions.md) 追加记录。
