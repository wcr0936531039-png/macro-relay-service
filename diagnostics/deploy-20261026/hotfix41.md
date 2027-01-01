# v289｜2027/01/01 台北 18:11 部署一次成功，DXY 正式站補驗未完成
v289-dxy @ 3d6ab5f，基線 7c9e635，5 檔 blob 相符。Sites 280（cc6455f），保留 v288 Sites 279（f7d6f96）回滾。npm ci、node build.mjs、TZ=UTC npm test 均 exit 0，末組 195/195。
SHA-256 符合。首頁 4fffcb15c86811ba3de4db2a080f33bcb3179580b3c8f311ce0c72fb828a68d4，匿名化後台 1934f29e5ca75d48e9becc94bae4d72fe4e38e46cfab21c3e4ede5b09ff86d34。
18:11:44 正式站 GET /api/dollar-index 一次 HTTP 200，scoreContribution=0，dxy=null，date、value、priorHigh、isHigh250 均未提供。供比對：gate-probe 17:53 匯出為 2026-12-31、107.44、107、true。
19:12 已等滿一小時，執行環境回報 409 environment_offline（Environment is not connected），HTTP 程式無法啟動，第二次 GET 未送出。待環境恢復後補讀一次。
