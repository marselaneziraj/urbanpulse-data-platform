"""Fetch an inclusive range of NYC local calendar dates."""
import argparse
import csv
import gzip
import os
from datetime import date, timedelta
from pathlib import Path

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

URL = 'https://data.cityofnewyork.us/resource/erm2-nwe9.json'
FIELDS = 'unique_key created_date closed_date agency complaint_type borough latitude longitude status'.split()


def project(row):
    values = [row.get(k, '') for k in FIELDS]
    for i in (6, 7):
        if values[i]:
            values[i] = round(float(values[i]), 2)
    return values


def fetch(start, end, path):
    if end < start:
        raise ValueError('End precedes start')
    session = requests.Session()
    session.mount('https://', HTTPAdapter(max_retries=Retry(
        total=5, backoff_factor=1, status_forcelist=(429, 500, 502, 503, 504))))
    if os.getenv('NYC_APP_TOKEN'):
        session.headers['X-App-Token'] = os.environ['NYC_APP_TOKEN']
    tmp = path.with_suffix('.part')
    with gzip.open(tmp, 'wt', encoding='utf8', newline='') as out:
        writer = csv.writer(out)
        writer.writerow(FIELDS)
        while start <= end:
            following = start + timedelta(days=1)
            offset = 0
            while True:
                params = {'$select': ','.join(FIELDS), '$order': 'unique_key',
                          '$where': f"created_date >= '{start}T00:00:00' AND created_date < '{following}T00:00:00'",
                          '$limit': 20000, '$offset': offset}
                response = session.get(URL, params=params, timeout=120)
                response.raise_for_status()
                rows = response.json()
                if not rows and not offset:
                    raise ValueError(f'No data for {start}')
                writer.writerows(map(project, rows))
                offset += len(rows)
                if len(rows) < 20000:
                    break
            print(start, offset, flush=True)
            start = following
    tmp.replace(path)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('start', type=date.fromisoformat)
    parser.add_argument('end', type=date.fromisoformat)
    args = parser.parse_args()
    fetch(args.start, args.end, Path('data/live.csv.gz'))
