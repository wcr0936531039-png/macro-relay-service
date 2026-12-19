import datetime as dt
import unittest
from check_us_sector_snapshot import TICKERS
from us_market_calendar import is_session
from us_sector_retain_guard import retain_reason

NOW=dt.datetime(2026,12,16,2,44,tzinfo=dt.timezone.utc)   # the 12-16 failed run: 12-15 close is due

def snapshot(end,generated='2026-12-15T23:50:00+00:00'):
    days=[]
    day=dt.date.fromisoformat(end)
    while len(days)<21:
        if is_session(day):days.append(day.isoformat())
        day-=dt.timedelta(days=1)
    rows=[{'date':d,'close':100+i} for i,d in enumerate(reversed(days))]
    return {'schema_version':1,'generated_at':generated,'histories':{t:list(rows) for t in TICKERS},
            'status':{t:{'status':'ok','observed_at':end} for t in TICKERS}}

class RetainGuardTests(unittest.TestCase):
    def test_older_fetch_keeps_current_publication(self):
        self.assertIsNone(retain_reason(snapshot('2026-12-14','2026-12-16T02:44:00+00:00'),snapshot('2026-12-15'),NOW))
    def test_stale_publication_still_fails(self):
        reason=retain_reason(snapshot('2026-12-14','2026-12-16T02:44:00+00:00'),snapshot('2026-12-14','2026-12-15T01:00:00+00:00'),NOW)
        self.assertTrue(reason.startswith('PUBLISHED_NOT_CURRENT:'))
        self.assertIn('LATEST_SESSION_MISSING',reason)
    def test_broken_fetch_of_same_day_keeps_current_publication(self):
        candidate=snapshot('2026-12-15','2026-12-16T02:44:00+00:00')
        candidate['histories']['SPY'][0]['close']=float('nan')
        self.assertIsNone(retain_reason(candidate,snapshot('2026-12-15'),NOW))
    def test_partly_lagging_fetch_keeps_current_publication(self):
        # the 12-18 02:39 UTC run: XLC and XLRE stopped at 12-16, the rest and main had 12-17
        now=dt.datetime(2026,12,18,2,39,tzinfo=dt.timezone.utc)
        candidate=snapshot('2026-12-17','2026-12-18T02:39:00+00:00')
        for ticker in ('XLC','XLRE'):
            candidate['histories'][ticker]=candidate['histories'][ticker][:-1]
            candidate['status'][ticker]['observed_at']='2026-12-16'
        self.assertIsNone(retain_reason(candidate,snapshot('2026-12-17','2026-12-17T23:04:00+00:00'),now))
    def test_partly_lagging_fetch_with_stale_publication_still_fails(self):
        candidate=snapshot('2026-12-15','2026-12-16T02:44:00+00:00')
        candidate['status']['XLK']['observed_at']='2026-12-14'
        reason=retain_reason(candidate,snapshot('2026-12-14','2026-12-15T01:00:00+00:00'),NOW)
        self.assertTrue(reason.startswith('PUBLISHED_NOT_CURRENT:'))
    def test_broken_fetch_of_newer_day_still_fails(self):
        # a publication can only pass while it holds the due close, so a newer candidate is tested directly
        candidate=snapshot('2026-12-16','2026-12-17T02:44:00+00:00')
        candidate['histories']['SPY'][0]['close']=float('nan')
        self.assertEqual(retain_reason(candidate,snapshot('2026-12-15'),NOW),'CANDIDATE_NEWER:2026-12-16')
    def test_unreadable_fetch_still_fails(self):
        self.assertEqual(retain_reason({},snapshot('2026-12-15'),NOW),'CANDIDATE_DATE_INVALID')
        self.assertEqual(retain_reason({'status':[]},snapshot('2026-12-15'),NOW),'CANDIDATE_DATE_INVALID')
    def test_unreadable_publication_still_fails(self):
        self.assertTrue(retain_reason(snapshot('2026-12-14'),{},NOW).startswith('PUBLISHED_NOT_CURRENT:'))

if __name__=='__main__':
    unittest.main()
