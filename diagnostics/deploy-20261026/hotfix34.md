# v282｜部署後行情已匯入，整站 partial，history 未提供具體原因
來源 v282-relay-market-timeout @ c7f30a4，檔案樹一致。Sites 273（b1ee41c）部署一次，保留 v281（Sites 272）供回滾。
npm ci、node build.mjs、TZ=UTC npm test 均 exit 0，最後一組 182/182 通過，含名冊獨立、行情每日一批及逾時後保留 step_timeout 和成功批次。
SHA-256 均相符。首頁 bf2128f4d5160eb1c44f86128f9e79e1f17a15534d469a0dc8a1a38c0e2910b6，匿名化後台 9cc12245495cbb7dd845720ea71de29a7f815f382409661bea50b5b4306f42bf。
唯讀 history HTTP 200 第一筆 runId 752d6213-bcff-41a7-9808-6a0944184e7e｜startedAt 2026-12-19T08:29:29.418Z｜completedAt 2026-12-19T08:31:36.949Z｜status partial｜relayImport ok（market=imported、series=unchanged、statistics=unchanged、cpi=unchanged、sources=unchanged、news=unchanged）｜errors {}｜marketChunkMs [14297,14342,12011]。
