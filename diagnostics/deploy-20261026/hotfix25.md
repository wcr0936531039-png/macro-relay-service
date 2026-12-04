擁有者已授權 v271；正式站部署一次成功，保留 v270（892315e2fe1749ba1531fa164d14f8e965e6e6c7）供回滾。
部署 source a8fc58cc82b0dae5a3e4f2a5ada693535769ac28｜HTML SHA-256 e617335b83a4842d75f12f4df49f8ba095560235e3d26ad820329b62b870ae49｜匿名化後台 SHA-256 830b0d28c8807f3d05a3cd890b87a274ab125e696e034a83b7c197d792b4b4e6，兩者均符合交接。
node build.mjs 成功；TZ=UTC npm test 完整測試 exit 0，最後一組 157/157 通過。
正式站三項 GET 均為 HTTP 200：taiex.date 初讀 2026-12-03、複讀 2026-12-04；stage.tw.facts.date 與 fund-flow.asOf 均為 2026-12-04，turnover.inflow[0].inst5 為數字。兩次大盤讀取間 POST 更新一次回 HTTP 403，未取得 runId，無法核對該次更新的完成紀錄。
