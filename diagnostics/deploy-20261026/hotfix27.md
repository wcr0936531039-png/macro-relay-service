# v274｜擁有者授權部署一次，已部署；v273（f9e3e57）保留回滾。台北 06:30／22:30 巡檢已設為唯讀，待擁有者通知恢復。
部署 source `0f6d8f7dc652512427d4716f06cde9e9e3dc14c2`｜SHA-256：HTML `376029bc1b1de116756ebf5e534963ab830cdb15c0a824ca775c7abb7a951392`、匿名化後台 `6c1845303465e922deb5c1251e30e5883e85576f3057ff59543f7fca32880039`，均符合交接。
建置成功；`TZ=UTC npm test` exit 0，最後一組 163/163 通過。
正式首頁 GET / 一次，HTTP 200，SHA-256 `4c9cc536cf97d2d2a21040dde5bcb28ac2a7f071e7c4210e7cbea1a15497fdf6`（370536 bytes），與部署包 HTML（369422 bytes）不符；首頁雜湊驗收未通過，差異原因未確認。
12/07 08:57（台北）GET `/` 一次，HTTP 200；解壓後本文 370,536 bytes（Content-Encoding identity，SHA-256 `b649b21285561c83a49dc0f6bf88fbb8875e2e2817c3ab6b87893f997b054916`），部署包 369,422 bytes。首個不同位元組的 offset 為 369,407（從 0 起算）；唯一新增段在 `</body>` 前的 [369406, 370520)，共 1,114 bytes。開頭 80 字元 `<script>(function(){function c(){var b=a.contentDocument||(a.contentWindow&&a.co`，結尾 40 字元 `readystatechange=e,c())}}}})();</script>`。
v274 首頁讀回通過：本機移除該段後，本文逐位元組等於部署包，SHA-256 `376029bc1b1de116756ebf5e534963ab830cdb15c0a824ca775c7abb7a951392`。多出的是網站前方 Cloudflare 加入的防護 script，段內可見 `/cdn-cgi/challenge-platform/` 與 `__CF$cv$params`。
