"""Refresh the trailing 56 days, leaving a two-day publication buffer."""
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from build import build
from collect import fetch

if __name__ == '__main__':
    end = datetime.now(ZoneInfo('America/New_York')).date() - timedelta(days=3)
    path = Path('data/live.csv.gz')
    fetch(end-timedelta(days=55), end, path)
    build(path)
