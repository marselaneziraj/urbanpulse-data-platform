import json
import sys
from pathlib import Path

from analytics import report
from warehouse import load


def build(path):
    db, stats = load(path)
    try:
        result = report(db, stats, Path(path).name)
    finally:
        db.close()
    payload = json.dumps(result, separators=(',', ':'), allow_nan=False).replace('<', r'\u003c')
    template = Path('web/index.html').read_text(encoding='utf8')
    for filename, text in [('data/report.json', payload), ('dashboard.html', template.replace('__REPORT__', payload))]:
        tmp = Path(filename+'.tmp')
        tmp.write_text(text, encoding='utf8')
        tmp.replace(filename)
    print(stats, result['areas']['Citywide']['forecast'], result['model']['mae'], flush=True)


if __name__ == '__main__':
    build(sys.argv[1] if len(sys.argv)>1 else 'data/nyc311.csv.gz')
