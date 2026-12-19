# v285｜12/19 23:10 台北部署一次成功，正式站驗收部分通過，US10Y 已出現，僅 1/6 列有約一個月前數值
v285-overview-history @ 307ac47，基線 e6a284c，5 檔 blob 相符。Sites 276（ccbabc2），保留 v284（Sites 275）回滾。npm ci、node build.mjs、TZ=UTC npm test 均 exit 0，末組 190/190。
SHA-256 均符合。首頁 bf2128f4d5160eb1c44f86128f9e79e1f17a15534d469a0dc8a1a38c0e2910b6，匿名化後台 6c104330c817acf9be0d2e3c0c202dc28a27bc3f4569294426321c44e22a53d1。
GET /api/market-overview 23:11:01、23:12:28 均 HTTP 200，首次回應後等 60 秒，兩次六列相同。第二次 id date value ago：VIXCLS 2026-12-18 17.39 ago=null｜BAMLH0A0HYM2 2026-12-17 3.71 ago=null｜US10Y 2026-12-17 4.99 ago={"date":"2026-11-18","value":5.07}
DCOILWTICO 2026-12-15 77.73 ago=null｜DTWEXBGS 2026-12-11 125.1602 ago=null｜DEXJPUS 2026-12-11 161.33 ago=null。五列 ago=null，暫存是否重建未能確認。
