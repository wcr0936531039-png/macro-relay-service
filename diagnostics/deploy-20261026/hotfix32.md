# v280｜正式站部署成功，8299 降級驗收未通過
來源 v280-fcf-no-deduction @ 573d0c1，檔案樹一致。Sites 271（41710ef）部署一次，保留 v279（Sites 270）供回滾。
npm ci、node build.mjs、TZ=UTC npm test 均 exit 0，最後一組 179/179 通過。
SHA-256 均相符。首頁 bf2128f4d5160eb1c44f86128f9e79e1f17a15534d469a0dc8a1a38c0e2910b6，匿名化後台 bdd763daf2ae225f612e5e54bc00d1e8361aa043066eeead8331fb774b9c903e。
部署後 GET /api/master-model?id=8299 一次，HTTP 200。Gate 6 status=warning 符合預期，adaptiveRating.grade=null，reasons 未含「品質警訊使風險評級下調一級」，未能確認降級。
