#!/usr/bin/env python3
"""Decide whether a failed fetch may keep the already-published snapshot instead of failing the run.

Yahoo sometimes returns daily bars that stop one session early (2026-12-16 01:16 and 02:44 UTC runs
got 12-14 while main already held the 12-15 close). The strict validator rightly refuses to publish
that candidate, but the site is fine because the published copy is already current.

Yahoo can also lag for only some tickers: the 2026-12-18 02:39 UTC run got 12-17 for ten ETFs but
12-16 for XLC and XLRE (TRADING_SESSIONS_MISMATCH, DATES_NOT_ALIGNED) while main already held a
complete 12-17 snapshot. Nothing in such a fetch is newer than what is published, so keep it too.

Exit 0 (RETAINED_PUBLISHED) only when both hold:
  1. the published snapshot passes the same strict validator right now (it has the latest close), and
  2. no observed date in the fetched candidate is newer than the published SPY date.
Otherwise exit 1, so a truly stale publication or a broken fetch of a newer day still fails.
A fetch that keeps breaking is not hidden for long: once the next close is due, the published copy
fails the validator (LATEST_SESSION_MISSING) and the run fails again.
"""
import datetime as dt
import json
import pathlib
import sys
from check_us_sector_snapshot import validate
from us_sector_publish_guard import observed_date


def candidate_dates(snapshot):
    status=snapshot.get('status') if isinstance(snapshot,dict) else None
    if not isinstance(status,dict):
        return set()
    dates=set()
    for item in status.values():
        value=item.get('observed_at') if isinstance(item,dict) else None
        if isinstance(value,str):
            try:
                day=dt.date.fromisoformat(value)
            except ValueError:
                continue
            if day.isoformat()==value:
                dates.add(day)
    return dates


def retain_reason(candidate,published,now=None):
    """Return None when the published snapshot should be retained, else a reason string."""
    check=validate(published,now)
    if check['status']!='OK':
        return 'PUBLISHED_NOT_CURRENT:'+','.join(check['issues'])
    published_date=observed_date(published)
    if published_date is None:
        return 'PUBLISHED_DATE_INVALID'
    dates=candidate_dates(candidate)
    if not dates:
        return 'CANDIDATE_DATE_INVALID'
    if max(dates)>published_date:
        return 'CANDIDATE_NEWER:'+max(dates).isoformat()
    return None


if __name__=='__main__':
    candidate=json.loads(pathlib.Path(sys.argv[1]).read_text(encoding='utf-8'))
    published=json.loads(pathlib.Path(sys.argv[2]).read_text(encoding='utf-8'))
    reason=retain_reason(candidate,published)
    if reason:
        print('RETAIN_REFUSED: '+reason)
        sys.exit(1)
    print('RETAINED_PUBLISHED: fetched data is not newer than the current published snapshot ('+observed_date(published).isoformat()+')')
