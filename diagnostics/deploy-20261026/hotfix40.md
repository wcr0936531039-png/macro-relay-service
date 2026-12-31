# v288｜12/31 台北部署一次成功，v287 兩欄補驗通過
v288-flow-share @ 7c9e635，基線 8cc5efe，4 檔 blob 相符。Sites 279（f7d6f96），保留 v287 Sites 278（99eed5f）回滾。npm ci、node build.mjs、TZ=UTC npm test 均 exit 0，末組 193/193。
SHA-256 符合。首頁 e7dc8ac1badac547731cf12a8811687602666c7cf1f4accb38e3b8e8e417546d，匿名化後台 04b116b790f3f7ae06569ba8b0a0c18ff7a97ea2182ee560d11b303a6eac34b2。
正式站 GET /api/market-stage 一次 HTTP 200，status=ok，generatedAt=2026-12-31T09:48:34+00:00。recovery met/known/total=0/3/4，on=[false,false,false,null]。curve.latest date=2026-12-29，s10_2=0.22，s10_3m=0.6，rows=260。
資金流向比例超出 0～100% 時改列金額，正式畫面待擁有者確認。
