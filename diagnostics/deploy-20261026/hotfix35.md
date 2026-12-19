# v283｜12/19 17:59 台北部署成功，實際新行情耗時待驗證
私人分支 v283-relay-market-summary-once @ dac98dd，基線 c7f30a4，5 個變更檔 blob 均相符。Sites 274（6ca6b84）部署一次，保留 v282（Sites 273）供回滾。
npm ci、node build.mjs、TZ=UTC npm test 均 exit 0，末組 184/184 通過，含行情各批略過重算、全部匯完只重算一次、無變動免重算。
SHA-256 均相符。首頁 bf2128f4d5160eb1c44f86128f9e79e1f17a15534d469a0dc8a1a38c0e2910b6，匿名化後台 c014112ff0133870ce784e79970013f8540bec2147965569e97a9d88106a9f85。
待中繼有新行情且全站更新有 completedAt 後，讀 history 記 marketChunkMs、marketSummaryMs、errors，另讀一次 market-scanner 記 status、sessions、date。
