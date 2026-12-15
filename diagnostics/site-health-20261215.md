# 2026-12-15 台股 Master Model 健康檢查｜正常 3 項（1、2、3）
有問題 4 項（4、5、6、7）｜無法檢查 0 項整項，部分欄位與登入畫面受限
最需要處理的是信用統計。七列停在 12/03，落後 8 個台股交易日，最近三次匯入均缺 statistics。

檢查時間為台北 12/15 21:31–21:39，早於當晚信用收集時段。正式站僅用服務身分 GET，未觸發更新。第 3 項評估請求與資料結構，第 4 項另評估時效。

## 1. 版本｜正常

私人 main `629332fc805d708e107acd0b228a730b7e8a9f09` 與正式站 v276（Sites 267，source `270890e`）的 `dist/index.html` SHA-256 均為 `376029bc1b1de116756ebf5e534963ab830cdb15c0a824ca775c7abb7a951392`。
GET / 原始回應 370,536 bytes，SHA-256 `80a252211139ba92940279861ece2f826cc9c73d221128a0b304aca9f6fd2d23`。與 369,422 bytes 建置檔逐位元組比對，唯一差異為尾端多一段含 cdn-cgi 的 1,114 bytes 腳本。記憶體中剔除此段後完全相同。

## 2. 測試｜正常

本機隔離副本逐檔核對 GitHub main 的 210 個 blob、路徑及模式，全部相符。離線安裝初試缺 tsx 快取，正常 npm ci 成功。node build.mjs 成功。第一次測試因解壓副本沒有 Git HEAD，phison-panel 無法執行 git show。以相同原始樹建立本機 HEAD 後，重新執行 TZ=UTC npm test，整套 exit 0，最後一組 166/166，失敗 0、跳過 0。

## 3. 首頁與主要 API｜正常

| GET | HTTP | 觀測日期與回應 |
|---|---:|---|
| / | 200 | 靜態 HTML，無交易日 |
| /api/master-model?id=2330 | 200 | 12/15 valuation_divergence |
| /api/master-model?id=2404 | 200 | 12/15 valuation_divergence |
| /api/master-model?id=5009 | 200 | 12/15 degraded，評級 D |
| /api/master-model?id=5289 | 200 | 12/15 valuation_divergence |
| /api/master-model?id=8299 | 200 | 12/15 valuation_divergence |
| /api/macro | 200 | 最新 12/15，台股加權 36,102.06，可用 46/55 |
| /api/macro-expanded | 200 | 最新 12/11，13 列中 1 列 stale |
| /api/macro-market | 200 | 最新 12/15，27/36，金、銀、金銀比均 12/15 |
| /api/market-stage | 200 | asOf 12/15，台美事實日期均 12/14 |
| /api/market-overview | 200 | 加權 12/14，37,028.17 |
| /api/fund-flow | 200 | 截至 12/14，20 日視窗始於 11/17 |
| /api/us-sector-report | 200 | 12/14，11/11 OK |
| /api/us-indices | 200 | S&P 500 12/11，道瓊及那斯達克 12/14 |

五檔各讀一次，日期採 stockPriceDate。valuation_divergence 表示估值分歧未評。即時私人清單無法直接檢查，服務身分 GET /api/watchlist 回 401。代號取自 GET /api/main-conclusions（200）中寫入時間落在最新一輪起訖之間的五檔，符合該輪 signed_in_user、stockCount 5。

## 4. 時效｜有問題

以已收盤台股 12/15、美股 12/14 為基準。按中繼台股及美股歷史交易日期和最新已確認收盤計數，超過 2 日標舊。

- 五檔、台股總經、金銀與比值均差 0 日。階段台股、台股概覽、資金流向差 1 日，階段美股與板塊差 0 日。概覽與總經加權差 926.11 點，日期不同。
- 美股指數差 0–1 日。擴展總經最新 12/11 差 1 日。當沖 12/14 差 1 日，來源仍標 stale。
- **舊**：信用七列（融資餘額、增減、張數，融券餘額、增減，融資市值比、信用成交值）12/03 差 8 日。ICE_DXY 12/07 差 5 日，WTI、布蘭特、天然氣 12/08 差 4 日。
- **舊**（按觀測日）：GDPNow、WALCL 12/09 差 3 日，原油庫存、STLFSI4 12/04 與初領失業金 12/05 差 6 日，續領 11/28 差 11 日。美國月季資料 11/01、10/01 分別差 30、51 日，台灣外銷訂單、景氣燈號、貨幣供給 10/01 差 50 日。紐約聯儲新訂單 09/01 差 72 日，API 標 stale。低頻資料的期別與公布日不同，日差本身無法判定漏更新。

## 5. GitHub 比對｜有問題

- 目前階段正常。[market-stage/latest.json](https://github.com/479dvcs8zv-create/gate-probe/blob/main/exports/market-stage/latest.json) 的 91 個數值欄位全部相同。台、美均為 ① 持續下跌，12/14 收盤 37,028.17、6,984.58。中繼 cross_market_snapshot 台股也為 37,028.17，美股 SP500 僅到 12/11（7,066.17）。
- 資金流向共通值正常。[fund-flow/latest.json](https://github.com/479dvcs8zv-create/gate-probe/blob/main/exports/fund-flow/latest.json) 共通 164/164 相符。外資、投信 20 日分別 −4,891.6、+1,312.9 億，5 日 −918.3、−144.5 億。匯出另有 totals.unclassifiedForeign=0，網站省略該欄。
- 美股板塊日期不同。[中繼檔](https://github.com/wcr0936531039-png/macro-relay-service/blob/main/data/us_sector_history.json) 的 SPY 及 11 檔 Yahoo close 至 12/11，網站 Tiingo adjClose 至 12/14。各自最新 5、10、20 日報酬共 33 組，差距小於 0.005 個百分點者 0 組。例 XLK 5 日中繼 −2.95%、網站 −2.57%。網站回 NO_COMMON_LATEST_SESSION，同日同口徑一致性無法檢查。

## 6. 先前全站更新｜有問題

GET /api/automation/history HTTP 200。最近三次都有 completedAt，均部分完成，relayImport=ok，statistics=not_in_bundle，個股審計各 5/5。

| 完成時間（台北） | runId | partial | error |
|---|---|---|---|
| 12/15 21:27:41 | 99a2b1a3-3f02-49f9-9e0e-e41145acb431 | macro、expandedMacro、marketAndPreciousMetals | 無 |
| 12/14 17:25:06 | f99719a4-97fe-4203-a722-56e59d628f9d | 同上 | 無 |
| 12/13 18:09:05 | dc85b3e0-3343-44a3-aac1-0763fc73ebce | 同上 | usSectors |

逐次錯誤原文無法檢查。history 只有 moduleCounts，缺 problems、errors。以下為本次 GET 所見，無法追認為歷次原因。

- 信用「既有信用觀測已過有效期；22:30後再抓取核對。」[中繼 manifest](https://github.com/wcr0936531039-png/macro-relay-service/blob/official-import/manifest.json) 12/15 20:13:50 為 afternoon-no-statistics，TWSE-statistics 回 skipped: --skip-statistics，並註明「上一份套件沒有信用統計」。
- 當沖回 TWSE TWTB4U summary table/fields/data missing。ICE_DXY 的 Yahoo 回 HTTP 429 Too Many Requests，Google 非預期轉址，MarketWatch HTTP 401。
- 紐約聯儲「官方即時頁面不可用（紐約聯儲頁面未提供可核對的新訂單值或調查月份）；顯示已核實官方快照，已過期」。

## 7. 畫面｜有問題

正式首頁與 GET 回應在隔離 Chromium 離線重播，展開全部並檢查 1280×720、390×844。兩種尺寸均未見 undefined、NaN、持續載入、空白可見 section／article／table／tbody 或未捕捉的 JS 例外。

- 目前階段顯示「？ 站上 60 日線的股票不到 4 成：缺值」。T2 的日期、值、判定均為 null，GET /api/market-scanner HTTP 200 但 collecting_history、sessions=0、captured.total=0，概覽 breadth=null。
- 「錯誤」出現兩處，一處為貴金屬說明，一處為重播診斷「資料請求 15 次｜錯誤 5 次」。離線攔截了未提供的請求，含個人同步與巡檢狀態。服務身分下顯示雲端同步尚未完成，登入後的實際同步與錯誤次數無法檢查。
