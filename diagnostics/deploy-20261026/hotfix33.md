# v281｜正式站部署成功，待擁有者手動全站更新後驗收
來源 v281-relay-market-chunks @ 59fad11，檔案樹一致。Sites 272（07b4221）部署一次，保留 v280（Sites 271）供回滾。
npm ci、node build.mjs、TZ=UTC npm test 均 exit 0，最後一組 181/181 通過，含分批續傳、錯誤入歷史及單日增量。
SHA-256 均相符。首頁 bf2128f4d5160eb1c44f86128f9e79e1f17a15534d469a0dc8a1a38c0e2910b6，匿名化後台 b6f5b839b1e5ee59ffc8cb243eade8a69c81d0b3edef250d77a9883f6b599a71。
待更新完成後唯讀查一次 history，補記 runId、completedAt、relayImport 各組狀態與錯誤。
