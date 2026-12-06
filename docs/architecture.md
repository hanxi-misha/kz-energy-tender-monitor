# 架构说明

## 组成

```text
zakup.gov.kz 公开接口 ─┐
korem.kz 新闻列表   ───┼─→ collector/radar.py ─→ site/radar.json ─→ site/index.html（三语站点）
gov.kz 新闻列表     ───┘         ↑ 每天由 GitHub Actions 运行
```

- `site/index.html`：单文件静态站点，项目、电厂、企业数据写在页面里，招标雷达读取同目录的 `radar.json`。
- `collector/radar.py`：只用 Python 标准库。按 `config.json` 的关键词打分、必须出现燃气发电相关词、合并重复公告，按 `targets.json` 关联到项目或电厂。
- `collector/radar.sqlite`：只在运行环境里保存"首次发现时间"，不提交（Actions 用缓存保留）。
- `.github/workflows/radar.yml`：每天定时运行，改动采集器时也会运行。

## 质量要求

- 每条数据可追溯到来源链接；推断类内容（撮合标签）必须标明是推断。
- 一个来源失败不影响其他来源，错误写入 radar.json 的 `errors`。
- 页面里来自外部的文字一律转义后显示。

## 更新规则

架构变化时同步更新本文件，并在 [decisions.md](decisions.md) 追加记录。
