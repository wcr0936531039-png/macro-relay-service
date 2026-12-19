#!/usr/bin/env python3
"""Sequential official public-feed ingestion; no provider API keys."""
import csv, http.client, io, json, math, os, sys, time, urllib.parse, urllib.request, zipfile
from datetime import datetime, timezone, timedelta
from pathlib import Path
from urllib.request import Request, urlopen
import sync_macro as legacy

# Match the dashboard's original series, units and formulas; never substitute proxies.
SPECS = [('SOFR',7),('RRPONTSYD',8),('RPONTSYD',8),('UNRATE',85),('SAHMREALTIME',85),
 ('T10Y2Y',7),('DFII10',7),('T5YIE',7),('RSAFS',85),('PAYEMS',85)]
# Additional indicators already represented in the dashboard. Every series is
# fetched serially after the initial Taiwan/U.S. acceptance set below.
MORE_SPECS = [
 ('SP500',7),('DJIA',7),('NASDAQCOM',7),
 ('DCOILWTICO',7),('DCOILBRENTEU',7),('DHHNGSP',7),('T10YIE',7),
 ('CPILFESL',95),('PCEPILFE',95),('BAMLH0A0HYM2',7),('BAMLC0A0CM',7),('IORB',7),
 ('STLFSI4',14),('ICSA',14),('CCSA',21),('IC4WSA',14),('INDPRO',95),('RRSFS',95),
 ('DTB3',7),('DGS10',7),('DGS30',7),('T10Y3M',7),('VIXCLS',7),('DEXJPUS',7),
 ('WALCL',14),('WCESTUS1',14),('NOCDFSA066MSFRBPHI',45),('DRTSCILM',120),('DTWEXBGS',10),
 # 網站「美元指數零軸」用的先進經濟體美元指數（聯準會 H.10 每週一更新，最新觀測最多約 10 天前）；零軸要 26 筆以上，多留歷史
 ('DTWEXAFEGS',12),
 # 擁有者 2026-11-10 21:01「好」：U-6 廣義失業率（BLS 月報，FRED U6RATE；含想做全職卻只能兼職、暫時放棄找工作者），
 # 和 UNRATE 同樣是月資料、同樣 85 天。網站只顯示、不進任何評分或門檻。
 ('U6RATE',85)
]
HISTORY_KEEP={'DTWEXAFEGS':40}
OUT=Path('data/keyless_snapshot.json')
NDC_OPEN_DATA_ZIP=('https://ws.ndc.gov.tw/Download.ashx?icon=.zip&n=5pmv5rCj5oyH5qiZ5Y%2BK54eI6JmfLnppcA%3D%3D'
 '&u=LzAwMS9hZG1pbmlzdHJhdG9yLzEwL3JlbGZpbGUvNTc4MS82MzkyL2VhMjM1YmQ5LWQwNTItNGE2OS1hYmZjLWQ1Yzc4NWQzZDBlMi56aXA%3D')

RETRY_WAITS=(5,10,20)
def broken_transfer(exc):
    reason=getattr(exc,'reason',None)
    return isinstance(exc,(http.client.IncompleteRead,ConnectionResetError)) or isinstance(reason,ConnectionResetError)

def fetch_public(url,accept,limit,prefer_default_agent=False):
    """擁有者 2026-11-06 17:27「好」：FRED 在 GitHub 上會擋自訂 User-Agent（11/06 14:59 VIX 抓取逾時；11/03 實測只有 Python 預設字串回 200），
    所以 FRED 先用 Python 預設字串、再輪流用中繼原本字串；其他網站先用原本字串。下載中斷最多試 4 次、間隔 5／10／20 秒；
    逾時與 HTTP 錯誤最多 2 次、不等待。"""
    error=None
    for attempt in range(4):
        default=(attempt%2==0)==prefer_default_agent
        headers={'Accept':accept}
        if not default:headers['User-Agent']=legacy.USER_AGENT
        try:
            with urlopen(Request(url,headers=headers),timeout=25) as response:body=response.read(limit+1)
        except Exception as exc:
            error=exc
            if broken_transfer(exc):
                if attempt<3:time.sleep(RETRY_WAITS[attempt])
                continue
            if attempt>=1:break
            continue
        if len(body)>limit:raise ValueError('response too large')
        return body
    raise error

def fred_api_csv(url):
    """2026-12-19：FRED 公開 CSV（fredgraph.csv）開始對 GitHub 排程回 403。有 FRED_API_KEY 時改走 FRED 官方 API，
    轉成同樣格式的 CSV（observation_date,<id>），下游解析與 source 欄位都不變；沒有金鑰就回 None，照舊抓公開 CSV。"""
    import json, os  # 函式內自帶，測試只截取部分程式碼執行時也能用
    key = os.environ.get('FRED_API_KEY', '').strip()
    parts = urllib.parse.urlparse(url)
    if not key or parts.hostname != 'fred.stlouisfed.org' or parts.path != '/graph/fredgraph.csv':
        return None
    q = urllib.parse.parse_qs(parts.query); sid = q['id'][0]
    params = {'series_id': sid, 'api_key': key, 'file_type': 'json'}
    if q.get('cosd'): params['observation_start'] = q['cosd'][0]
    if q.get('coed'): params['observation_end'] = q['coed'][0]
    api = 'https://api.stlouisfed.org/fred/series/observations?' + urllib.parse.urlencode(params)
    last = None
    for attempt in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(api, headers={'Accept': 'application/json'}), timeout=30) as r:
                data = json.loads(r.read().decode('utf-8'))
            break
        except Exception as exc:
            detail = exc.read().decode('utf-8', 'replace')[:200] if hasattr(exc, 'read') else ''   # FRED 400 的原因寫在回應內容
            last = f'{exc} {detail}'.strip(); time.sleep(2 * (attempt + 1))
    else:
        raise ValueError('FRED API ' + sid + ': ' + str(last).replace(key, '***')[:120])
    return '\n'.join(['observation_date,' + sid] + [o['date'] + ',' + o['value'] for o in data.get('observations', [])]) + '\n'


def fred_csv(sid):
    since=(datetime.now(timezone.utc)-timedelta(days=650)).date().isoformat()
    url=f'https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}&cosd={since}'
    via_api=fred_api_csv(url)
    body=via_api.encode() if via_api is not None else fetch_public(url,'text/csv',2000000,prefer_default_agent=True)
    reader=csv.DictReader(io.StringIO(body.decode('utf-8-sig')))
    if reader.fieldnames not in (['observation_date',sid],['DATE',sid]):raise ValueError('CSV series/header mismatch')
    rows={}
    for row in reader:
        raw=row[sid].strip()
        if raw in ('','.'):continue
        date=row[reader.fieldnames[0]];datetime.strptime(date,'%Y-%m-%d')
        value=float(raw)
        if not math.isfinite(value):raise ValueError('Nonfinite value')
        rows[date]={'date':date,'value':value}
    history=sorted(rows.values(),key=lambda p:p['date'])
    if not history:raise ValueError('No numeric observations')
    if sid in ('RSAFS','PAYEMS'):
        if len(history)<2:raise ValueError('Monthly history insufficient')
        a,b=history[-2:]
        if legacy.month_number(b['date'])-legacy.month_number(a['date'])!=1:raise ValueError('Nonadjacent monthly observations')
        if sid=='RSAFS' and a['value']<=0:raise ValueError('Invalid retail denominator')
    # 2026-12-19：網站「約一個月前」要往回第 20 筆（共 21 筆），原本只留 20 筆，那一欄一直是「—」。改留 25 筆。
    return {'history':history[-HISTORY_KEEP.get(sid,25):],'source':url,'provider':f'FRED 官方公開 CSV｜{sid}'}

# Cboe 自己的 VIX 每日收盤檔：美股收盤後當天就更新（11/06 實測 17:28 台北已有 11/05 收盤 28.18，FRED 還停在 11/04）。
# FRED VIXCLS 是同一指數的轉載、晚約一天，只在 Cboe 抓不到或格式不符時當備援。
CBOE_VIX_URL='https://cdn.cboe.com/api/global/us_indices/daily_prices/VIX_History.csv'

def cboe_vix_history(body=None):
    if body is None:body=fetch_public(CBOE_VIX_URL,'text/csv',3000000)
    reader=csv.DictReader(io.StringIO(body.decode('utf-8-sig') if isinstance(body,bytes) else body))
    if [str(f).strip().upper() for f in reader.fieldnames or []]!=['DATE','OPEN','HIGH','LOW','CLOSE']:raise ValueError('Cboe VIX CSV header mismatch')
    rows={}
    for row in reader:
        try:
            day=datetime.strptime(row['DATE'].strip(),'%m/%d/%Y').date().isoformat()
            o,h,l,c=(float(row[k]) for k in ('OPEN','HIGH','LOW','CLOSE'))
        except (ValueError,TypeError,AttributeError):continue
        if all(math.isfinite(x) for x in (o,h,l,c)) and 0<l<=c<=h<200:rows[day]={'date':day,'value':c,'open':o,'high':h,'low':l}
    history=sorted(rows.values(),key=lambda p:p['date'])[-25:]
    if len(history)<5:raise ValueError('Cboe VIX history insufficient')
    last=history[-1]
    return {'history':[{'date':p['date'],'value':p['value']} for p in history],'source':CBOE_VIX_URL,'provider':'Cboe 官方 VIX 每日收盤｜VIX_History.csv',
            'method':f"Cboe 官方每日收盤；{last['date']} 開 {last['open']:.2f}、高 {last['high']:.2f}、低 {last['low']:.2f}、收 {last['value']:.2f}。FRED VIXCLS 為同一指數轉載、晚約一天，作備援。"}

def vix_metric():
    try:return cboe_vix_history()
    except Exception as cboe_error:
        entry=fred_csv('VIXCLS')
        return {**entry,'method':f'Cboe 官方收盤檔不可用（{str(cboe_error)[:120]}）；改用 FRED VIXCLS 轉載（晚約一天）。'}

# 聯準會每天 16:30（美東）就公布「下一個營業日」的 IORB，FRED 會先列出未來日期（週五可到下週一）；這不是錯誤資料。
FUTURE_DATED_DAYS={'IORB':4}

def validate(entry,days,sid=None):
    history=entry['history'];date=history[-1]['date']
    lag=(datetime.now(timezone.utc).date()-datetime.strptime(date,'%Y-%m-%d').date()).days
    if lag<-FUTURE_DATED_DAYS.get(sid,0) or lag>days:raise ValueError(f'Observation outside freshness window: {date}')
    if any(type(p['value']) not in (int,float) or not math.isfinite(p['value']) for p in history):raise ValueError('Invalid numeric history')
    return entry

def ndc_open_data_metric():
    """Use NDC's no-key government open-data ZIP when its live chart API blocks CI."""
    request=Request(NDC_OPEN_DATA_ZIP,headers={'User-Agent':legacy.USER_AGENT,'Accept':'application/zip,application/octet-stream,*/*'})
    with urlopen(request,timeout=30) as response:
        raw=response.read(15_000_001)
    if len(raw)>15_000_000 or not raw.startswith(b'PK'):
        raise ValueError('data.gov.tw linked NDC resource is not a valid ZIP')
    archive=zipfile.ZipFile(io.BytesIO(raw))
    names=[name for name in archive.namelist() if name.lower().endswith(('.csv','.txt')) and not name.startswith('__MACOSX/')]
    if not names:
        raise ValueError('NDC open-data ZIP contains no CSV/TXT table')
    def parse_period(raw_date):
        raw_date=str(raw_date).strip().replace('年','/').replace('月','').replace('-','/').replace('.','/')
        m=__import__('re').search(r'(?<!\d)(\d{3,4})\s*/?\s*(\d{1,2})(?!\d)',raw_date)
        if not m:return None
        year,month=map(int,m.groups())
        if year<1000:year+=1911
        if not 1<=month<=12:return None
        return f'{year}-{month:02d}-01'
    candidates=[]
    for name in names:
        payload=archive.read(name)
        text=None
        for encoding in ('utf-8-sig','cp950','big5'):
            try:text=payload.decode(encoding);break
            except UnicodeDecodeError:continue
        if text is None:continue
        sample=text[:4096]
        try:dialect=csv.Sniffer().sniff(sample,delimiters=',\t;')
        except csv.Error:dialect=csv.excel
        reader=csv.DictReader(io.StringIO(text),dialect=dialect)
        fields=[str(x or '').strip().lstrip('\ufeff') for x in (reader.fieldnames or [])]
        if not fields:continue
        score_key=next((f for f in fields if '景氣對策信號' in f and '分數' in f),None)
        light_key=next((f for f in fields if '景氣對策信號' in f and '分數' not in f),None)
        date_key=next((f for f in fields if f.lower() in ('date','年月','日期','資料年月','資料日期') or '年月' in f or '日期' in f),None)
        if not score_key or not date_key:continue
        # DictReader keys keep original BOM/spacing; normalize only for lookup.
        for row in reader:
            normalized={str(k or '').strip().lstrip('\ufeff'):v for k,v in row.items()}
            date=parse_period(normalized.get(date_key,''));value=normalized.get(score_key,'')
            if date is None or not legacy.valid_number(value):continue
            score=float(value)
            if not score.is_integer() or not 9<=score<=45:continue
            light=str(normalized.get(light_key,'')).strip() if light_key else ''
            if light:
                for short,standard in (('黃藍','黃藍燈'),('黃紅','黃紅燈'),('藍','藍燈'),('綠','綠燈'),('紅','紅燈')):
                    if light==short or light==standard:
                        light=standard;break
            if not light:
                light='紅燈' if score>=38 else '黃紅燈' if score>=32 else '綠燈' if score>=23 else '黃藍燈' if score>=17 else '藍燈'
            candidates.append((date,int(score),light,name))
    if not candidates:raise ValueError('NDC open-data ZIP lacks recognizable date and composite-signal score columns')
    date,score,light,name=max(candidates)
    return {'history':[{'date':date,'value':score}],'date':date,'value':score,'unit':'分','light':light,
        'provider':'國家發展委員會｜政府資料開放平台「景氣指標及燈號」',
        'source':'https://data.gov.tw/dataset/6099','method':f'國發會原始月資料 ZIP，欄位「景氣對策信號綜合分數」及燈號；檔案 {name}'}

CBC_MONEY_URL='https://www.cbc.gov.tw/app.asp?xdUrl=AppT1.asp'

def cbc_money_page(page):
    """中央銀行「貨幣總計數」頁：最新月份、M1B 與 M2 日平均年增率、ms.ods 附檔連結。"""
    import html as html_lib, re
    text=re.sub(r'<script.*?</script>|<style.*?</style>','',page,flags=re.S|re.I)
    text=re.sub(r'\s+',' ',html_lib.unescape(re.sub(r'<[^>]+>',' ',text)))
    month=re.search(r'貨幣總計數\s*(\d{2,3})\s*年\s*(\d{1,2})\s*月',text)
    if not month:raise ValueError('CBC money-supply page has no month')
    def yoy(series):
        found=re.search(series+r'\s*\(\s*日平均\s*\)\s*金\s*額\s*[\d,]+\s*年增率\s*([-+]?\d+(?:\.\d+)?)',text)
        if not found:raise ValueError(f'CBC {series} daily-average YoY missing')
        return float(found.group(1))
    ods=re.search(r'href="(https://www\.cbc\.gov\.tw/tw/dl-\d+-[0-9a-f]+\.html)"[^>]*>\s*ms\.ods\s*<',page)
    date=f"{int(month.group(1))+1911}-{int(month.group(2)):02d}-01"
    return {'date':date,'m1b_yoy':yoy('M1B'),'m2_yoy':yoy('M2'),'ods_url':ods.group(1) if ods else None}

def cbc_money_history(raw):
    """ms.ods（OpenDocument）：每月 M1B、M2 日平均年增率。只用標準函式庫解析，不補值。"""
    import re
    import xml.etree.ElementTree as ET
    if not raw.startswith(b'PK'):raise ValueError('CBC ms.ods is not a ZIP')
    ns={'table':'urn:oasis:names:tc:opendocument:xmlns:table:1.0','office':'urn:oasis:names:tc:opendocument:xmlns:office:1.0','text':'urn:oasis:names:tc:opendocument:xmlns:text:1.0'}
    root=ET.fromstring(zipfile.ZipFile(io.BytesIO(raw)).read('content.xml'))
    rows,header=[],None
    for tr in root.iter(f"{{{ns['table']}}}table-row"):
        cells=[]
        for tc in tr.findall('table:table-cell',ns):
            repeat=min(int(tc.get(f"{{{ns['table']}}}number-columns-repeated",'1')),64)
            value=tc.get(f"{{{ns['office']}}}value")
            if value is None:value=''.join(tc.itertext()).strip()
            cells.extend([value]*repeat)
        if cells and str(cells[0]).strip()=='民國':header=cells
        rows.append(cells)
    if not header or 'M1B(日平均)' not in [str(x).replace(' ','') for x in header]:raise ValueError('CBC ms.ods header changed')
    names=[str(x).replace(' ','') for x in header]
    m1b_col=names.index('M1B(日平均)')+1
    m2_col=next(i for i,x in enumerate(names) if x.startswith('M2(日平均)'))+1
    out={}
    for cells in rows:
        found=re.fullmatch(r'(\d{2,3})年(\d{1,2})月',str(cells[0]).strip()) if cells else None
        if not found or len(cells)<=m2_col:continue
        try:m1b,m2=float(cells[m1b_col]),float(cells[m2_col])
        except (TypeError,ValueError):continue
        date=f"{int(found.group(1))+1911}-{int(found.group(2)):02d}-01"
        out[date]={'date':date,'value':round(m1b-m2,4),'m1b_yoy':m1b,'m2_yoy':m2}
    if not out:raise ValueError('CBC ms.ods has no monthly M1B/M2 YoY')
    return [out[k] for k in sorted(out)]

def cbc_money_supply_metric():
    """M1B−M2 年增率差（日平均），中央銀行官方頁＋同頁 ms.ods 歷史互相核對；網站 Worker 直連央行常被擋，改由排程代抓。"""
    page_request=Request(CBC_MONEY_URL,headers={'User-Agent':legacy.USER_AGENT,'Accept':'text/html'})
    with urlopen(page_request,timeout=25) as response:page=response.read(2_000_001).decode('utf-8','replace')
    latest=cbc_money_page(page)
    point={'date':latest['date'],'value':round(latest['m1b_yoy']-latest['m2_yoy'],4)}
    history,check=[point],'只有官方頁最新月份（ms.ods 無法讀取）'
    if latest['ods_url']:
        try:
            with urlopen(Request(latest['ods_url'],headers={'User-Agent':legacy.USER_AGENT}),timeout=30) as response:raw=response.read(10_000_001)
            rows=cbc_money_history(raw)
            last=rows[-1]
            if last['date']!=latest['date'] or abs(last['m1b_yoy']-latest['m1b_yoy'])>1e-9 or abs(last['m2_yoy']-latest['m2_yoy'])>1e-9:
                raise ValueError(f"ms.ods latest {last['date']} does not match page {latest['date']}")
            history=[{'date':r['date'],'value':r['value']} for r in rows[-24:]]
            check='官方頁與 ms.ods 最新月份一致'
        except Exception as exc:
            check=f'ms.ods 核對未完成：{exc}'
    return {'history':history,'source':CBC_MONEY_URL,'provider':'中央銀行｜貨幣總計數（日平均）',
            'method':f"M1B 日平均年增率 {latest['m1b_yoy']:.2f}% − M2 日平均年增率 {latest['m2_yoy']:.2f}%；{check}",
            'm1b_yoy':latest['m1b_yoy'],'m2_yoy':latest['m2_yoy']}

def ecb_reference_rate(currency):
    url=f'https://data-api.ecb.europa.eu/service/data/EXR/D.{currency}.EUR.SP00.A?lastNObservations=25&format=csvdata'
    with urlopen(Request(url,headers={'User-Agent':legacy.USER_AGENT,'Accept':'text/csv'}),timeout=25) as response:
        raw=response.read(500_001)
    if len(raw)>500_000:raise ValueError('ECB response too large')
    reader=csv.DictReader(io.StringIO(raw.decode('utf-8-sig')))
    rows={}
    for row in reader:
        date=row.get('TIME_PERIOD','').strip();value=row.get('OBS_VALUE','').strip()
        if row.get('OBS_STATUS','A') not in ('A',''):continue
        if not date or not legacy.valid_number(value):continue
        datetime.strptime(date,'%Y-%m-%d');rows[date]=float(value)
    if not rows:raise ValueError(f'ECB {currency}/EUR reference-rate table has no valid observations')
    return rows,url

def ecb_usd_jpy_cross():
    """USD/JPY reference cross from ECB JPY/EUR divided by USD/EUR, same date only."""
    jpy,jpy_url=ecb_reference_rate('JPY');usd,usd_url=ecb_reference_rate('USD')
    dates=sorted(set(jpy)&set(usd))
    if not dates:raise ValueError('ECB USD and JPY reference observations do not share a date')
    history=[{'date':date,'value':jpy[date]/usd[date]} for date in dates if usd[date]>0]
    if not history:raise ValueError('ECB USD/EUR denominator is not positive')
    latest=history[-1]
    return {'history':history[-25:],'date':latest['date'],'value':latest['value'],'unit':'JPY per USD',
        'provider':'歐洲中央銀行 ECB｜USD/EUR 與 JPY/EUR 參考匯率同日交叉換算',
        'source':jpy_url+' | '+usd_url,
        'method':'ECB 同日 JPY/EUR ÷ USD/EUR；這是官方參考匯率交叉換算，不是即時外匯成交價。'}

def google_finance_dxy_metric():
    """Read the exact NYICDX ICE Dollar Index quote from Google's public quote page."""
    import html as html_lib
    url='https://www.google.com/finance/quote/NYICDX:INDEXNYSEGIS?hl=en'
    request=Request(url,headers={
        'User-Agent':'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/128 Safari/537.36',
        'Accept':'text/html'
    })
    with urlopen(request,timeout=30) as response:
        status=response.status;content_type=response.headers.get('Content-Type','').lower()
        body=response.read(1_800_001);final_url=response.geturl()
    if status!=200 or 'html' not in content_type or len(body)>1_800_000:
        raise ValueError(f'Google Finance DXY page response invalid: HTTP {status}, {content_type}, {len(body)} bytes')
    final_page=final_url.split('?')[0].rstrip('/')
    allowed_pages={'https://www.google.com/finance/quote/NYICDX:INDEXNYSEGIS','https://www.google.com/finance/beta/quote/NYICDX:INDEXNYSEGIS'}
    if final_page not in allowed_pages:
        raise ValueError(f'Google Finance redirected to unexpected URL: {final_url}')
    page=html_lib.unescape(body.decode('utf-8','replace'))
    canonical=__import__('re').search(r'<link rel="canonical" href="([^"]+)"',page,__import__('re').I)
    if not canonical or canonical.group(1).rstrip('/')!='https://www.google.com/finance/quote/NYICDX:INDEXNYSEGIS':
        raise ValueError('Google Finance canonical symbol is not NYICDX:INDEXNYSEGIS')
    quote_match=__import__('re').search(r"""<div class="gO24Ff">ICE U\.S\. Dollar Index</div>(.{0,4000}?)<span jsname="Pdsbrc"[^>]*><span>([0-9,]+(?:\.[0-9]+)?)</span>""",page,__import__('re').I|__import__('re').S)
    if not quote_match:raise ValueError('Google Finance ICE DXY quote/value pair is absent')
    value=float(quote_match.group(2).replace(',',''))
    if not math.isfinite(value) or not 50<=value<=200:raise ValueError(f'Google Finance DXY value outside sanity range: {value}')
    tail=page[quote_match.end():quote_match.end()+12000]
    time_match=__import__('re').search(r"""<div class="jZZ2de">([^<]+)</div>""",tail,__import__('re').I)
    if not time_match:raise ValueError('Google Finance ICE DXY timestamp is absent')
    raw_time=' '.join(time_match.group(1).replace('\u202f',' ').split())
    parsed=__import__('re').search(r'([A-Za-z]{3})\s+(\d{1,2}),\s*(?:(20\d{2})\s*,?\s*)?(\d{1,2}):(\d{2}):(\d{2})\s*([AP]M)\s+GMT([+-]\d{1,2})',raw_time)
    if not parsed:raise ValueError(f'Google Finance DXY timestamp format unrecognized: {raw_time}')
    current=datetime.now(timezone.utc).date()
    year=int(parsed.group(3) or current.year)
    date=datetime.strptime(f'{parsed.group(1)} {parsed.group(2)} {year}','%b %d %Y').date()
    if (date-current).days>1:date=date.replace(year=year-1)
    elif (current-date).days>330:date=date.replace(year=year+1)
    if (current-date).days<0 or (current-date).days>3:raise ValueError(f'Google Finance ICE DXY quote is stale/future: {date.isoformat()}')
    point={'date':date.isoformat(),'value':value}
    return {'history':[point],'date':point['date'],'value':value,'unit':'指數點',
        'provider':'Google Finance｜NYICDX:INDEXNYSEGIS（ICE U.S. Dollar Index 市場報價）',
        'source':url,
        'method':f'核對 Google Finance canonical NYICDX:INDEXNYSEGIS、頁面名稱 ICE U.S. Dollar Index；頁面報價時間 {raw_time}。這是該指數市場報價，不標作 ICE 官方結算值。'}

def marketwatch_dxy_metric():
    """Read the public delayed ICE DXY quote from MarketWatch's structured page data."""
    import html as html_lib
    url='https://www.marketwatch.com/investing/index/dxy'
    request=Request(url,headers={
        'User-Agent':'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/128 Safari/537.36',
        'Accept':'text/html,application/xhtml+xml'
    })
    with urlopen(request,timeout=30) as response:
        status=response.status;content_type=response.headers.get('Content-Type','').lower()
        body=response.read(1_500_001);final_url=response.geturl()
    if status!=200 or 'html' not in content_type or len(body)>1_500_000:
        raise ValueError(f'MarketWatch DXY page response invalid: HTTP {status}, {content_type}, {len(body)} bytes')
    if final_url.rstrip('/')!='https://www.marketwatch.com/investing/index/dxy':
        raise ValueError(f'MarketWatch redirected to unexpected URL: {final_url}')
    page=html_lib.unescape(body.decode('utf-8','replace'))
    blocks=__import__('re').findall(r"""<script\b[^>]*type=["']application/ld\+json["'][^>]*>(.*?)</script>""",page,__import__('re').I|__import__('re').S)
    quote=None
    for block in blocks:
        try:item=json.loads(block)
        except (json.JSONDecodeError,TypeError):continue
        if isinstance(item,dict) and item.get('tickerSymbol')=='DXY' and 'ICE Futures' in str(item.get('exchange','')) and 'Dollar Index' in str(item.get('name','')):
            quote=item;break
    if quote is None:
        raise ValueError('MarketWatch structured data did not identify ICE U.S. Dollar Index (DXY)')
    value=float(quote.get('price'))
    if not math.isfinite(value) or value<=0:raise ValueError('MarketWatch DXY quote is not a positive finite number')
    raw_time=str(quote.get('quoteTime','')).strip()
    date_parts=raw_time.split()[:3]
    if len(date_parts)!=3:raise ValueError('MarketWatch DXY quote timestamp is missing')
    date=datetime.strptime(' '.join(date_parts),'%b %d, %Y').date().isoformat()
    latest={'date':date,'value':value}
    return {'history':[latest],'date':date,'value':value,'unit':'指數點',
        'provider':'MarketWatch／FactSet｜ICE Futures U.S. DXY 延遲報價（非結算值）',
        'source':url,
        'method':f'讀取 MarketWatch 結構化報價，逐項核對名稱={quote.get("name")}、代碼={quote.get("tickerSymbol")}、交易所={quote.get("exchange")}；來源時間={raw_time}（美東頁面時間），頁面標示延遲報價。僅為延遲市場報價，不是 ICE 官方結算值。'}

def yahoo_chart_metric(sid):
    """Fetch a keyless Yahoo chart series without changing its market definition."""
    symbols={'ICE_DXY':([('^NYICDX','query1.finance.yahoo.com'),('DX-Y.NYB','query2.finance.yahoo.com'),('^NYICDX','query2.finance.yahoo.com')],'指數點'),
             'XAU':([('XAUUSD=X','query1.finance.yahoo.com'),('XAUUSD=X','query2.finance.yahoo.com')],'美元/金衡盎司')}
    if sid not in symbols:raise ValueError(f'unsupported Yahoo chart metric: {sid}')
    candidates,unit=symbols[sid];failures=[];response_data=None;symbol=None;url=None
    for symbol_candidate,host in candidates:
        candidate_url=f'https://{host}/v8/finance/chart/{symbol_candidate}?interval=1d&range=1mo'
        request=Request(candidate_url,headers={'User-Agent':'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/128 Safari/537.36','Accept':'application/json'})
        try:
            with urlopen(request,timeout=25) as response:
                content_type=response.headers.get('Content-Type','').lower();body=response.read(500_001)
            if len(body)>500_000:raise ValueError('Yahoo chart response too large')
            if 'json' not in content_type:raise ValueError(f'Yahoo chart expected JSON; got {content_type or "unknown content type"}')
            response_data=json.loads(body.decode('utf-8-sig'))
            result=(response_data.get('chart') or {}).get('result')
            if not isinstance(result,list) or not result:raise ValueError(f'Yahoo chart has no {symbol_candidate} observations')
            symbol=symbol_candidate;url=candidate_url;break
        except Exception as error:
            failures.append(f'{host}/{symbol_candidate}: {error}')
    if response_data is None:
        failure='All Yahoo no-key endpoints failed: '+'; '.join(failures)
        if sid=='ICE_DXY':
            for fallback in (google_finance_dxy_metric,marketwatch_dxy_metric):
                try:return fallback()
                except Exception as error:failure+=f'; {fallback.__name__} failed: {error}'
        raise ValueError(failure)
    result=(response_data.get('chart') or {}).get('result')
    item=result[0];timestamps=item.get('timestamp') or [];quotes=((item.get('indicators') or {}).get('quote') or [{}])[0];closes=quotes.get('close') or []
    points=[]
    for timestamp,value in zip(timestamps,closes):
        if not isinstance(timestamp,(int,float)) or not isinstance(value,(int,float)) or not math.isfinite(value) or value<=0:continue
        date=datetime.fromtimestamp(timestamp,timezone.utc).date().isoformat();points.append({'date':date,'value':float(value)})
    points=sorted({p['date']:p for p in points}.values(),key=lambda p:p['date'])
    if not points:raise ValueError(f'Yahoo chart returned no numeric close for {symbol}')
    latest=points[-1]
    return {'history':points[-20:],'date':latest['date'],'value':latest['value'],'unit':unit,
        'provider':f'Yahoo Finance｜{symbol} ICE 日資料（延遲行情）' if sid=='ICE_DXY' else f'Yahoo Finance｜{symbol} 日資料（延遲行情）','source':url,
        'method':'Yahoo Finance chart 最後一筆有效日收盤；觀測日為原始 Unix timestamp 的 UTC 日期，並依序列時效門檻驗證。'}

def gold_api_metric():
    """Fetch the public USD/XAU spot quote; keep provider and timestamp explicit."""
    url='https://api.gold-api.com/price/XAU'
    request=Request(url,headers={'User-Agent':legacy.USER_AGENT,'Accept':'application/json'})
    with urlopen(request,timeout=25) as response:
        content_type=response.headers.get('Content-Type','').lower();body=response.read(200_001)
    if len(body)>200_000:raise ValueError('Gold API response too large')
    if 'json' not in content_type:raise ValueError(f'Gold API expected JSON; got {content_type or "unknown content type"}')
    data=json.loads(body.decode('utf-8-sig'))
    if data.get('symbol')!='XAU' or (data.get('currency') and data.get('currency')!='USD'):
        raise ValueError('Gold API symbol/currency mismatch; expected XAU quoted in USD')
    value=data.get('price')
    if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value) or value<=0:
        raise ValueError('Gold API price is not a positive numeric value')
    updated=data.get('updatedAt') or data.get('updated_at') or data.get('timestamp')
    if not isinstance(updated,str):raise ValueError('Gold API has no ISO timestamp')
    try:stamp=datetime.fromisoformat(updated.replace('Z','+00:00'))
    except ValueError as error:raise ValueError('Gold API timestamp is not ISO format') from error
    if stamp.tzinfo is None:raise ValueError('Gold API timestamp has no timezone')
    date=stamp.astimezone(timezone.utc).date().isoformat()
    return {'history':[{'date':date,'value':float(value)}],'date':date,'value':float(value),'unit':'美元/金衡盎司',
        'provider':'Gold API｜XAU/USD 現貨參考價（第三方；非官方定盤價）','source':url,
        'method':f'來源回傳 XAU/USD 報價 {value}，更新時間 {stamp.isoformat()}；不是 LBMA 定盤價或即時交易所成交價。'}

def nyfed_repo_metric():
    """Sum New York Fed repo operation accepted amounts by operation date."""
    url='https://markets.newyorkfed.org/api/rp/repo/all/results/last/8.json'
    request=Request(url,headers={'User-Agent':legacy.USER_AGENT,'Accept':'application/json'})
    with urlopen(request,timeout=25) as response:
        content_type=response.headers.get('Content-Type','').lower();body=response.read(1_000_001)
    if len(body)>1_000_000:raise ValueError('NY Fed repo response too large')
    if 'json' not in content_type:raise ValueError(f'NY Fed repo expected JSON; got {content_type or "unknown content type"}')
    payload=json.loads(body.decode('utf-8-sig'));operations=(payload.get('repo') or {}).get('operations')
    if not isinstance(operations,list):raise ValueError('NY Fed repo response has no operations array')
    totals={}
    for op in operations:
        if not isinstance(op,dict) or op.get('auctionStatus')!='Results':continue
        date=op.get('operationDate')
        if not isinstance(date,str):continue
        try:datetime.strptime(date,'%Y-%m-%d')
        except ValueError:continue
        raw=op.get('totalAmtAccepted')
        amount=float(raw) if legacy.valid_number(str(raw or '')) else float('nan')
        if not math.isfinite(amount) and isinstance(op.get('details'),list):
            pieces=[float(d.get('amtAccepted')) for d in op['details'] if isinstance(d,dict) and legacy.valid_number(str(d.get('amtAccepted') or ''))]
            if pieces:amount=sum(pieces)
        if not math.isfinite(amount) or amount<0:continue
        totals[date]=totals.get(date,0)+amount
    history=[{'date':date,'value':amount/1e9} for date,amount in sorted(totals.items())]
    if not history:raise ValueError('NY Fed repo operations contain no valid result amounts')
    latest=history[-1]
    return {'history':history[-8:],'date':latest['date'],'value':latest['value'],'unit':'十億美元',
        'provider':'紐約聯邦準備銀行｜Repo Operations 官方 JSON','source':url,
        'method':f'同一操作日已公布 Repo 操作 accepted amount 合計 ÷ 1,000,000,000；觀測日 {latest["date"]}；與單一 RPONTSYD 序列口徑分開。'}

def nyfed_srp_metric():
    """Select the New York Fed's overnight full-allotment Standing Repo operations."""
    url='https://markets.newyorkfed.org/api/rp/repo/all/results/last/8.json'
    request=Request(url,headers={'User-Agent':legacy.USER_AGENT,'Accept':'application/json'})
    with urlopen(request,timeout=25) as response:
        content_type=response.headers.get('Content-Type','').lower();body=response.read(1_000_001)
    if len(body)>1_000_000:raise ValueError('NY Fed repo response too large')
    if 'json' not in content_type:raise ValueError(f'NY Fed repo expected JSON; got {content_type or "unknown content type"}')
    payload=json.loads(body.decode('utf-8-sig'));operations=(payload.get('repo') or {}).get('operations')
    if not isinstance(operations,list):raise ValueError('NY Fed repo response has no operations array')
    totals={}
    for op in operations:
        if (not isinstance(op,dict) or op.get('auctionStatus')!='Results'
                or op.get('operationMethod')!='Full Allotment' or op.get('term')!='Overnight'
                or not isinstance(op.get('operationDate'),str) or op['operationDate']<'2025-12-11'):
            continue
        date=op['operationDate']
        try:datetime.strptime(date,'%Y-%m-%d')
        except ValueError:continue
        raw=op.get('totalAmtAccepted')
        if legacy.valid_number(str(raw if raw is not None else '')):
            accepted=float(raw)
        elif isinstance(op.get('details'),list):
            pieces=[float(d['amtAccepted']) for d in op['details'] if isinstance(d,dict)
                    and legacy.valid_number(str(d.get('amtAccepted') if d.get('amtAccepted') is not None else ''))]
            if not pieces:continue
            accepted=sum(pieces)
        else:
            continue
        if not math.isfinite(accepted) or accepted<0:continue
        totals[date]=totals.get(date,0)+accepted
    history=[{'date':date,'value':amount/1e9} for date,amount in sorted(totals.items())]
    if not history:raise ValueError('NY Fed results contain no identifiable overnight Full Allotment Standing Repo operations')
    latest=history[-1]
    return {'history':history[-8:],'date':latest['date'],'value':latest['value'],'unit':'十億美元',
        'provider':'紐約聯邦準備銀行｜Standing Repo（Full Allotment 隔夜操作）官方 JSON',
        'source':url,
        'method':f'僅合計 operationMethod=Full Allotment、term=Overnight 且已公布 Results 的操作；原始 accepted 美元 ÷ 1,000,000,000；觀測日 {latest["date"]}。零承作仍保留為有效 0；不含一般 Repo／Reverse Repo。'}

def eia_commercial_crude_stocks():
    """Parse the public EIA history table; keep the dashboard's million-barrel unit."""
    url='https://www.eia.gov/dnav/pet/hist/LeafHandler.ashx?f=W&n=PET&s=WCESTUS1'
    return eia_crude_from_page(legacy.http_text(url),url)

def eia_release_dates(page):
    """EIA 頁面底部寫「Release Date: 10/21/2026」「Next Release Date: 10/28/2026」；網站用它判斷有效期（到下一期發布日）。"""
    import re
    def find(pattern):
        m=re.search(pattern,page)
        if not m:return None
        month,day,year=map(int,m.groups())
        try:return datetime(year,month,day).strftime('%Y-%m-%d')
        except ValueError:return None
    return find(r'(?<!Next )Release Date:\s*(\d{1,2})/(\d{1,2})/(\d{4})'),find(r'Next Release Date:\s*(\d{1,2})/(\d{1,2})/(\d{4})')

def eia_crude_from_page(page,url):
    import hashlib
    parser=legacy.TableParser();parser.feed(page)
    months={'Jan':1,'Feb':2,'Mar':3,'Apr':4,'May':5,'Jun':6,'Jul':7,'Aug':8,'Sep':9,'Oct':10,'Nov':11,'Dec':12}
    points=[]
    for cells in parser.rows:
        if not cells:continue
        match=__import__('re').search(r'\b(20\d{2})-([A-Za-z]{3})\b',cells[0])
        if not match or match[2] not in months:continue
        year=int(match[1])
        for i in range(1,len(cells)-1,2):
            day=__import__('re').fullmatch(r'\s*(\d{2})/(\d{2})\s*',cells[i])
            value=cells[i+1].strip().replace(',','')
            if not day or not legacy.valid_number(value):continue
            month,dom=map(int,day.groups())
            try:date=f'{year:04d}-{month:02d}-{dom:02d}';datetime.strptime(date,'%Y-%m-%d')
            except ValueError:continue
            points.append({'date':date,'value':float(value)/1000,'raw':int(float(value))})
    points=sorted({p['date']:p for p in points}.values(),key=lambda p:p['date'])
    if not points:raise ValueError('EIA WCESTUS1 history table contains no weekly observations')
    latest=points[-1];release,next_release=eia_release_dates(page)
    entry={'history':[{'date':p['date'],'value':p['value']} for p in points[-20:]],'date':latest['date'],'value':latest['value'],'unit':'百萬桶',
        'provider':'U.S. Energy Information Administration｜WCESTUS1',
        'source':url,'method':'EIA 官方週資料表；原始千桶除以 1,000 轉為百萬桶，不含 SPR。',
        'raw_thousand_barrels':latest['raw'],'page_sha256':hashlib.sha256(page.encode('utf-8')).hexdigest()}
    # 發布日必須在觀測日後 0～10 天、下一期在發布日後 1～14 天，否則不寫（網站改用 EIA 排程推算並標明）。
    if release:
        gap=(datetime.strptime(release,'%Y-%m-%d')-datetime.strptime(latest['date'],'%Y-%m-%d')).days
        if 0<=gap<=10:
            entry['release_date']=release
            if next_release and 1<=(datetime.strptime(next_release,'%Y-%m-%d')-datetime.strptime(release,'%Y-%m-%d')).days<=14:entry['next_release_date']=next_release
    return entry

def twse_open_data_metric(metric):
    """Read one validated field from the exchange's no-key daily market CSV."""
    url='https://www.twse.com.tw/exchangeReport/FMTQIK?response=open_data'
    fields={'TWSE_TAIEX':('發行量加權股價指數','點',1.0),
            'TWSE_TOTAL_TRADE_VALUE':('成交金額','億元',100_000_000.0)}
    if metric not in fields:raise ValueError(f'unsupported TWSE market metric: {metric}')
    token,unit,divisor=fields[metric]
    request=Request(url,headers={'User-Agent':legacy.USER_AGENT,'Accept':'text/csv,application/csv;q=0.9,*/*;q=0.8'})
    with urlopen(request,timeout=25) as response:
        content_type=response.headers.get('Content-Type','').lower()
        body=response.read(1_000_001)
    if len(body)>1_000_000:raise ValueError('TWSE market CSV too large')
    if 'csv' not in content_type:raise ValueError(f'TWSE expected CSV; got {content_type or "unknown content type"}')
    try:text=body.decode('utf-8-sig')
    except UnicodeDecodeError:text=body.decode('cp950')
    if '<html' in text[:1000].lower():raise ValueError('TWSE returned HTML challenge, not CSV')
    rows=list(csv.reader(io.StringIO(text)))
    def clean(value):return str(value or '').strip().lstrip('\ufeff').replace(',','')
    header_index=None;date_col=index_col=None
    for i,cells in enumerate(rows):
        normalized=[clean(cell) for cell in cells]
        date_col=next((j for j,v in enumerate(normalized) if v in ('日期','資料日期','Date')),None)
        value_col=next((j for j,v in enumerate(normalized) if token in v),None)
        if date_col is not None and value_col is not None:
            header_index=i;break
    if header_index is None:raise ValueError(f'TWSE FMTQIK CSV lacks date and {token} columns')
    points=[]
    for cells in rows[header_index+1:]:
        if max(date_col,value_col)>=len(cells):continue
        raw_date=clean(cells[date_col]);raw_value=clean(cells[value_col])
        if not legacy.valid_number(raw_value):continue
        date=legacy.parse_roc_date(raw_date)
        if not date:continue
        datetime.strptime(date,'%Y-%m-%d')
        value=float(raw_value)/divisor
        if value<=0:continue
        points.append({'date':date,'value':value})
    points.sort(key=lambda point:point['date'])
    if points:
        latest=points[-1]
        return {'history':points[-20:],'date':latest['date'],'value':latest['value'],'unit':unit,
            'provider':'臺灣證券交易所｜政府資料開放平台每日市場成交資訊 CSV',
            'source':url,'method':f'TWSE 官方每日市場統計原始 CSV；直接讀取「{token}」欄位，成交金額以新臺幣元換算億元。'}
    sample=repr(rows[:6])[:1000]
    raise ValueError(f'TWSE FMTQIK CSV has no valid TAIEX observation; sample={sample}')

def twse_credit_metric(metric,date):
    """Read one official aggregate field from the TWSE daily summary HTML."""
    compact=date.replace('-','')
    url=f'https://www.twse.com.tw/exchangeReport/MI_MARGN?date={compact}&response=html'
    html=legacy.http_text(url)
    date_match=__import__('re').search(r'(\d{3})\s*年\s*(\d{1,2})\s*月\s*(\d{1,2})\s*日',html)
    observed=f'{int(date_match[1])+1911:04d}-{int(date_match[2]):02d}-{int(date_match[3]):02d}' if date_match else None
    if observed!=date:raise ValueError(f'TWSE credit observation date mismatch: requested {date}, returned {observed or "missing"}')
    parser=legacy.TableParser();parser.feed(html)
    data={}
    for cells in parser.rows:
        if not cells:continue
        label=''.join(str(cells[0]).split())
        numbers=[]
        for cell in cells[1:]:
            raw=str(cell).replace(',','').strip()
            if legacy.valid_number(raw):numbers.append(float(raw))
        if label and len(numbers)>=5:data[label]=numbers
    mapping={
      'TWSE_MARGIN_BALANCE_NTD':('融資金額(仟元)', '億元', lambda p:p[-1]/100000),
      'TWSE_MARGIN_CHANGE_NTD':('融資金額(仟元)', '億元', lambda p:(p[-1]-p[-2])/100000),
      'TWSE_MARGIN_BALANCE_UNITS':('融資(交易單位)', '張', lambda p:p[-1]),
      'TWSE_SHORT_BALANCE':('融券(交易單位)', '張', lambda p:p[-1]),
      'TWSE_SHORT_CHANGE':('融券(交易單位)', '張', lambda p:p[-1]-p[-2]),
    }
    if metric not in mapping:raise ValueError(f'unsupported TWSE credit metric: {metric}')
    label,unit,calculate=mapping[metric]
    selected=next((values for key,values in data.items() if key==label),None)
    if not selected:raise ValueError(f'TWSE credit HTML lacks aggregate row {label}; sample={repr(parser.rows[:12])[:1200]}')
    value=calculate(selected)
    if not math.isfinite(value):raise ValueError(f'TWSE credit HTML produced nonfinite {metric}')
    return {'history':[{'date':date,'value':value}],'date':date,'value':value,'unit':unit,
        'provider':'臺灣證券交易所｜信用交易統計（MI_MARGN）官方頁面',
        'source':url,'method':f'{label} 欄位；{unit}；日增減以今日餘額減前日餘額計算。'}

def twse_market_breadth(reference_date):
    """Calculate TWSE-listed advance share from the official no-key daily stock CSV."""
    url='https://www.twse.com.tw/exchangeReport/STOCK_DAY_ALL?response=open_data'
    request=Request(url,headers={'User-Agent':legacy.USER_AGENT,'Accept':'text/csv,application/csv;q=0.9,*/*;q=0.8'})
    with urlopen(request,timeout=25) as response:
        content_type=response.headers.get('Content-Type','').lower();body=response.read(8_000_001)
    if len(body)>8_000_000:raise ValueError('TWSE daily stock CSV too large')
    if 'csv' not in content_type:raise ValueError(f'TWSE expected daily-stock CSV; got {content_type or "unknown content type"}')
    try:text=body.decode('utf-8-sig')
    except UnicodeDecodeError:text=body.decode('cp950')
    if '<html' in text[:1000].lower():raise ValueError('TWSE returned HTML challenge, not CSV')
    rows=list(csv.reader(io.StringIO(text)))
    clean=lambda x:str(x or '').strip().lstrip('\ufeff')
    header=None;date_col=change_col=None
    for i,cells in enumerate(rows):
        fields=[clean(x) for x in cells]
        date_col=next((j for j,x in enumerate(fields) if x in ('Date','日期','資料日期')),None)
        change_col=next((j for j,x in enumerate(fields) if x in ('Change','漲跌價差','漲跌')),None)
        code_col=next((j for j,x in enumerate(fields) if x in ('Code','證券代號','股票代號')),None)
        if date_col is not None and change_col is not None and code_col is not None:header=i;break
    if header is None:raise ValueError(f'TWSE stock CSV lacks date/code/change columns; sample={repr(rows[:5])[:1000]}')
    observations=[]
    for cells in rows[header+1:]:
        if max(date_col,change_col,code_col)>=len(cells):continue
        code=clean(cells[code_col]);date=legacy.parse_roc_date(clean(cells[date_col]))
        raw=clean(cells[change_col]).replace(',','').replace('＋','+').replace('－','-').replace('−','-')
        if not code or not date:continue
        if date!=reference_date:continue
        try:value=float(raw.replace('+',''))
        except ValueError:continue
        if math.isfinite(value):observations.append(value)
    if not observations:raise ValueError('TWSE stock CSV has no parseable rows for the official market date')
    advances=sum(value>0 for value in observations);declines=sum(value<0 for value in observations);unchanged=sum(value==0 for value in observations);moving=advances+declines
    if moving<100:raise ValueError(f'TWSE market breadth sample too small: {len(observations)} securities')
    value=advances/moving*100
    return {'history':[{'date':reference_date,'value':value}],'date':reference_date,'value':value,'unit':'%',
        'advancers':advances,'decliners':declines,'unchanged':unchanged,'included':len(observations),
        'provider':'臺灣證券交易所｜政府資料開放平台 STOCK_DAY_ALL CSV',
        'source':url,'method':f'上市證券上漲占比 = 上漲 {advances} ÷（上漲 {advances} + 下跌 {declines}）× 100%；平盤 {unchanged} 家不放入分母。交易日與同日官方 FMTQIK 核對。'}

TWSE_SECTOR_LABELS={'TWSE_ELECTRONIC':'電子工業類指數','TWSE_SEMICONDUCTOR':'半導體類指數',
                    'TWSE_FINANCIAL':'金融保險類指數','TWSE_SHIPPING':'航運類指數','TWSE_STEEL':'鋼鐵類指數'}

def twse_sector_from_daily_report(target,reference_date):
    """證交所「每日收盤行情－指數」日報（rwd MI_INDEX type=IND，指定日期）。
    2026-10-27 起 OpenAPI 的 MI_INDEX 停在 10-22（實測 10-28 03:20 仍是 10-22），日報頁同時已有 10-27；改以日報為主。"""
    compact=reference_date.replace('-','')
    url=f'https://www.twse.com.tw/rwd/zh/afterTrading/MI_INDEX?date={compact}&type=IND&response=json'
    request=Request(url,headers={'User-Agent':legacy.USER_AGENT,'Accept':'application/json'})
    with urlopen(request,timeout=25) as response:
        body=response.read(2_000_001)
    if len(body)>2_000_000:raise ValueError('TWSE sector daily report too large')
    payload=json.loads(body.decode('utf-8-sig'))
    if str(payload.get('stat','')).upper()!='OK':raise ValueError(f'TWSE sector daily report stat {payload.get("stat")!r}')
    if str(payload.get('date',''))!=compact:raise ValueError(f'TWSE sector daily report date {payload.get("date")!r} does not match TAIEX {reference_date}')
    for table in payload.get('tables') or []:
        fields=table.get('fields') or []
        if not fields or fields[0] not in ('指數',) or '收盤指數' not in fields:continue
        close_at=fields.index('收盤指數')
        for row in table.get('data') or []:
            if not isinstance(row,list) or not row or str(row[0]).strip()!=target:continue
            raw=str(row[close_at]).replace(',','').strip()
            if not legacy.valid_number(raw):raise ValueError(f'TWSE {target} has no numeric close')
            value=float(raw)
            if value<=0:raise ValueError(f'TWSE {target} close is not positive')
            return {'history':[{'date':reference_date,'value':value}],'date':reference_date,'value':value,'unit':'點',
                'provider':f'臺灣證券交易所｜{target} 每日收盤行情（指數）','source':url,
                'method':f'TWSE 每日收盤行情 MI_INDEX（type=IND）價格指數表的收盤指數；觀測日 {reference_date}，與加權指數同日。'}
    raise ValueError(f'TWSE sector daily report has no {target} row')

def twse_sector_from_openapi(target,reference_date):
    """OpenAPI MI_INDEX（只留作備援；常落後日報數天）。"""
    url='https://openapi.twse.com.tw/v1/exchangeReport/MI_INDEX'
    request=Request(url,headers={'User-Agent':legacy.USER_AGENT,'Accept':'application/json'})
    with urlopen(request,timeout=25) as response:
        content_type=response.headers.get('Content-Type','').lower();body=response.read(2_000_001)
    if len(body)>2_000_000:raise ValueError('TWSE sector response too large')
    if 'json' not in content_type:raise ValueError(f'TWSE sector expected JSON; got {content_type or "unknown content type"}')
    payload=json.loads(body.decode('utf-8-sig'))
    if not isinstance(payload,list):raise ValueError('TWSE sector response is not a JSON list')
    for item in payload:
        if not isinstance(item,dict) or item.get('指數')!=target:continue
        date=legacy.parse_roc_date(item.get('日期'))
        raw=str(item.get('收盤指數','')).replace(',','').strip()
        if date!=reference_date:raise ValueError(f'TWSE {target} date {date or "missing"} does not match TAIEX {reference_date}')
        if not legacy.valid_number(raw):raise ValueError(f'TWSE {target} has no numeric close')
        value=float(raw)
        if value<=0:raise ValueError(f'TWSE {target} close is not positive')
        return {'history':[{'date':date,'value':value}],'date':date,'value':value,'unit':'點',
            'provider':f'臺灣證券交易所｜{target} 官方日指數','source':url,
            'method':f'TWSE MI_INDEX 官方日指數收盤值；觀測日 {date}，與加權指數同日。'}
    raise ValueError(f'TWSE MI_INDEX has no {target} row')

def twse_sector_metric(metric,reference_date):
    """Read a TWSE official sector-index close and require the TAIEX date（日報為主，OpenAPI 備援；兩者都要同日）。"""
    if metric not in TWSE_SECTOR_LABELS:raise ValueError(f'unsupported TWSE sector metric: {metric}')
    target=TWSE_SECTOR_LABELS[metric]
    try:
        return twse_sector_from_daily_report(target,reference_date)
    except Exception as daily_error:  # noqa: BLE001
        try:
            return twse_sector_from_openapi(target,reference_date)
        except Exception as api_error:  # noqa: BLE001
            raise ValueError(f'daily report: {str(daily_error)[:160]}; OpenAPI: {str(api_error)[:160]}') from api_error

def twse_daytrade_metric(reference_date):
    """Read the TWSE TWTB4U market turnover share for an already verified session."""
    compact=reference_date.replace('-','')
    url=f'https://www.twse.com.tw/exchangeReport/TWTB4U?response=json&date={compact}&selectType=All'
    request=Request(url,headers={'User-Agent':legacy.USER_AGENT,'Accept':'application/json','Referer':'https://www.twse.com.tw/zh/trading/day-trading.html'})
    with urlopen(request,timeout=25) as response:
        content_type=response.headers.get('Content-Type','').lower();body=response.read(2_000_001)
    if len(body)>2_000_000:raise ValueError('TWSE TWTB4U response too large')
    if 'json' not in content_type:raise ValueError(f'TWSE TWTB4U expected JSON; got {content_type or "unknown content type"}')
    payload=json.loads(body.decode('utf-8-sig'))
    if not isinstance(payload,dict) or (payload.get('stat') and payload.get('stat')!='OK'):
        raise ValueError(f'TWSE TWTB4U status: {payload.get("stat") if isinstance(payload,dict) else "invalid JSON object"}')
    tables=payload.get('tables') if isinstance(payload.get('tables'),list) else []
    table=next((t for t in tables if isinstance(t,dict) and isinstance(t.get('fields'),list)
                and any('當日沖銷交易總成交股數占市場比重' in str(field) for field in t['fields'])),None)
    fields=table.get('fields') if table else payload.get('fields')
    records=table.get('data') if table else payload.get('data')
    if not isinstance(fields,list) or not isinstance(records,list) or not records:
        raise ValueError('TWSE TWTB4U summary table/fields/data missing')
    record=records[0]
    if isinstance(record,list):record=dict(zip(map(str,fields),record))
    if not isinstance(record,dict):raise ValueError('TWSE TWTB4U summary row format mismatch')
    def value_for(fragment):
        key=next((str(k) for k in record if fragment in str(k)),None)
        if key is None:return None
        raw=str(record[key]).replace(',','').replace('%','').strip()
        return float(raw) if legacy.valid_number(raw) else None
    share=value_for('當日沖銷交易總成交股數占市場比重')
    day_shares=value_for('當日沖銷交易總成交股數')
    if share is None or not 0<=share<=100:raise ValueError('TWSE TWTB4U day-trade market share invalid')
    if day_shares is None or day_shares<=0:raise ValueError('TWSE TWTB4U day-trade share volume invalid')
    observed=payload.get('date')
    if observed:
        parsed=legacy.parse_roc_date(observed)
        if parsed and parsed!=reference_date:raise ValueError(f'TWSE TWTB4U date mismatch: {parsed} vs {reference_date}')
    return {'history':[{'date':reference_date,'value':share}],'date':reference_date,'value':share,'unit':'%',
        'dayTradeShares':day_shares,'provider':'臺灣證券交易所｜TWTB4U 官方當沖統計','source':url,
        'method':f'TWTB4U 官方當沖成交量占市場比重 {share:.2f}%；當沖成交股數 {day_shares:.0f}；觀測日 {reference_date}。'}

def process_tasks(tasks,current,now):
    """Fetch every independent metric; keep failed fields missing/stale and report each one."""
    failures=[]
    for sid,days,fetcher in tasks:
        try:
            item=fetcher()
            if 'history' not in item:item['history']=[{'date':item['date'],'value':item['value']}]
            validate(item,days,sid)
            prior=current.get(sid)
            if prior and prior.get('history') and prior['history'][-1]['date']>item['history'][-1]['date']:
                raise ValueError('Refuse backward observation')
            current[sid]={**item,'status':'ok','fetched_at':now,'max_age_days':days}
            point=item['history'][-1]
            print(f"PASS {sid} {point['date']} {point['value']}",flush=True)
        except Exception as exc:
            failure={'id':sid,'reason':str(exc)}
            failures.append(failure)
            if sid in current and current[sid].get('history'):
                current[sid].update(status='stale',error=str(exc))
            else:
                current[sid]={'history':[],'status':'missing','fetched_at':now,
                              'max_age_days':days,'error':str(exc)}
            print(f"BLOCK {sid}: {exc}",flush=True)
    return failures


def main():
    old=json.loads(OUT.read_text()) if OUT.exists() else {'series':{}}
    if not isinstance(old,dict) or not isinstance(old.get('series'),dict):raise ValueError('Invalid prior snapshot')
    now=datetime.now(timezone.utc).isoformat(); current={}
    for key,entry in old['series'].items():current[key]={**entry,'status':'stale','error':'本輪尚未驗證'}
    tasks=[(sid,days,lambda sid=sid:fred_csv(sid)) for sid,days in SPECS]
    def get_ndc():
        try:return legacy.fetch_ndc()
        except Exception as live_error:
            try:return ndc_open_data_metric()
            except Exception as dataset_error:
                raise ValueError(f'NDC JSON/chart unavailable ({live_error}); official open-data ZIP unavailable ({dataset_error})') from dataset_error
    # 外銷訂單：網站 2026-10-25 起改用國發會擴散指數、不讀本快照；經濟部頁面每輪 403，不再抓，也不保留舊值。
    current.pop('TW_EXPORT_ORDERS',None)
    tasks += [('TPEX_BREADTH',5,lambda:legacy.tpex_metric(legacy.http_json(legacy.TPEX_URL))),
              ('TW_NDC_SIGNAL',120,get_ndc),
              # 央行約每月 25 日公布前一月；觀測月起最長約 85 天才有下一筆，給 95 天。
              ('TW_M1B_M2',95,cbc_money_supply_metric)]
    def additional_source(sid):
        if sid=='DEXJPUS':return ecb_usd_jpy_cross()
        if sid=='WCESTUS1':return eia_commercial_crude_stocks()
        if sid in ('ICE_DXY','XAU'):return yahoo_chart_metric(sid)
        if sid=='VIXCLS':return vix_metric()
        return fred_csv(sid)
    tasks += [(sid,days,lambda sid=sid:additional_source(sid)) for sid,days in MORE_SPECS]
    def current_market_date():
        anchor=current.get('TWSE_TAIEX')
        if not anchor or anchor.get('status')!='ok' or anchor.get('fetched_at')!=now:
            raise ValueError('same-session TWSE metric blocked: TAIEX anchor was not validated in this run')
        return anchor['history'][-1]['date']
    tasks += [('TWSE_TAIEX',5,lambda:twse_open_data_metric('TWSE_TAIEX')),
              ('TWSE_TOTAL_TRADE_VALUE',5,lambda:twse_open_data_metric('TWSE_TOTAL_TRADE_VALUE')),
              ('TWSE_BREADTH',5,lambda:twse_market_breadth(current_market_date())),
              ('TWSE_ELECTRONIC',5,lambda:twse_sector_metric('TWSE_ELECTRONIC',current_market_date())),
              ('TWSE_SEMICONDUCTOR',5,lambda:twse_sector_metric('TWSE_SEMICONDUCTOR',current_market_date())),
              ('TWSE_FINANCIAL',5,lambda:twse_sector_metric('TWSE_FINANCIAL',current_market_date())),
              ('TWSE_SHIPPING',5,lambda:twse_sector_metric('TWSE_SHIPPING',current_market_date())),
              ('TWSE_STEEL',5,lambda:twse_sector_metric('TWSE_STEEL',current_market_date())),
              ('TWSE_DAYTRADE',5,lambda:twse_daytrade_metric(current_market_date())),
              ('TWSE_MARGIN_BALANCE_NTD',5,lambda:twse_credit_metric('TWSE_MARGIN_BALANCE_NTD',current_market_date())),
              ('TWSE_MARGIN_CHANGE_NTD',5,lambda:twse_credit_metric('TWSE_MARGIN_CHANGE_NTD',current_market_date())),
              ('TWSE_MARGIN_BALANCE_UNITS',5,lambda:twse_credit_metric('TWSE_MARGIN_BALANCE_UNITS',current_market_date())),
              ('TWSE_SHORT_BALANCE',5,lambda:twse_credit_metric('TWSE_SHORT_BALANCE',current_market_date())),
              ('TWSE_SHORT_CHANGE',5,lambda:twse_credit_metric('TWSE_SHORT_CHANGE',current_market_date())),
              ('XAU',3,lambda:gold_api_metric()),
              ('NYFED_REPO',5,lambda:nyfed_repo_metric()),
              ('NYFED_SRP',5,lambda:nyfed_srp_metric()),
              ('ICE_DXY',3,lambda:yahoo_chart_metric('ICE_DXY'))]
    failures=process_tasks(tasks,current,now)
    snapshot={'schema_version':1,'generated_at':now,'series':current,
        'blocked_at':failures[0] if failures else None,'failures':failures,
        'coverage':{'usable':sum(x['status']=='ok' for x in current.values()),'expected':len(tasks)}}
    OUT.parent.mkdir(exist_ok=True)
    if any(x.get('history') for x in current.values()):OUT.write_text(json.dumps(snapshot,ensure_ascii=False,indent=2))
    else:raise RuntimeError('No valid new or prior data; refusing empty publication')
    if os.environ.get('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'],'a') as h:
            h.write(f"## No-key sequential verification\nUsable: {snapshot['coverage']['usable']}/{len(tasks)}\n\n")
            for sid,e in current.items():
                point=e['history'][-1] if e.get('history') else None
                rendered=f"{point['date']} = {point['value']}" if point else "無有效觀測"
                h.write(f"- {sid}: {rendered} ({e['status']}){'; '+e.get('error','') if e.get('error') else ''}\n")
            if failures:
                h.write(f"\nBlocked indicators: {len(failures)}; later independent indicators were still checked.\n")
                for failure in failures:h.write(f"- {failure['id']}: {failure['reason']}\n")
    if failures:print(f"::warning::{len(failures)} indicator(s) remain missing or stale; other independent sources continued.")

if __name__=='__main__':main()
