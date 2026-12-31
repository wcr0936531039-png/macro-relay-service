# v287｜12/31 18:27 台北部署一次成功，正式站新增欄位驗收未通過
私人 v287-recovery-curve @ 8cc5efe，基線 fea50ba，6 檔 blob 一致。Sites 278（99eed5f），保留 v286 Sites 277（d2f7b44）回滾。npm ci、node build.mjs、TZ=UTC npm test 均 exit 0，末組 192/192。
SHA-256 符合。首頁 536b5af2a797e8b4845aba8a866027f51971963213202ac788db00e334db0702，匿名化後台 a0a727049138e1c59cf02fa80a3e312cc90a4a2ac8537293625ac40c367ef9ec。
正式站 GET /api/market-stage 一次 HTTP 200，回應缺 recovery 和 curve。met／known／total、四條 on、latest.date／s10_2／s10_3m、rows 筆數均未提供，原因未確認。
僅供比對：gate-probe 匯出 2026-12-31T09:48:34+00:00，met/known/total=0/3/4，on=[false,false,false,null]，date=2026-12-29，s10_2=0.22，s10_3m=0.6，rows=260。
