#!/usr/bin/env bash
# 在 GitHub 上跑網站的官方資料收集程式（vendor/site-collector，與網站 v258 相同），整理成匯入套件。
# 用法：scripts/run_official_collector.sh <工作資料夾> [交易日數，預設 5] [信用統計 auto|on|off，預設 auto]
# auto：台北 22:30～23:59 收信用統計（和網站規則相同：22:30 前不重抓，保留原觀測日及原核對時間）；
#       其他時間略過，改沿用上一份套件裡的夜間信用統計（原檔不改，30 小時內；publish_official_import.py 再核對一次）。
#       補抓（擁有者 2026-12-15 21:46「好」）：GitHub 排程常延後好幾小時，12/08～12/15 晚上那幾次都落到 23:59 以後，
#       信用統計停在 12/03。台北 00:00～08:29 如果「上一份套件沒有可沿用的信用統計」，就補抓一次（抓到的是前一個交易日，
#       擷取時間晚於該交易日 22:30，網站規則照樣成立）；有可沿用的就不重抓。
# 不需要任何金鑰、不連網站；推送由工作流程另外做。結束碼＝套件是否有內容（publish_official_import.py）。
set -uo pipefail
work="$1"; sessions="${2:-5}"; stats="${3:-auto}"
src="$work/collected"; out="$work/bundle"; mkdir -p "$src"
hm=$((10#$(TZ=Asia/Taipei date +%H%M))); hour=$((hm / 100))
previous="$work/previous-statistics.json"; rm -f "$previous"
if git fetch -q --depth 1 origin official-import 2>/dev/null && git show FETCH_HEAD:statistics.json > "$previous" 2>/dev/null; then
  echo "上一份套件有信用統計（這次沒有新的夜間信用統計時沿用）"
else
  rm -f "$previous"; echo "上一份套件沒有信用統計"
fi
carry_ok() {
  [ -s "$previous" ] && python -c "import sys,datetime as dt;sys.path.insert(0,'scripts');import publish_official_import as p;raw,_=p.carry_statistics(sys.argv[1],dt.datetime.now(p.TPE));sys.exit(0 if raw else 1)" "$previous"
}
skip=""
if [ "$stats" = off ]; then skip="--skip-statistics"
elif [ "$stats" = auto ] && [ "$hm" -lt 2230 ]; then
  if [ "$hm" -lt 830 ] && ! carry_ok; then echo "補抓：上一份沒有可沿用的信用統計，台北 08:30 前補抓前一個交易日"; else skip="--skip-statistics"; fi
fi
if [ "$hour" -lt 12 ]; then window=morning; elif [ "$hour" -lt 21 ]; then window=afternoon; else window=night; fi
echo "台北 ${hour} 時｜${window}｜交易日 ${sessions}｜${skip:-含信用統計}"
python vendor/site-collector/scripts/collect-official-data.py --output "$src" --sessions "$sessions" $skip > "$work/official.log" 2>&1; official=$?
echo "官方收集結束碼 ${official}"; tail -n 15 "$work/official.log"
node vendor/site-collector/scripts/collect-source-research.mjs "$src" > "$work/sources.log" 2>&1; sources=$?
echo "產業來源／新聞結束碼 ${sources}"; tail -c 1500 "$work/sources.log"; echo
python scripts/publish_official_import.py "$src" "$out" --window "${window}${skip:+-no-statistics}" --keep-sessions "$sessions" --exit "official=${official}" --exit "sources=${sources}" --previous-statistics "$previous"
