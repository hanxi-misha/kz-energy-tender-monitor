# 数据约定：radar.json

本项目没有服务端接口。站点与采集器之间唯一的约定是 `site/radar.json`。

```json
{
  "generated": "2026-12-06T08:11:31+00:00",
  "mode": "live",
  "sources": ["zakup", "korem", "govkz"],
  "errors": [],
  "count": 22,
  "items": [
    {
      "key": "zakup:3:1258594",
      "source": "zakup.gov.kz",
      "system": "Самрук-Казына",
      "title": "原文标题",
      "org": "招标方",
      "date": "2026-11-10",
      "deadline": "2026-11-11",
      "amount_kzt": 2289999777,
      "method": "Открытый тендер",
      "status": "Завершено",
      "url": "https://zakup.gov.kz/announcement/40705971",
      "score": 12,
      "category": "epc",
      "link": "p:turk",
      "first_seen": "2026-12-06T08:11:31+00:00",
      "is_new": false,
      "repeats": 0
    }
  ]
}
```

- `mode`：`live` 为实时采集，`fixtures` 为离线样本。
- `category`：`epc` 建设、`study` 可研设计咨询、`eqp` 设备备件、`svc` 运维维修、`auction` 拍卖、`policy` 政策、`news` 新闻、`other` 其他。
- `link`：`p:` 开头为项目库中的项目，`i:` 为存量电厂，`lead:` 为尚未入库的新线索。
- 新增字段只能追加，不能改名或删除，否则站点要同步修改。
