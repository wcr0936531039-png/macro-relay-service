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
    def test_broken_fetch_of_same_day_still_fails(self):
        candidate=snapshot('2026-12-15','2026-12-16T02:44:00+00:00')
        candidate['histories']['SPY'][0]['close']=float('nan')
        self.assertEqual(retain_reason(candidate,snapshot('2026-12-15'),NOW),'CANDIDATE_NOT_OLDER:2026-12-15')
    def test_partly_current_fetch_still_fails(self):
        candidate=snapshot('2026-12-14','2026-12-16T02:44:00+00:00')
        candidate['status']['XLK']['observed_at']='2026-12-15'
        self.assertEqual(retain_reason(candidate,snapshot('2026-12-15'),NOW),'CANDIDATE_NOT_OLDER:2026-12-15')
    def test_unreadable_fetch_still_fails(self):
        self.assertEqual(retain_reason({},snapshot('2026-12-15'),NOW),'CANDIDATE_DATE_INVALID')
        self.assertEqual(retain_reason({'status':[]},snapshot('2026-12-15'),NOW),'CANDIDATE_DATE_INVALID')
    def test_unreadable_publication_still_fails(self):
        self.assertTrue(retain_reason(snapshot('2026-12-14'),{},NOW).startswith('PUBLISHED_NOT_CURRENT:'))

if __name__=='__main__':
    unittest.main()
