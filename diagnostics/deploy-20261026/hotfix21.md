授權：2026-12-02 擁有者授權 v267 部署一次；基線 v266 a112c5c4e8318dca62c5da2b41b090e9044cf02e 保留回滾；patch SHA-256 a458ec250900574cb20eced9309ddd5cc97ecd867200bfa494d5536c35f1d574 相符。
部署：一次成功，2026-12-02 09:02 台北；source 8f25a45c7f10d1b0fd8f10aa93841f81acf47abb；HTML SHA-256 90175d206da03a74a242e7123070d25a67cd0f7ad4eacf2ddb5dda149f2788d9；匿名化後台 SHA-256 c9fa2e2ff7692f7e629f64831d3ed8583301621eb385022b6e639e10b652d37d，均相符。
驗證：node build.mjs exit 0；完整 TZ=UTC npm test 僅跑一次，exit 0，末組 147/147、fail 0；未修改評級、Gate 或進出場判斷。
讀回 /api/market-stage：HTTP 200；status=ok；stage.tw.label=③ 初步反彈；checklist=4/11；unknown=[]；stale=false。
讀回 /api/market-overview：HTTP 200；taiex.observations=262；20/60/240 日均線非 null=true/true/true；hotfix20 的歷史與均線缺項已補齊。
