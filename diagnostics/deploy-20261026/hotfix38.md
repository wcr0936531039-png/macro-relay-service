# v286｜12/19 23:33 台北部署一次成功，約一個月前數值由 1/6 恢復至 6/6。日圓仍為 12/11，與本機模擬 12/18 不同。
v286-overview-rebuild @ fea50ba，基線 307ac47，4 檔 blob 相符。Sites 277（d2f7b44），保留 v285（Sites 276）回滾。npm ci、node build.mjs、TZ=UTC npm test 均 exit 0，末組 190/190。
SHA-256 均符合。首頁 bf2128f4d5160eb1c44f86128f9e79e1f17a15534d469a0dc8a1a38c0e2910b6，匿名化後台 58ad8a9a18f59e5e325e1b21694eebc6f3bf6573cb3e33152b870d6882eee965。
23:33:16 GET /api/market-overview 一次 HTTP 200，id date value ago：VIXCLS 2026-12-18 17.39 ago={"date":"2026-11-20","value":35.89}｜BAMLH0A0HYM2 2026-12-17 3.71 ago={"date":"2026-11-19","value":3.52}｜US10Y 2026-12-17 4.99 ago={"date":"2026-11-18","value":5.07}
DCOILWTICO 2026-12-15 77.73 ago={"date":"2026-11-16","value":89.24}｜DTWEXBGS 2026-12-11 125.1602 ago={"date":"2026-11-12","value":122.5433}｜DEXJPUS 2026-12-11 161.33 ago={"date":"2026-11-12","value":159.6}
