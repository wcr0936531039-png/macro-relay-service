授權：2026-12-02 擁有者授權 v269 部署一次；基線 v268 fc48d8935d3fc8abb979a5173686d2b202f250d6 保留回滾；patch SHA-256 18c0b78421596f446c819e5fa154984a6dada6b8fd3c80c8514f03c80bff7ea1 相符。
部署：一次成功，2026-12-02 21:45 台北；source 52567ff4ad4b9bf256bbeb5e291ea2d449197c21；HTML SHA-256 62ac882f1fe26200e059c6d7cf6ff0a4bfa91bb416df0b14580d246491dfdec9；匿名化後台 SHA-256 474cf584d6a97fff223293ae699ca97b84fdd1c944b0ab31d5263287ec85c349，均相符。
驗證：node build.mjs exit 0；完整 TZ=UTC npm test 僅跑一次，exit 0，末組 155/155、fail 0。
讀回：GET /api/fund-flow 一次；HTTP 200；status=ok；asOf=2026-12-02；window.days=20；totals.foreign20=-7367.9；totals.trust20=2804.7；groups=12；turnover 非 null=true；stale=false。
