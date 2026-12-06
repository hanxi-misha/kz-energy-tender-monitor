# 测试目录

测试放在 `collector/tests/`，使用 2026-12-05 采集的真实样本，离线运行：

```bash
python -m unittest discover -s collector/tests
```

覆盖：保留真实信号、去掉噪音（卡车零件、汽油发电机等）、项目关联、类别判断、重复公告合并、去掉萨姆鲁克-卡泽纳公告前的固定法律提示。
