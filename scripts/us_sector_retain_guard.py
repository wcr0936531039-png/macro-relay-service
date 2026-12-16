#!/usr/bin/env python3
"""Decide whether a failed fetch may keep the already-published snapshot instead of failing the run.

Yahoo sometimes returns daily bars that stop one session early (2026-12-16 01:16 and 02:44 UTC runs
got 12-14 while main already held the 12-15 close). The strict validator rightly refuses to publish
that candidate, but the site is fine because the published copy is already current.

Exit 0 (RETAINED_PUBLISHED) only when both hold:
  1. the published snapshot passes the same strict validator right now (it has the latest close), and
  2. every observed date in the fetched candidate is older than the published SPY date.
Otherwise exit 1, so a truly stale publication or a broken fetch of the same/newer day still fails.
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
    if max(dates)>=published_date:
        return 'CANDIDATE_NOT_OLDER:'+max(dates).isoformat()
    return None


if __name__=='__main__':
    candidate=json.loads(pathlib.Path(sys.argv[1]).read_text(encoding='utf-8'))
    published=json.loads(pathlib.Path(sys.argv[2]).read_text(encoding='utf-8'))
    reason=retain_reason(candidate,published)
    if reason:
        print('RETAIN_REFUSED: '+reason)
        sys.exit(1)
    print('RETAINED_PUBLISHED: fetched data is older than the current published snapshot ('+observed_date(published).isoformat()+')')
