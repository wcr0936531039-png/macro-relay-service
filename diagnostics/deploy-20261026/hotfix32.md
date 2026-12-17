# v280｜正式站部署成功，8299 降級驗收未通過
來源 v280-fcf-no-deduction @ 573d0c1，檔案樹一致。Sites 271（41710ef）部署一次，保留 v279（Sites 270）供回滾。
npm ci、node build.mjs、TZ=UTC npm test 均 exit 0，最後一組 179/179 通過。
SHA-256 均相符。首頁 bf2128f4d5160eb1c44f86128f9e79e1f17a15534d469a0dc8a1a38c0e2910b6，匿名化後台 bdd763daf2ae225f612e5e54bc00d1e8361aa043066eeead8331fb774b9c903e。
部署後 GET /api/master-model?id=8299 一次，HTTP 200。Gate 6 status=warning 符合預期，adaptiveRating.grade=null，reasons 未含「品質警訊使風險評級下調一級」，未能確認降級。
### 8299 補讀｜adaptiveRating.status=valuation_divergence｜label=未評（估值分歧）
reasons：["估值分歧過大，暫不判斷貴或便宜；EPS最大／最小為 8.91 倍。類型：獲利遠高於過去常態——今年模型EPS、近四季EPS彼此接近（1.02 倍內），差距來自歷史常態EPS 39，屬景氣高峰位置的風險，不是各方估計互相矛盾。","現金流／財報品質警訊保留，未因估值分歧解除。","價格低於MA20與MA60，時機風險保留。","未知否決條件仍限制風險預算。"]
riskPermission=not_cleared
