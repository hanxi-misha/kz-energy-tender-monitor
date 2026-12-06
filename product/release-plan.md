# 发布计划

## 现在的发布方式

- 站点：`site/` 是静态文件，由 Cloudflare Pages 连接本仓库，`main` 分支每次更新即自动发布到 https://tender.glintessel.com 。
- 数据：GitHub Actions 每天哈萨克斯坦时间 06:17 运行采集器，提交 `site/radar.json`。

## 发布前

确认离线测试通过（`python -m unittest discover -s collector/tests`），改动采集规则时先用最近一次 radar.json 预演筛选结果。

## 发布后

打开 Actions 运行记录，确认 `radar.json` 的 `errors` 为空、`count` 合理。

## 回滚

站点或规则出问题时，`git revert` 对应提交；radar.json 可以从历史提交恢复。
