# v282｜正式站部署成功，待擁有者手動全站更新後驗收
來源 v282-relay-market-timeout @ c7f30a4，檔案樹一致。Sites 273（b1ee41c）部署一次，保留 v281（Sites 272）供回滾。
npm ci、node build.mjs、TZ=UTC npm test 均 exit 0，最後一組 182/182 通過，含名冊獨立、行情每日一批及逾時後保留 step_timeout 和成功批次。
SHA-256 均相符。首頁 bf2128f4d5160eb1c44f86128f9e79e1f17a15534d469a0dc8a1a38c0e2910b6，匿名化後台 9cc12245495cbb7dd845720ea71de29a7f815f382409661bea50b5b4306f42bf。
待確認更新跑完後唯讀查一次 history，補記 runId、completedAt、relayImport 狀態與各組結果、errors、marketChunkMs。
