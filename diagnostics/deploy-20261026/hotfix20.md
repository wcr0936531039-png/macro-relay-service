授權與範圍：擁有者明確授權 v264 單次部署，2026-12-02 部署成功；v263 source 7969bbe24f5a14b7f1149ea2b5658bfcb4e99c46（儲存版本256）保留回滾；新版交接新增的 v265、v266 與 relay-taiex-14m 尚待本對話授權。
部署 source a8f045a55ce8d36b110b5d0f64afb90246dd62a2；HTML SHA-256 7ec8b5cbd666fc06df517c659c104604c515438dae5ad3ef3c8072a0146aff25；匿名化後台 SHA-256 eeaa5bbaed61bc0c0ef99003268df7c6ecfadbe3ba7d3f5cc36786112ec618a3，均符合 v264 原交接。
patch SHA-256 9cd82df164b9392f70670bf8b0ee741c2c408e77d38cb351654791be755cdf5a 與 v263 基線匿名化後台 f7deebdd… 均相符；git apply --index、node build.mjs 成功；TZ=UTC npm test 完整僅跑一次，exit 0，最後一組133/133、fail 0；測試後兩個 SHA 再核對相符。
部署後僅 GET /api/master-model?id=8299 一次：HTTP 200；report.advisoryPanels.mainConclusion.chart.dates 筆數=120，chart.open 非 null 筆數=0（舊快照重抓前可為0，依交接保留灰色收盤短線）；讀回 2026-12-01T18:22:35.565Z。
