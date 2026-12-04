2026-12-04 擁有者授權 v270 部署一次與中繼排程修補；18:51 台北部署成功，v269 source 52567ff4ad4b9bf256bbeb5e291ea2d449197c21 保留回滾。
v270 source 892315e2fe1749ba1531fa164d14f8e965e6e6c7；HTML SHA-256 62ac882f1fe26200e059c6d7cf6ff0a4bfa91bb416df0b14580d246491dfdec9；匿名化後台 SHA-256 9e1a96fed4ee9776b0eb536baa6d8fba5f7210e893e101d0a4cb4ca4472fe82e，均符合交接。
兩包 patch SHA-256 均符合交接；node build.mjs、TZ=UTC npm test exit 0，最後一組 157/157；中繼 test_cross_market.py 7/7。
中繼 main 9dcabc1710ea4511ac6d4afdf3fb709d86f6f22a；本機 push 缺少驗證，改用 GitHub 連接器，blob 0a69f100026c5382e79c3dd0bf1862eb7fb81096 與 patch 結果相符；自動 push run 47319945280 success。
讀回：中繼 run 完成後 TWSE_TAIEX 最後日期 2026-12-04；網站部署後各 GET 一次皆 HTTP 200，market-overview taiex.date、market-stage stage.tw.facts.date、fund-flow asOf 均為 2026-12-03（讀回時中繼仍執行中，尚未驗證網站反映 12/04）。
